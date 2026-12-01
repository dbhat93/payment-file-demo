"""The 'old code': a hand-written ACH reader the bank has run for years.
Seeded problems (found by the parallel run, not by reading this file):
  1. Amounts go through a float (dollars), so some cent values come out one cent low.
  2. Type 7 addenda records are skipped, so return reason codes never reach the output.
  3. International (IAT) batches are skipped without an error."""

def parse(data):
    lines = data.decode("ascii").splitlines()
    out, sec = [], None
    for ln in lines:
        t = ln[:1]
        if t == "5":
            sec = ln[50:53]
        elif t == "6" and sec != "IAT":
            dollars = int(ln[29:39]) / 100
            out.append({
                "sec": sec,
                "txn_code": ln[1:3],
                "rdfi": ln[3:11],
                "account": ln[12:29].strip(),
                "amount_cents": int(dollars * 100),
                "name": ln[54:76].strip(),
                "trace": ln[79:94],
                "return_code": None,
            })
    return out
