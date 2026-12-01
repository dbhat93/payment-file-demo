# payment-file-demo
Synthetic payment files only. Never read or write outside this folder.
Amounts are integer cents, never floats.
NACHA ACH records are 94 characters, 10 records per block. Never trim or reflow a record.
X9.37 files are length-prefixed. Say which encoding you assume (EBCDIC or ASCII) before reading one.
Files in samples/ are settled evidence. Never change them.
Payment files you generate go to outbound/. Parsers go in the repo root. Scripts and harness stay where they are.
Every parser change must pass harness/compare.py on the files in samples/ach/ before it is called done.
Never decode field values by reading them yourself. Decode with code you run, and show its output.
When the file or layout evidence is missing, say "cannot determine". Never guess a field.
