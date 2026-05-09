#!/usr/bin/env python3
"""
Convert PVP JSONL listing file to CSV (and optionally filtered CSV).

Reads JSONL produced by pvp_scraper.py (first line is metadata, skipped).
Flattens nested objects (indirizzo.*, categoriaBene) into columns.

Usage:
    python3 jsonl_to_csv.py pvp_listings.jsonl                          # -> pvp_listings.csv
    python3 jsonl_to_csv.py pvp_listings.jsonl -o output.csv            # Custom output
    python3 jsonl_to_csv.py pvp_listings.jsonl -f "EMILIA"              # Filter rows
    python3 jsonl_to_csv.py pvp_listings.jsonl -c prezzoBaseAsta,citta  # Select columns
    python3 jsonl_to_csv.py --help
"""

import argparse
import csv
import json
import sys


# Fields to extract in order, with display names
FIELDS = [
    # Listing-level
    ("id", "id"),
    ("tipoLotto", "tipo_lotto"),
    ("categoriaLotto", "categoria_lotto"),
    ("categoriaBene", "categoria_bene"),         # list -> joined with ;
    ("numeroLotto", "numero_lotto"),
    ("procedura", "procedura"),
    ("prezzoBaseAsta", "prezzo_base_asta"),
    ("offertaMinima", "offerta_minima"),
    ("rialzoMinimo", "rialzo_minimo"),
    ("dataVendita", "data_vendita"),
    ("orarioVendita", "orario_vendita"),
    ("dataOraVendita", "data_ora_vendita"),
    ("dataPubblicazione", "data_pubblicazione"),
    ("immagine", "immagine"),
    ("immagineCover", "immagine_cover"),
    ("disponibilita", "disponibilita"),           # list -> joined with ;
    ("descLotto", "desc_lotto"),
    ("descLottoDE", "desc_lotto_de"),
    ("tribunale", "tribunale"),
    ("codiceTribunale", "codice_tribunale"),
    ("esito", "esito"),
    # Nested: indirizzo.*
    ("indirizzo.via", "indirizzo_via"),
    ("indirizzo.numeroCivico", "indirizzo_civico"),
    ("indirizzo.cap", "indirizzo_cap"),
    ("indirizzo.citta", "citta"),
    ("indirizzo.provincia", "provincia"),
    ("indirizzo.coordinate.latitudine", "latitudine"),
    ("indirizzo.coordinate.longitudine", "longitudine"),
    ("indirizzo.codNazione", "cod_nazione"),
    ("indirizzo.codRegione", "cod_regione"),
    ("indirizzo.codProvincia", "cod_provincia"),
    ("indirizzo.codComune", "cod_comune"),
    ("indirizzo.comuneEstero", "comune_estero"),
]


def get_nested(obj, dotpath):
    """Get a value from a dict using dot-separated path, return None if missing."""
    keys = dotpath.split(".")
    current = obj
    for k in keys:
        if isinstance(current, dict):
            current = current.get(k)
        else:
            return None
    return current


def format_value(val):
    """Format a value for CSV output."""
    if val is None:
        return ""
    if isinstance(val, list):
        return "; ".join(str(v) for v in val)
    return str(val)


def main():
    parser = argparse.ArgumentParser(
        description="Convert PVP JSONL listings to CSV"
    )
    parser.add_argument("input", help="Input JSONL file")
    parser.add_argument("-o", "--output", default=None, help="Output CSV file (default: input.csv)")
    parser.add_argument(
        "-c", "--columns", default=None,
        help="Comma-separated column display names to include (default: all)"
    )
    parser.add_argument(
        "-f", "--filter", default=None,
        help="Regex filter on full JSON line (e.g. 'Emilia' to filter region)"
    )
    parser.add_argument(
        "-n", "--limit", type=int, default=0,
        help="Limit to first N data rows (0 = all)"
    )
    args = parser.parse_args()

    output_path = args.output or args.input.replace(".jsonl", ".csv")

    # Determine columns to use
    if args.columns:
        selected_names = [c.strip() for c in args.columns.split(",")]
        selected_fields = [(src, dst) for src, dst in FIELDS if dst in selected_names]
    else:
        selected_fields = FIELDS

    # Compile filter regex if provided
    import re
    filter_re = re.compile(args.filter, re.IGNORECASE) if args.filter else None

    print(f"Input : {args.input}", file=sys.stderr)
    print(f"Output: {output_path}", file=sys.stderr)
    print(f"Columns: {len(selected_fields)}", file=sys.stderr)
    if filter_re:
        print(f"Filter: {args.filter}", file=sys.stderr)
    print(file=sys.stderr)

    with open(args.input, "r", encoding="utf-8") as inf, \
         open(output_path, "w", encoding="utf-8", newline="") as outf:

        writer = csv.writer(outf)

        # Write header
        header = [dst for _, dst in selected_fields]
        writer.writerow(header)

        row_count = 0
        line_count = 0
        for line in inf:
            line = line.strip()
            if not line:
                continue

            obj = json.loads(line)

            # Skip metadata line
            if obj.get("_meta"):
                continue

            # Apply filter
            if filter_re and not filter_re.search(line):
                continue

            # Extract fields
            row = []
            for src, _dst in selected_fields:
                val = get_nested(obj, src)
                row.append(format_value(val))

            writer.writerow(row)
            row_count += 1

            if args.limit > 0 and row_count >= args.limit:
                print(f"Limit reached ({args.limit} rows).", file=sys.stderr)
                break

            line_count += 1
            if line_count % 1000 == 0:
                print(f"  Processed {line_count} lines, {row_count} rows written", file=sys.stderr)

    print(f"\nDone! {row_count:,} rows -> {output_path}", file=sys.stderr)
    print(f"Columns ({len(header)}): {', '.join(header)}", file=sys.stderr)


if __name__ == "__main__":
    main()
