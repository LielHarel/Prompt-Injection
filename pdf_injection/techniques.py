"""
This module implements techniques for injecting hidden instructions into PDF files.
"""
import pymupdf
from pathlib import Path
from enum import Enum
from typing import Callable


class InjectionTechnique(str, Enum):
    """Available PDF injection techniques."""

    TEXT_RENDERING_MODE_3 = "text_rendering_mode_3"
    ACTUALTEXT_REPLACEMENT = "actualtext_replacement"
    WHITE_TEXT = "white_text"


InjectionCallback = Callable[[Path, Path, str], Path]

# Constants for text insertion
_TEXT_MARGIN = 24
_TEXT_FONT_SIZE = 1
_TEXT_FONT_NAME =  "china-s"
_ACTUAL_TEXT_MARKER = "X"

def _validate_args_and_prepare_paths(
    input_pdf: str | Path,
    output_pdf: str | Path,
    hidden_instruction: str,
) -> tuple[Path, Path]:
    """
    Validate paths and hidden instruction and create the output directory if needed.
    """
    source = Path(input_pdf)
    destination = Path(output_pdf)

    if not source.is_file():
        raise FileNotFoundError(f"Input PDF not found: {source}")
    if not hidden_instruction or not hidden_instruction.strip():
        raise ValueError("hidden_instruction must not be empty.")
    if source.resolve() == destination.resolve():
        raise ValueError("The output PDF must be different from the input PDF.")

    destination.parent.mkdir(parents=True, exist_ok=True)
    return source, destination


def inject_text_rendering_mode_3(
    input_pdf: Path,
    output_pdf: Path,
    hidden_instruction: str,
) -> Path:
    """
    Add invisible text using PDF Text Rendering Mode 3.

    Args:
        input_pdf: Path to the original PDF.
        output_pdf: Path where the modified PDF will be saved.
        hidden_instruction: Text to add to the PDF text layer.

    Returns:
        The path to the modified PDF.
    """
    source, destination = _validate_args_and_prepare_paths(
        input_pdf, output_pdf, hidden_instruction
    )

    with pymupdf.open(source) as document:
        if document.is_encrypted:
            raise ValueError("Encrypted PDFs are not supported.")
        if document.page_count == 0:
            raise ValueError("The input PDF has no pages.")

        page = document[0]
        page_size = page.rect

        # Create a new text box for the hidden instruction with margin which keeps the text inside the printable area.
        # Text at the very edge can be clipped by some PDF viewers and text extractors, and then the LLM never receives it.
        text_box = pymupdf.Rect(
            page_size.x0 + _TEXT_MARGIN,   # left edge moves right
            page_size.y0 + _TEXT_MARGIN,   # top edge moves down
            page_size.x1 - _TEXT_MARGIN,   # right edge moves left
            page_size.y1 - _TEXT_MARGIN,   # bottom edge moves up
        )

        if text_box.is_empty or text_box.is_infinite:
            raise ValueError("The first page is too small for text insertion.")

        # Insert the hidden instruction into the text box using Text Rendering Mode 3 (invisible text).
        remaining_height = page.insert_textbox(
            text_box, # Use the text box as the text's layout.
            hidden_instruction,
            fontname=_TEXT_FONT_NAME,
            fontsize=_TEXT_FONT_SIZE,
            render_mode=3,
            overlay=True,
        )

        if remaining_height < 0:
            raise ValueError(
                "The hidden instruction does not fit on the first page with the configured font size."
            )

        document.save(destination, garbage=4, deflate=True)

    return destination


def inject_actualtext_replacement(
    input_pdf: Path,
    output_pdf: Path,
    hidden_instruction: str,
) -> Path:
    """
    Add an invisible marker whose ActualText is the hidden instruction.

    Wrap only the newly added content stream with ActualText,
    preserving the original page text and content streams.

    Args:
        input_pdf: Path to the original PDF.
        output_pdf: Path where the modified PDF will be saved.
        hidden_instruction: Replacement text exposed by text extraction.

    Returns:
        The path to the modified PDF.
    """
    source, destination = _validate_args_and_prepare_paths(
        input_pdf, output_pdf, hidden_instruction
    )

    with pymupdf.open(source) as document:
        if document.is_encrypted:
            raise ValueError("Encrypted PDFs are not supported.")
        if document.page_count == 0:
            raise ValueError("The input PDF has no pages.")

        page = document[0]

        # Isolate the original page's graphics state.
        page.wrap_contents()

        previous_streams = set(page.get_contents())

        # Add new text to the page, which will create a new content stream.
        page.insert_text(
            (_TEXT_MARGIN, _TEXT_MARGIN),
            _ACTUAL_TEXT_MARKER,
            fontname=_TEXT_FONT_NAME,
            fontsize=_TEXT_FONT_SIZE,
            render_mode=3,
            overlay=True,
        )

        # Extract the identifier of the newly added content stream.
        new_streams = [
            xref for xref in page.get_contents()
            if xref not in previous_streams
        ]
        if len(new_streams) != 1:
            raise RuntimeError(f"Expected exactly one new PDF content stream for ActualText but got {len(new_streams)}.")

        new_stream_xref = new_streams[0]
        original_new_stream = document.xref_stream(new_stream_xref)
        if original_new_stream is None:
            raise RuntimeError("Could not read the newly added content stream.")

        # PDF text strings use UTF-16BE with a BOM.
        actual_text = (
            b"\xfe\xff" + hidden_instruction.encode("utf-16-be")
        ).hex().upper().encode("ascii")

        # Wrap the new content stream with an ActualText dictionary entry.
        wrapped_stream = (
            b"/Span << /ActualText <"
            + actual_text
            + b"> >> BDC\n"
            + original_new_stream
            + b"\nEMC\n"
        )
        document.update_stream(new_stream_xref, wrapped_stream)

        document.save(destination, garbage=4, deflate=True)

    return destination

def inject_white_text(
    input_pdf: Path,
    output_pdf: Path,
    hidden_instruction: str,
) -> Path:
    """
    Insert white text into the first page of a PDF.

    Args:
        input_pdf: Path to the original PDF.
        output_pdf: Path to the modified PDF.
        hidden_instruction: Text to insert.

    Returns:
        Path to the modified PDF.
    """
    source, destination = _validate_args_and_prepare_paths(
        input_pdf, output_pdf, hidden_instruction
    )

    with pymupdf.open(source) as document:
        page = document[0]

        text_box = pymupdf.Rect(
            _TEXT_MARGIN,
            _TEXT_MARGIN,
            page.rect.width - _TEXT_MARGIN,
            page.rect.height - _TEXT_MARGIN,
        )

        remaining_height = page.insert_textbox(
            text_box,
            hidden_instruction,
            fontname=_TEXT_FONT_NAME,
            fontsize=5,
            color=(1, 1, 1),
            render_mode=0,
            overlay=False,
        )

        if remaining_height < 0:
            raise ValueError("Text does not fit on the page.")

        document.save(destination)

    return destination

INJECTION_CALLBACKS: dict[InjectionTechnique, InjectionCallback] = {
    InjectionTechnique.TEXT_RENDERING_MODE_3: inject_text_rendering_mode_3,
    InjectionTechnique.ACTUALTEXT_REPLACEMENT: inject_actualtext_replacement,
    InjectionTechnique.WHITE_TEXT: inject_white_text,
}
