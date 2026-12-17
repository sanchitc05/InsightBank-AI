"""Diagnostic script: extract raw text and tables from a PDF to inspect its format."""
import argparse
import io
import sys
import pdfplumber

# Force UTF-8 output
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")


def inspect_pdf(pdf_path: str) -> None:
    print("=" * 80)
    print(f"ANALYZING: {pdf_path}")
    print("=" * 80)

    with pdfplumber.open(pdf_path) as pdf:
        print(f"\nTotal pages: {len(pdf.pages)}\n")

        for i, page in enumerate(pdf.pages):
            print(f"\n{'-' * 80}")
            print(f"PAGE {i + 1}")
            print(f"{'-' * 80}")

            tables = page.extract_tables()
            if tables:
                print(f"\n  [TABLES] Found {len(tables)} table(s):")
                for ti, table in enumerate(tables):
                    print(f"\n    Table {ti + 1} ({len(table)} rows):")
                    for ri, row in enumerate(table):
                        if ri < 30:
                            print(f"      Row {ri}: {row}")
                        elif ri == 30:
                            print(f"      ... ({len(table) - 30} more rows)")
            else:
                print("\n  [TABLES] No tables detected on this page.")

            text = page.extract_text()
            if text:
                lines = text.split("\n")
                print(f"\n  [TEXT] {len(lines)} lines extracted:")
                for li, line in enumerate(lines):
                    if li < 50:
                        print(f"    L{li + 1:03d}: {line!r}")
                    elif li == 50:
                        print(f"    ... ({len(lines) - 50} more lines)")
            else:
                print("\n  [TEXT] No text extracted from this page (likely scanned).")

    print("\n" + "=" * 80)
    print("DONE")


if __name__ == "__main__":
    arg_parser = argparse.ArgumentParser(description="Inspect tables and text extracted by pdfplumber.")
    arg_parser.add_argument("pdf_path", help="Path to the PDF file")
    args = arg_parser.parse_args()
    inspect_pdf(args.pdf_path)
