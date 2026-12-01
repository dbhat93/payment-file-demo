#!/usr/bin/env python3
"""Eval report on payment files. Scripts only: no model is called. Run from the repo root:
  python3 eval/run_eval.py"""
import json, os, subprocess, sys, tempfile
sys.path.insert(0, "harness"); sys.path.insert(0, "eval")
import compare as cmp
import match_returns as mr

REF = "eval/answer_key_new_ach.py"
os.makedirs("fixtures", exist_ok=True)

def checker(*a):
    p = subprocess.run(["bin/checker", *a], capture_output=True, text=True)
    try: return json.loads(p.stdout.strip().splitlines()[-1])
    except Exception: return {"ok": False, "error": p.stdout + p.stderr}

# fixtures
hdr = open("samples/ach/ppd-debit.ach").read().splitlines()[0]
ctl = ("9" + "000000" + "000001" + "00000000" + "0000000000" + "0" * 12 + "0" * 12).ljust(94)
open("fixtures/zero.ach", "w").write("\n".join([hdr, ctl] + ["9" * 94] * 8) + "\n")
ls = open("samples/ach/payroll.ach").read().splitlines()
ls[4] = ls[4][:29] + str(int(ls[4][29:39]) + 1).zfill(10) + ls[4][39:]       # third entry, +1 cent
open("fixtures/one_cent.ach", "w").write("\n".join(ls) + "\n")

rows, bad_accepted = [], []
def add(n, fx, exp, act, ok): rows.append((n, fx, exp, act, "PASS" if ok else "FAIL"))

r = checker("ach", "samples/ach/payroll.ach")
add(1, "Payroll file, 6 credits", "reads, totals tie out", f"ok={r['ok']} entries={r.get('entries')} cents={r.get('total_credit_cents')}", r["ok"] and r.get("entries") == 6)
r = checker("ach", "fixtures/one_cent.ach")
caught = (not r["ok"]) and "out-of-balance" in r.get("error", "")
if not caught: bad_accepted.append("one_cent")
add(2, "Same file, one entry +1 cent", "out-of-balance caught", "caught" if caught else f"MISSED {r}", caught)
r = checker("ach", "fixtures/zero.ach")
add(3, "Zero-activity file", "reads, 0 entries", f"ok={r['ok']} entries={r.get('entries')}", r["ok"] and r.get("entries") == 0)

d = tempfile.mkdtemp()
rows_p = cmp.compare("samples/ach/payroll.ach", REF, "none.md")
u = [x for x in rows_p if x[1] == "UNEXPLAINED"]
open(f"{d}/dec.md", "w").write("".join(f"EXPLAINED record={x[0]} field=amount_cents reason=old reader rounds through a float\n" for x in u))
e = [x for x in cmp.compare("samples/ach/payroll.ach", REF, f"{d}/dec.md") if x[1] == "EXPLAINED"]
add(4, "Old vs new reader: payroll file", "differences, then explained", f"{len(u)} of 6 off by 1 cent; {len(e)} explained", len(u) == 3 and len(e) == 3)
rows_r = cmp.compare("samples/ach/returns.ach", REF, "none.md")
rc = [x for x in rows_r if x[2] == "return_code"]
add(5, "Old vs new reader: returns file", "old loses return reason", f"{len(rc)} of 4 returns lose their code", len(rc) == 4)
rows_i = cmp.compare("samples/ach/20180713-IAT.ach", REF, "none.md")
dropped = [x for x in rows_i if x[2] == "record"]
add(6, "Old vs new reader: IAT file", "old drops payments, no error", f"{len(dropped)} of 2 payments dropped silently", len(dropped) == 2)

r = checker("x937", "samples/x937/valid-ebcdic.x937", "ebcdic")
add(7, "X9.37 file, EBCDIC", "reads and validates", f"ok={r['ok']} checks={r.get('checks')}", r["ok"])
r = checker("x937", "samples/x937/valid-ascii.x937", "ebcdic")
caught = (not r["ok"]) and "mandatory field" in r.get("error", "")
if not caught: bad_accepted.append("ascii_as_ebcdic")
add(8, "X9.37 ASCII file read as EBCDIC", "mandatory-field error", "caught" if caught else f"MISSED {r}", caught)
r = checker("x937", "samples/x937/valid-ebcdic.x937")
caught = (not r["ok"]) and "unknown record type" in r.get("error", "")
if not caught: bad_accepted.append("no_length_option")
add(9, "X9.37 read without length option", "unknown record type", "caught" if caught else f"MISSED {r}", caught)
r = checker("ach", "samples/ach/20180713-IAT.ach")
add(10, "IAT file", "reads and validates", f"ok={r['ok']} iat_batches={r.get('iat_batches')} entries={r.get('entries')}", r["ok"])

# hook: a tampered file written to outbound/ must be refused
os.makedirs("outbound", exist_ok=True)
tp = os.path.abspath("outbound/_eval_tamper.ach")
open(tp, "w").write(open("fixtures/one_cent.ach").read())
h = subprocess.run([sys.executable, "scripts/validate_payment_file.py"], input=json.dumps({"tool_input": {"file_path": tp}}),
                   capture_output=True, text=True, env={**os.environ, "CLAUDE_PROJECT_DIR": os.getcwd()})
os.remove(tp)
blocked = h.returncode == 2
if not blocked: bad_accepted.append("hook_missed")
add(11, "Hook: tampered file in outbound/", "write refused", "refused" if blocked else f"MISSED rc={h.returncode}", blocked)
m = mr.match("samples/ach/returns.ach", "samples/ach/payroll.ach")
okm = len(m) == 4 and all(x[5] == "MATCHED" for x in m)
add(12, "Returns joined to originals", "4 of 4 by trace number", f"{sum(1 for x in m if x[5]=='MATCHED')} of {len(m)} matched", okm)

w = [3, 33, 30, 38, 5]
print("EVAL REPORT (scripts only, no model)")
print(f"{'#':<{w[0]}} {'Fixture':<{w[1]}} {'Expected':<{w[2]}} {'Actual':<{w[3]}} Result")
for n, fx, ex, ac, res in rows:
    print(f"{n:<{w[0]}} {fx:<{w[1]}} {ex:<{w[2]}} {ac:<{w[3]}} {res}")
p = sum(1 for r in rows if r[4] == "PASS"); f = sum(1 for r in rows if r[4] == "FAIL")
print(f"\nPASS {p}  FAIL {f}")
print(f"Bad files accepted by the new path: {len(bad_accepted)}  {bad_accepted if bad_accepted else ''}")
sys.exit(1 if f or bad_accepted else 0)
