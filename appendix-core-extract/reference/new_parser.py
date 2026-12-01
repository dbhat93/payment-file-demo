"""Reference new parser (known-good). In the demo, Claude Code writes the live version.
Layout comes from the copybook. Text fields decode one field at a time (cp037).
Packed fields come from bytes. Amounts are integer cents. Bad input is refused."""
import re, sys

SIGN_POS = {0xA, 0xC, 0xE, 0xF}
SIGN_NEG = {0xB, 0xD}

def load_layout(copybook_text):
    fields, off = [], 0
    for line in copybook_text.splitlines():
        m = re.search(r"05\s+([A-Z0-9-]+)\s+PIC\s+(\S+?)(?:\s+(COMP-3))?\.\s*$", line.strip())
        if not m:
            continue
        name, pic, comp = m.groups()
        if comp == "COMP-3":
            pm = re.match(r"S?9\((\d+)\)(?:V(?:9\((\d+)\)|(9+)))?$", pic)
            whole = int(pm.group(1))
            scale = int(pm.group(2)) if pm.group(2) else (len(pm.group(3)) if pm.group(3) else 0)
            length = (whole + scale) // 2 + 1
            fields.append((name, off, length, "packed", scale))
        else:
            n = int(re.search(r"\((\d+)\)", pic).group(1))
            fields.append((name, off, n, "text", 0))
            length = n
        off += length
    return fields, off

def packed_to_cents(b, scale):
    digits = ""
    for byte in b[:-1]:
        hi, lo = byte >> 4, byte & 0xF
        if hi > 9 or lo > 9:
            raise ValueError("invalid digit nibble in packed field")
        digits += f"{hi}{lo}"
    hi, sign = b[-1] >> 4, b[-1] & 0xF
    if hi > 9:
        raise ValueError("invalid digit nibble in packed field")
    digits += str(hi)
    if sign in SIGN_POS: s = 1
    elif sign in SIGN_NEG: s = -1
    else: raise ValueError(f"invalid sign nibble {sign:X}")
    value = int(digits)
    if scale != 2:
        raise ValueError("this demo assumes scale 2 (cents)")
    return s * value

def parse(data, copybook_path="copybooks/ACCT-EXTRACT.cpy"):
    layout, rec_len = load_layout(open(copybook_path).read())
    if len(data) % rec_len:
        raise ValueError(f"file length {len(data)} is not a multiple of record length {rec_len}")
    out = []
    for i in range(0, len(data), rec_len):
        r = data[i:i + rec_len]
        rec = {}
        for name, off, ln, kind, scale in layout:
            raw = r[off:off + ln]
            if name == "FILLER":
                continue
            if kind == "packed":
                rec["amount_cents"] = packed_to_cents(raw, scale)
            else:
                rec[{"ACCT-NO": "acct", "CUST-NAME": "name", "POST-DATE": "post_date", "STATUS-CD": "status"}[name]] = (
                    raw.decode("cp037").strip() if name in ("ACCT-NO", "CUST-NAME") else raw.decode("cp037"))
        out.append(rec)
    return out
