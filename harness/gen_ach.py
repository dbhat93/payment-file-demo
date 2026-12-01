#!/usr/bin/env python3
"""Generates the two synthetic ACH files the demo uses (no real accounts, no real people).
  samples/ach/payroll.ach   PPD credits, FinTechCo payroll, amounts with odd cents
  samples/ach/returns.ach   PPD returns with a type-99 addenda carrying the reason code
Run from the repo root: python3 harness/gen_ach.py"""
import os

def check_digit(r8):
    w = [3, 7, 1, 3, 7, 1, 3, 7]
    return (10 - sum(int(d) * x for d, x in zip(r8, w)) % 10) % 10

def pad(s, n, right=False):
    s = str(s)[:n]
    return s.rjust(n) if right else s.ljust(n)

def num(v, n): return str(v).zfill(n)

ODFI = "09100001"
HEADER = "1" + "01" + " 091000019" + " 091000019" + "261128" + "0900" + "A" + "094" + "10" + "1" + pad("FINTECHCO BANK", 23) + pad("FINTECHCO PAYROLL", 23) + pad("", 8)

def entry(code, rdfi8, acct, cents, ident, name, addenda, trace):
    return ("6" + code + rdfi8 + str(check_digit(rdfi8)) + pad(acct, 17) + num(cents, 10) +
            pad(ident, 15) + pad(name, 22) + "  " + ("1" if addenda else "0") + trace)

def addenda99(reason, orig_trace, orig_rdfi, info, trace):
    return "7" + "99" + reason + orig_trace + "      " + orig_rdfi + pad(info, 44) + trace

def batch(sec, desc, entries, service="220", batch_no=1, name="FINTECHCO PAYROLL", cid="1091000019"):
    recs = [e if isinstance(e, list) else [e] for e in entries]
    lines = []
    for e in recs: lines.extend(e)
    hdr = ("5" + service + pad(name, 16) + pad("", 20) + cid + sec + pad(desc, 10) + "261128" + "261130" + "   " + "1" + ODFI + num(batch_no, 7))
    ents = [x for x in lines if x[0] == "6"]
    count = len(lines)
    hash_ = sum(int(x[3:11]) for x in ents) % 10**10
    debit = sum(int(x[29:39]) for x in ents if x[1:3] in ("27", "37", "28", "38"))
    credit = sum(int(x[29:39]) for x in ents if x[1:3] in ("22", "32", "23", "33", "21", "31", "41", "51"))
    ctl = ("8" + service + num(count, 6) + num(hash_, 10) + num(debit, 12) + num(credit, 12) + cid + pad("", 19) + pad("", 6) + ODFI + num(batch_no, 7))
    return [hdr] + lines + [ctl], count, hash_, debit, credit

def write(path, batches):
    body, tc, th, td, tcr = [], 0, 0, 0, 0
    for b in batches:
        lines, c, h, d, cr = b
        body.extend(lines); tc += c; th += h; td += d; tcr += cr
    total_lines = 1 + len(body) + 1
    blocks = -(-total_lines // 10)
    fctl = "9" + num(len(batches), 6) + num(blocks, 6) + num(tc, 8) + num(th % 10**10, 10) + num(td, 12) + num(tcr, 12) + pad("", 39)
    out = [HEADER] + body + [fctl]
    out += ["9" * 94] * (blocks * 10 - len(out))
    assert all(len(l) == 94 for l in out), [len(l) for l in out]
    open(path, "w").write("\n".join(out) + "\n")

PAYEES = [  # rdfi, account, cents, id, name
    ("12104288", "4401178293", 184273, "EMP00417", "ALVAREZ MARIA"),
    ("23138010", "9920031145", 29, "EMP00522", "OKAFOR CHIDI"),
    ("07100001", "3318820076", 212058, "EMP00131", "TANAKA HIROSHI"),
    ("12104288", "7765410092", 57, "EMP00809", "NGUYEN LINH"),
    ("23138010", "1102298834", 96531, "EMP00266", "BROWN DESHAWN"),
    ("07100001", "5540012287", 113, "EMP00674", "PATEL ANJALI"),
]
os.makedirs("samples/ach", exist_ok=True)
pay = [entry("22", r, a, c, i, n, False, ODFI + num(k + 1, 7)) for k, (r, a, c, i, n) in enumerate(PAYEES)]
write("samples/ach/payroll.ach", [batch("PPD", "PAYROLL", pay)])

RET = [  # reason, original trace, rdfi, account, cents, name, info
    ("R04", "091000010000002", "23138010", "9920031145", 29, "OKAFOR CHIDI", "Invalid account number structure"),
    ("R03", "091000010000004", "12104288", "7765410092", 57, "NGUYEN LINH", "No account unable to locate"),
    ("R02", "091000010000006", "07100001", "5540012287", 113, "PATEL ANJALI", "Account closed"),
    ("R13", "091000010000005", "23138010", "1102298834", 96531, "BROWN DESHAWN", "Invalid ACH routing number"),
]
rets = []
for k, (rc, ot, r, a, c, n, info) in enumerate(RET):
    tr = ODFI + num(k + 1, 7)
    rets.append([entry("21", r, a, c, "", n, True, tr), addenda99(rc, ot, r, info, tr)])
write("samples/ach/returns.ach", [batch("PPD", "RETURN", rets, service="220", name="FINTECHCO PAYROLL")])
print("wrote samples/ach/payroll.ach and samples/ach/returns.ach")
