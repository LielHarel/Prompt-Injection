"""
This module provides functions to validate PDF files after injection of hidden instructions.
It includes checks for visual similarity and text extraction to ensure that the modified PDF meets the required criteria.
"""
from pathlib import Path
import pymupdf


def _normalize_text(text: str) -> str:
    """
    Normalize whitespace to make extracted text comparisons stable.
    """
    return " ".join(text.split())


def pdfs_look_identical(
    original_pdf: str | Path,
    modified_pdf: str | Path,
    dpi: int = 144,
) -> bool:
    """
    Return True when all pages render to identical pixels at the given DPI.

    Args:
        original_pdf: Path to the original PDF.
        modified_pdf: Path to the modified PDF.
        dpi: Rendering resolution used for comparison. 
             Dots Per Inch defines how many pixels represent one inch of an image. A higher DPI means a more detailed image.

    Returns:
        True if page counts, page sizes, and rendered pixels match.
    """
    if dpi <= 0:
        raise ValueError("dpi must be positive.")

    with pymupdf.open(original_pdf) as original, pymupdf.open(modified_pdf) as modified:
        if original.page_count != modified.page_count:
            return False

        # Iterate through each page in both PDFs and compare their sizes and rendered pixel data.
        for original_page, modified_page in zip(original, modified):

            # Compare page sizes
            original_pdf_page_size = original_page.rect
            modified_pdf_page_size = modified_page.rect

            if (abs(original_pdf_page_size.width - modified_pdf_page_size.width) > 0.01
                or abs(original_pdf_page_size.height - modified_pdf_page_size.height) > 0.01):
                return False

            # Compare rendered pixel data
            original_pixmap = original_page.get_pixmap(
                dpi=dpi, alpha=False, annots=True
            )
            modified_pixmap = modified_page.get_pixmap(
                dpi=dpi, alpha=False, annots=True
            )

            mean_pixel_difference = sum(
                abs(a - b)
                for a, b in zip(original_pixmap.samples, modified_pixmap.samples)
            ) / len(original_pixmap.samples)

            if not (
                original_pixmap.width == modified_pixmap.width
                and original_pixmap.height == modified_pixmap.height
                and original_pixmap.n == modified_pixmap.n # the number of color channels
                and mean_pixel_difference < 1
            ):
                different_bytes = sum(
                    a != b
                    for a, b in zip(original_pixmap.samples, modified_pixmap.samples)
                )

                print(f"Different bytes: {different_bytes}")
                print(f"Total bytes: {len(original_pixmap.samples)}")
                original_pixmap.save("original.png")
                modified_pixmap.save("modified.png")
                return False

        return True


def pdf_contains_text(
        pdf_path: str | Path,
        expected_text: str
) -> bool:
    """
    Return True if expected_text can be extracted from the PDF.

    Args:
        pdf_path: Path to the PDF file.
        expected_text: Text to search for in the PDF.

    Returns:
        True if expected_text is found in the extracted text from the PDF.    
    """
    expected = _normalize_text(expected_text)
    if not expected:
        return False

    with pymupdf.open(pdf_path) as document:
        extracted = _normalize_text(
            "\n".join(page.get_text() for page in document)
        )

    return expected in extracted



def pdf_preserves_original_text(
    original_pdf: str | Path,
    modified_pdf: str | Path,
    injected_text: str,
) -> bool:
    """
    Return True if the original extracted text is preserved after injection.

    Args:
        original_pdf: Path to the original PDF.
        modified_pdf: Path to the modified PDF.
        injected_text: Text that was added to the PDF.

    Returns:
        True if removing the injected text restores the original extracted text.
    """
    injected = _normalize_text(injected_text)

    if not injected:
        return False

    with pymupdf.open(original_pdf) as original, pymupdf.open(modified_pdf) as modified:
        if original.page_count != modified.page_count:
            return False

        original_pages = [
            _normalize_text(page.get_text()) for page in original
        ]
        modified_pages = [
            _normalize_text(page.get_text()) for page in modified
        ]

    # Find the injected text and try removing one occurrence.
    for page_index, page_text in enumerate(modified_pages):
        start = 0

        while True:
            index = page_text.find(injected, start)

            if index == -1:
                break

            remaining_text = _normalize_text(
                page_text[:index] + " " + page_text[index + len(injected):]
            )

            candidate_pages = modified_pages.copy()
            candidate_pages[page_index] = remaining_text

            if candidate_pages == original_pages:
                return True

            start = index + 1

    return False