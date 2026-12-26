import pymupdf
from pathlib import Path


def create_sample_pdf():
    output_path = Path("data/sample.pdf")

    document = pymupdf.open()

    page = document.new_page()

    page.insert_text(
        (72, 72),
        "Bilingual Support RAG - Sample Document"
    )

    page.insert_text(
        (72, 110),
        "Our customer support team operates from 9 AM to 5 PM."
    )

    page.insert_text(
        (72, 148),
        "Customers can request a refund within 14 days of purchase."
    )

    document.save(output_path)
    document.close()

    print(f"Sample PDF created at: {output_path}")


if __name__ == "__main__":
    create_sample_pdf()