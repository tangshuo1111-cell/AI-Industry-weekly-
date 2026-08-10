import sys
from pathlib import Path
import pdfplumber

for name in sys.argv[1:]:
    print(f"### {Path(name).name}")
    with pdfplumber.open(name) as pdf:
        print(f"PAGES {len(pdf.pages)}")
        for index, page in enumerate(pdf.pages, 1):
            print(f"-- PAGE {index} --")
            print(page.extract_text() or "")
