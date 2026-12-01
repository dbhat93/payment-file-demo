#!/usr/bin/env python3
"""Parallel-run comparator. Runs the old and new parsers on the same file, normalizes to
canonical JSON (amounts as integer cents), and classifies every difference:
MATCH, EXPLAINED (a decision recorded in docs/decisions.md), UNEXPLAINED (blocks release).
Usage: python3 harness/compare.py FILE [--new PATH] [--decisions PATH]"""
import importlib.util, json, re, sys, os

def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def decisions(path):
    found = set()
    if path and os.path.exists(path):
        for line in open(path):
            m = re.match(r"\s*EXPLAINED\s+record=(\d+)\s+field=(\w+)", line)
            if m:
                found.add((int(m.group(1)), m.group(2)))
    return found

def compare(file, new_path=None, decisions_path="docs/decisions.md", old_path=None):
    ach = file.endswith(".ach")
    new_path = new_path or ("new_ach.py" if ach else "new_parser.py")
    old_path = old_path or ("legacy/old_ach.py" if ach else "appendix-core-extract/legacy/old_parser.py")
    data = open(file, "rb").read()
    old = load(old_path, "old_parser").parse(data)
    new = load(new_path, "new_parser").parse(data)
    ok_decisions = decisions(decisions_path)
    rows = []
    for i in range(max(len(old), len(new))):
        o, n = (old[i] if i < len(old) else None), (new[i] if i < len(new) else None)
        if (o is None) != (n is None):
            rows.append((i + 1, "UNEXPLAINED" if (i + 1, "record") not in ok_decisions else "EXPLAINED", "record", "old=" + ("absent" if o is None else "present") + " new=" + ("absent" if n is None else "present")))
            continue
        diffs = [k for k in sorted(set((o or {}).keys()) | set((n or {}).keys())) if (o or {}).get(k) != (n or {}).get(k)]
        if not diffs:
            rows.append((i + 1, "MATCH", "", ""))
        for k in diffs:
            cls = "EXPLAINED" if (i + 1, k) in ok_decisions else "UNEXPLAINED"
            rows.append((i + 1, cls, k, f"old={json.dumps((o or {}).get(k))} new={json.dumps((n or {}).get(k))}"))
    return rows

def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    file = args[0]
    new = args[args.index("--new") + 1] if "--new" in args else None
    dec = args[args.index("--decisions") + 1] if "--decisions" in args else "docs/decisions.md"
    rows = compare(file, new, dec)
    for r in rows:
        print(f"record {r[0]:>3}  {r[1]:<11} {r[2]:<14} {r[3]}")
    counts = {c: sum(1 for r in rows if r[1] == c) for c in ("MATCH", "EXPLAINED", "UNEXPLAINED")}
    print("summary:", counts)
    sys.exit(1 if counts["UNEXPLAINED"] else 0)

if __name__ == "__main__":
    main()
