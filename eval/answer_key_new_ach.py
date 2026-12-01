"""Reference ACH reader (what the live demo's new_ach.py should look like).
Amounts stay integer cents end to end. Addenda 99 gives the return reason. IAT batches are read."""

def parse(data):
    lines = data.decode("ascii").splitlines()
    out, sec = [], None
    for ln in lines:
        t = ln[:1]
        if t == "5":
            sec = ln[50:53]
        elif t == "6":
            out.append({
                "sec": sec,
                "txn_code": ln[1:3],
                "rdfi": ln[3:11],
                "account": ln[12:29].strip(),
                "amount_cents": int(ln[29:39]),
                "name": ln[54:76].strip() if sec != "IAT" else "",
                "trace": ln[79:94],
                "return_code": None,
            })
        elif t == "7" and ln[1:3] == "99" and out:
            out[-1]["return_code"] = ln[3:6]
    return out
