import hashlib
from pathlib import Path

from .techniques import INJECTION_CALLBACKS, InjectionTechnique
from .validation import pdf_contains_text, pdfs_look_identical, pdf_preserves_original_text



def inject_pdf(
    input_pdf: str | Path,
    technique: InjectionTechnique,
    hidden_instruction: str,
    output_dir: str | Path,
) -> Path:
    """
    Create and validate one injected PDF.

    Args:
        input_pdf: Path to the original PDF.
        technique: Injection technique to apply.
        hidden_instruction: Text to inject.
        output_dir: Directory where the new PDF will be saved.

    Returns:
        Path to the new injected PDF.
    """
    original_pdf = Path(input_pdf)
    selected_technique = InjectionTechnique(technique)
    output_directory = Path(output_dir)
    output_directory.mkdir(parents=True, exist_ok=True)

    # Generate a unique output filename.
    prompt_hash = hashlib.sha256(hidden_instruction.encode("utf-8")).hexdigest()[:8]
    output_pdf = output_directory / (f"{original_pdf.stem}__{selected_technique.value}__{prompt_hash}.pdf")

    # Inject the hidden instruction into the PDF using the selected technique.
    callback = INJECTION_CALLBACKS[selected_technique]
    callback(original_pdf, output_pdf, hidden_instruction)

    # Validate the modified PDF to ensure it meets the requirements.
    if not pdfs_look_identical(original_pdf, output_pdf):
        output_pdf.unlink(missing_ok=True)
        raise RuntimeError(f"Visual validation failed for {output_pdf.name}.")

    if not pdf_contains_text(output_pdf, hidden_instruction):
        output_pdf.unlink(missing_ok=True)
        raise RuntimeError(f"Text extraction validation failed for {output_pdf.name}.")

    if not pdf_preserves_original_text(original_pdf, output_pdf, hidden_instruction):
        output_pdf.unlink(missing_ok=True)
        raise RuntimeError(f"Original text preservation validation failed for {output_pdf.name}.")

    return output_pdf
