"""End-to-end diagnostic: PDF -> OCR -> Parser -> Transactions."""
import argparse
import asyncio
import io
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.parsers.ocr_extractor import OCRExtractor
from app.parsers.sbi_parser import SBIParser


async def main(pdf_path: str) -> None:
    ocr = OCRExtractor()
    print(f"Tesseract available: {ocr.tesseract_available}")
    text = await ocr.extract_from_pdf(pdf_path)
    print(f"OCR text length: {len(text)} chars, {len(text.splitlines())} lines")

    parser = SBIParser()
    rows = parser.parse_text(text)

    print(f"\n{'=' * 80}")
    print(f"RESULTS: {len(rows)} transactions extracted")
    print(f"{'=' * 80}")

    total_credit = 0.0
    total_debit = 0.0
    for i, row in enumerate(rows):
        c = float(row["credit"].replace(",", "")) if row["credit"] else 0.0
        d = float(row["debit"].replace(",", "")) if row["debit"] else 0.0
        total_credit += c
        total_debit += d
        typ = "CR" if row["credit"] else "DR"
        amt = row["credit"] or row["debit"]
        print(f"  [{i + 1:2d}] {row['date']}  {typ}  {amt:>10s}  bal={row['balance']:>10s}  {row['description'][:50]}")

    print(f"\n  Total credits:  {total_credit:,.2f}")
    print(f"  Total debits:   {total_debit:,.2f}")
    print(f"  Net flow:       {total_credit - total_debit:,.2f}")


if __name__ == "__main__":
    arg_parser = argparse.ArgumentParser(description="Run E2E OCR + SBI parser diagnostics on a PDF.")
    arg_parser.add_argument("pdf_path", help="Path to the bank statement PDF file")
    args = arg_parser.parse_args()
    asyncio.run(main(args.pdf_path))
