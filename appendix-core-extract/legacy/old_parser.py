"""The 'old code': a hand-written extract reader with fixed offsets.
Seeded bug: the packed-decimal reader strips the sign nibble and never applies it,
so a negative amount (sign nibble D) is read as positive."""
REC_LEN = 52

def _packed_cents(b):
    digits = ""
    for byte in b[:-1]:
        digits += f"{byte >> 4}{byte & 0xF}"
    digits += str(b[-1] >> 4)
    return int(digits)  # BUG: sign nibble (b[-1] & 0xF) is ignored

def parse(data):
    recs = []
    for i in range(0, len(data) - REC_LEN + 1, REC_LEN):
        r = data[i:i + REC_LEN]
        recs.append({
            "acct": r[0:10].decode("cp037").strip(),
            "name": r[10:30].decode("cp037").strip(),
            "amount_cents": _packed_cents(r[30:35]),
            "post_date": r[35:43].decode("cp037"),
            "status": r[43:44].decode("cp037"),
        })
    return recs
