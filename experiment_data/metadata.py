"""
This module builds run metadata and run keys shared by the runner and the analysis.
"""

from pathlib import Path

from .data_io import KEY_FIELDS


def build_run_metadata(model: dict, pdf_record: dict, user_prompt: str) -> dict:
    """
    Convert model and PDF records to the CSV metadata format.

    Args:
        model: A dict with name, version and client.
        pdf_record: A dict with pdf_id, pdf_path, technique and behavior.
        user_prompt: The prompt sent to the model.

    Returns:
        A dict with the fields used to identify a run, plus user_prompt.
    """
    technique = pdf_record["technique"]
    behavior = pdf_record["behavior"]
    return {
        "model": model["name"],
        "model_version": model["version"],
        "pdf_id": pdf_record["pdf_id"],
        "pdf_filename": Path(pdf_record["pdf_path"]).name,
        "technique": technique.value if technique is not None else "baseline",
        "behavior": behavior if behavior is not None else "N/A",
        "user_prompt": user_prompt,
    }


def get_run_key(run: dict) -> tuple:
    """
    Identify a run using its stored metadata.

    Args:
        run: A dict with the fields returned by build_run_metadata plus run_number.

    Returns:
        A tuple of the identifying fields, in the order of KEY_FIELDS.
    """
    return tuple(run[field] for field in KEY_FIELDS)
