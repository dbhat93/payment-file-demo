// checker: reads and validates ACH and X9.37 files using moov-io libraries.
// Usage: checker ach <file> | checker x937 <file> [ebcdic|ascii]
// x937 modes: (none) fixed 80-byte lines; ascii = 4-byte length prefix, ASCII text; ebcdic = length prefix, EBCDIC text.
// Prints one JSON line. Exit 0 = valid, 1 = invalid or unreadable.
package main

import (
	"encoding/json"
	"fmt"
	"os"

	"github.com/moov-io/ach"
	"github.com/moov-io/imagecashletter"
)

func out(ok bool, kv map[string]any) {
	kv["ok"] = ok
	b, _ := json.Marshal(kv)
	fmt.Println(string(b))
	if !ok {
		os.Exit(1)
	}
}

func main() {
	if len(os.Args) < 3 {
		fmt.Println(`{"ok":false,"error":"usage: checker ach|x937 <file> [ebcdic|ascii]"}`)
		os.Exit(2)
	}
	kind, path := os.Args[1], os.Args[2]
	f, err := os.Open(path)
	if err != nil {
		out(false, map[string]any{"error": err.Error()})
	}
	defer f.Close()
	switch kind {
	case "ach":
		file, err := ach.NewReader(f).Read()
		if err != nil {
			out(false, map[string]any{"stage": "read", "error": err.Error()})
		}
		if err := file.Validate(); err != nil {
			out(false, map[string]any{"stage": "validate", "error": err.Error()})
		}
		entries := 0
		for _, b := range file.Batches {
			entries += len(b.GetEntries())
		}
		for _, b := range file.IATBatches {
			entries += len(b.GetEntries())
		}
		out(true, map[string]any{"batches": len(file.Batches), "iat_batches": len(file.IATBatches), "entries": entries,
			"total_debit_cents": file.Control.TotalDebitEntryDollarAmountInFile,
			"total_credit_cents": file.Control.TotalCreditEntryDollarAmountInFile})
	case "x937":
		opts := []imagecashletter.ReaderOption{}
		if len(os.Args) > 3 && os.Args[3] == "ebcdic" {
			opts = append(opts, imagecashletter.ReadVariableLineLengthOption(), imagecashletter.ReadEbcdicEncodingOption())
		}
		if len(os.Args) > 3 && os.Args[3] == "ascii" {
			opts = append(opts, imagecashletter.ReadVariableLineLengthOption())
		}
		file, err := imagecashletter.NewReader(f, opts...).Read()
		if err != nil {
			out(false, map[string]any{"stage": "read", "error": err.Error()})
		}
		if err := file.Validate(); err != nil {
			out(false, map[string]any{"stage": "validate", "error": err.Error()})
		}
		bundles, checks := 0, 0
		for _, cl := range file.CashLetters {
			bundles += len(cl.GetBundles())
			for _, b := range cl.GetBundles() {
				checks += len(b.GetChecks())
			}
		}
		out(true, map[string]any{"cash_letters": len(file.CashLetters), "bundles": bundles, "checks": checks,
			"immediate_origin": file.Header.ImmediateOrigin})
	default:
		out(false, map[string]any{"error": "kind must be ach or x937"})
	}
}
