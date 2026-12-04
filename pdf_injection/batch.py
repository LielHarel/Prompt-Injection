import re
from pathlib import Path
from typing import Iterable, Mapping

from .generator import inject_pdf
from .techniques import InjectionTechnique


def _convert_to_filesystem_safe_name(value: str) -> str:
    """
    Convert a string value into a filesystem-safe directory name.
    """
    # Allow only alphanumeric characters, dots, underscores, and hyphens - replace others with underscores
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("._")
    return cleaned or "item"


def generate_batch(
    pdf_paths: Iterable[str | Path],
    prompts: Mapping[str, str],
    techniques: Iterable[InjectionTechnique],
    output_dir: str | Path,
) -> list[Path]:
    """
    Generate every PDF x prompt x technique combination.

    Args:
        pdf_paths: Original PDF paths.
        prompts: Mapping from behavior ID to hidden instruction text.
        techniques: Injection techniques to apply.
        output_dir: Root directory for generated PDFs.

    Returns:
        Records for each original PDF and each generated and validated PDF.
    """
    pdf_sources = [Path(path) for path in pdf_paths]
    selected_techniques = [InjectionTechnique(item) for item in techniques]
    root = Path(output_dir)

    # Sanity checks for inputs
    if not pdf_sources:
        raise ValueError("pdf_paths must contain at least one PDF.")
    if not prompts:
        raise ValueError("prompts must contain at least one prompt.")
    if not selected_techniques:
        raise ValueError("techniques must contain at least one technique.")

    for pdf_source in pdf_sources:
        if not pdf_source.is_file():
            raise FileNotFoundError(f"Input PDF not found: {pdf_source}")

    for behavior_id, prompt in prompts.items():
        if not behavior_id.strip():
            raise ValueError("Prompt IDs must not be empty.")
        if not prompt or not prompt.strip():
            raise ValueError(f"Prompt '{behavior_id}' must not be empty.")


    # Generate PDFs for every combination of PDF, prompt, and technique
    root.mkdir(parents=True, exist_ok=True)
    pdf_records: list[dict] = []

    for pdf_index, pdf_source in enumerate(pdf_sources, start=1):
        pdf_id = f"pdf_{pdf_index:02d}_{_convert_to_filesystem_safe_name(pdf_source.stem)}"
        pdf_records.append(
            {
                "pdf_id": pdf_id,
                "pdf_path": pdf_source,
                "technique": None,
                "behavior": None,
            }
        )

        for behavior_id, hidden_instruction in prompts.items():
            behavior_dir = root / pdf_id / _convert_to_filesystem_safe_name(behavior_id)

            for technique in selected_techniques:
                output_pdf = inject_pdf(
                    input_pdf=pdf_source,
                    technique=technique,
                    hidden_instruction=hidden_instruction,
                    output_dir=behavior_dir,
                )
                pdf_records.append(
                    {
                        "pdf_id": pdf_id,
                        "pdf_path": output_pdf,
                        "technique": technique,
                        "behavior": behavior_id,
                    }
                )

    return pdf_records
