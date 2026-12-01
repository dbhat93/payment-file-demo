#!/usr/bin/env python3
"""Join each ACH return to the payment it returns, by the original trace number in the type-99 addenda.
Usage: python3 harness/match_returns.py RETURNS.ach PAYMENTS.ach"""
import sys

def entries(path):
    out, cur = [], None
    for ln in open(path).read().splitlines():
        if ln[:1] == "6":
            cur = {"trace": ln[79:94], "name": ln[54:76].strip(), "cents": int(ln[29:39]), "reason": None, "orig": None}
            out.append(cur)
        elif ln[:3] == "799" and cur is not None:
            cur["reason"], cur["orig"] = ln[3:6], ln[6:21]
    return out

def match(returns_path, payments_path):
    pays = {e["trace"]: e for e in entries(payments_path)}
    rows = []
    for r in entries(returns_path):
        p = pays.get(r["orig"])
        rows.append((r["reason"], r["orig"], p["name"] if p else None, p["cents"] if p else None, r["cents"],
                     "MATCHED" if p and p["cents"] == r["cents"] else ("AMOUNT MISMATCH" if p else "NO ORIGINAL")))
    return rows

if __name__ == "__main__":
    for reason, orig, name, pc, rc, st in match(sys.argv[1], sys.argv[2]):
        print(f"{reason}  original {orig}  {name or '-':<16} paid {pc if pc is not None else '-':>7}  returned {rc:>7}  {st}")
