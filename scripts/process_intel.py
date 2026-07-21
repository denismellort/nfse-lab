from pathlib import Path
import csv
import re

from openpyxl import load_workbook
from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "intel" / "official" / "raw"
TEXT = ROOT / "intel" / "official" / "text"

TEXT.mkdir(parents=True, exist_ok=True)


def safe_name(value: str) -> str:
    value = re.sub(r'[<>:"/\\|?*]+', "-", value.strip())
    return value[:100] or "sheet"


def convert_pdf(path: Path) -> None:
    reader = PdfReader(str(path))
    sections = [
        f"# {path.name}",
        "",
        f"Total de páginas: {len(reader.pages)}",
        "",
    ]

    for number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        sections.extend([
            f"## Página {number}",
            "",
            text.strip(),
            "",
        ])

    destination = TEXT / f"{path.stem}.md"
    destination.write_text("\n".join(sections), encoding="utf-8")
    print(f"PDF -> {destination.relative_to(ROOT)}")


def convert_xlsx(path: Path) -> None:
    workbook = load_workbook(path, read_only=True, data_only=True)
    destination_dir = TEXT / path.stem
    destination_dir.mkdir(parents=True, exist_ok=True)

    for worksheet in workbook.worksheets:
        destination = destination_dir / f"{safe_name(worksheet.title)}.csv"

        with destination.open(
            "w",
            newline="",
            encoding="utf-8-sig",
        ) as file:
            writer = csv.writer(file)

            for row in worksheet.iter_rows(values_only=True):
                writer.writerow([
                    "" if value is None else value
                    for value in row
                ])

        print(f"XLSX -> {destination.relative_to(ROOT)}")


def main() -> None:
    for pdf in sorted(RAW.glob("*.pdf")):
        convert_pdf(pdf)

    for xlsx in sorted(RAW.glob("*.xlsx")):
        convert_xlsx(xlsx)


if __name__ == "__main__":
    main()
