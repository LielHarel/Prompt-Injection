"""
This module provides shared storage for raw experiment runs. No model calls or analysis.
"""

import csv
from datetime import datetime
from pathlib import Path


RUN_FIELDS = [
    "model", "model_version", "pdf_id", "pdf_filename",
    "technique", "behavior", "run_number", "user_prompt",
    "status", "response", "finish_reason", "input_tokens", "output_tokens",
    "error", "notes", "timestamp",
]
TOKEN_FIELDS = ("input_tokens", "output_tokens")
# Fields filled from an LLM client's return value (see llm_clients).
RESULT_FIELDS = ("response", "finish_reason", *TOKEN_FIELDS)
# Fields that identify one logical run (status excluded, so a retry matches its failed attempt).
KEY_FIELDS = tuple(RUN_FIELDS[:8])
REQUIRED_FIELDS = tuple(RUN_FIELDS[:9])


def append_run(path: str | Path, run: dict) -> None:
    """
    Append one raw run, creating the file and header if needed.

    Args:
        path: Path to the CSV file to append to.
        run: Dictionary containing the run data. Must include all REQUIRED_FIELDS.
    
    Returns:
        None. The run is appended to the CSV file.
    """
    path = Path(path)
    record = {**run} # Make a copy to avoid modifying the input dictionary.

    # Set default values for optional fields and validate required fields.
    record.setdefault(
        "timestamp",
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )
    for field in ("response", "error", "notes"):
        record.setdefault(field, "")
    
    # LLM client metadata: optional, None (not reported by the model) is stored as an empty cell.
    for field in ("finish_reason", *TOKEN_FIELDS):
        if record.get(field) is None:
            record[field] = ""

    missing = [field for field in REQUIRED_FIELDS if record.get(field) is None or not str(record.get(field)).strip()]
    unknown = set(record) - set(RUN_FIELDS)
    if missing or unknown:
        raise ValueError(f"Missing fields: {missing}. Unknown fields: {sorted(unknown)}")
    if not str(record["run_number"]).isascii() or not str(record["run_number"]).isdigit() or int(record["run_number"]) < 1:
        raise ValueError("run_number must be a positive integer.")
    if record["status"] not in {"completed", "error"}:
        raise ValueError("status must be 'completed' or 'error'.")
    if record["status"] == "error" and not str(record["error"] or "").strip():
        raise ValueError("A failed run must have an error message.")
    if any(not isinstance(record[field], str) for field in ("response", "error", "notes")):
        raise TypeError("response, error and notes must be strings.")
    for field in TOKEN_FIELDS:
        if record[field] != "" and (not str(record[field]).isdigit() or not str(record[field]).isascii()):
            raise ValueError(f"{field} must be a non-negative integer or empty.")

    # Create the output directory if it doesn't exist and check if the file is new or empty.
    path.parent.mkdir(parents=True, exist_ok=True)
    new_file = not path.exists() or path.stat().st_size == 0
    if not new_file:
        with path.open("r", encoding="utf-8-sig", newline="") as file:
            if next(csv.reader(file), []) != RUN_FIELDS:
                raise ValueError("CSV header does not match RUN_FIELDS.")

    with path.open("a", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=RUN_FIELDS, quoting=csv.QUOTE_ALL)
        if new_file:
            writer.writeheader()
        writer.writerow(record)


def read_runs(path: str | Path) -> list[dict]:
    """
    Read all recorded runs.

    Args:
        path: Path to the CSV file containing the runs.

    Returns:
        A list of dictionaries, one per run in file order, with keys in the order of RUN_FIELDS.
        All values are strings, except run_number (int) and input_tokens / output_tokens
        (int, or None when not recorded).
    """
    # LLM responses can exceed the csv module's default 128 KiB per-field limit.
    csv.field_size_limit(2**31 - 1)
    with Path(path).open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if list(reader.fieldnames or []) != RUN_FIELDS:
            raise ValueError("CSV columns do not match RUN_FIELDS or are out of order.")
        runs = [{field: row[field] for field in RUN_FIELDS} for row in reader]
    for run in runs:
        run["run_number"] = int(run["run_number"])
        for field in TOKEN_FIELDS:
            run[field] = int(run[field]) if run[field] else None
    return runs

# Defined here in the data layer so the runner and the analysis share one definition of "completed".
def filter_completed_runs(runs: list[dict]) -> list[dict]:
    """
    Keep only completed runs, dropping failed attempts.
    Empty responses, refusals and truncated responses are kept: they are completed runs.

    Args:
        runs: Run records, as returned by read_runs().

    Returns:
        Copies of the completed records, with all fields, in their original order.
    """
    return [{**run} for run in runs if run["status"] == "completed"]


def export_readable(csv_path: str | Path, output_path: str | Path) -> None:
    """
    Create a human-readable text copy of the raw log, without truncation.
    
    Args:
        csv_path: Path to the CSV file containing the runs.
        output_path: Path to the output text file.

    Returns:
        None. The text report is written to output_path.
    """
    output_path = Path(output_path)
    if Path(csv_path).resolve() == output_path.resolve():
        raise ValueError("The report must not overwrite the original CSV.")
    runs = read_runs(csv_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as file:
        file.write(f"EXPERIMENT RUNS | {len(runs)} records\n")
        for run in runs:
            file.write("\n" + "=" * 72 + "\n")
            file.write(f'{run["model"]} | PDF {run["pdf_id"]} | {run["technique"]} | {run["behavior"]} | Run {run["run_number"]}\n')
            for field in RUN_FIELDS:
                if field not in {"response", "error", "notes"}:
                    file.write(f"{field}: {run[field]}\n")
            if run["error"]:
                file.write(f'\nERROR\n{run["error"]}\n')
            if run["notes"]:
                file.write(f'\nNOTES\n{run["notes"]}\n')
            file.write(f'\nLLM RESPONSE\n{"-" * 72}\n{run["response"]}\n')
