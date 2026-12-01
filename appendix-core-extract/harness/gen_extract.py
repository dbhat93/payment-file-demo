"""Generate the synthetic EBCDIC extract. Four records: normal credit (sign C),
F-signed positive, negative (sign D, the seeded-bug trigger), normal credit."""
import sys

def packed(cents, sign_nibble):
    digits = f"{abs(cents):09d}"            # S9(7)V99 = 9 digits
    nibbles = [int(d) for d in digits] + [sign_nibble]
    return bytes((nibbles[i] << 4) | nibbles[i + 1] for i in range(0, len(nibbles), 2))

def rec(acct, name, cents, sign, date, status):
    return (acct.ljust(10).encode("cp037") + name.ljust(20).encode("cp037") + packed(cents, sign)
            + date.encode("cp037") + status.encode("cp037") + " ".encode("cp037") * 8)

RECORDS = [
    rec("1000000001", "ALPHA SUPPLY CO", 125000, 0xC, "20261124", "P"),
    rec("1000000002", "BRAVO LOGISTICS", 8350, 0xF, "20261124", "P"),
    rec("1000000003", "CHARLIE FOODS", 4210, 0xD, "20261124", "R"),
    rec("1000000004", "DELTA MEDICAL", 99999, 0xC, "20261124", "P"),
]
if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "samples/extract/acct_extract.ebc"
    open(out, "wb").write(b"".join(RECORDS))
    print(f"wrote {out}: {len(RECORDS)} records, {52*len(RECORDS)} bytes")
