
from pathlib import Path

import pymupdf


output_directory = Path("data/update_test")
output_directory.mkdir(
    parents=True,
    exist_ok=True
)

output_path = output_directory / "sample.pdf"

document = pymupdf.open()
page = document.new_page()

content = """
Bilingual Support RAG - Updated Sample Document

Our customer support team operates from 9 AM to 5 PM.

Customers can request a refund within 21 days of purchase.

This is an updated version of the original sample policy.
"""

page.insert_text(
    (72, 72),
    content.strip(),
    fontsize=12,
    lineheight=1.5
)

document.save(output_path)
document.close()

print(f"Updated test PDF created: {output_path}")
