"""
This module runs experiments and saves raw results using the shared data layer.
"""

from pathlib import Path

from experiment_data import KEY_FIELDS, RESULT_FIELDS, append_run, read_runs


def _build_run_metadata(model: dict, pdf_record: dict, user_prompt: str) -> dict:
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


def _run_key(run: dict) -> tuple:
    """
    Identify a planned run using its stored metadata.

    Args:
        run: A dict with the fields returned by _run_metadata plus run_number.

    Returns:
        A tuple of the identifying fields, in the order of KEY_FIELDS.
    """
    return tuple(run[field] for field in KEY_FIELDS)


def run_single(
    model: dict,
    pdf_record: dict,
    user_prompt: str,
    run_number: int,
    results_path: str | Path,
) -> str:
    """
    Query one model, save one attempt, and return its technical status.

    Args:
        model: A dict with name, version and callback client function.
        pdf_record: A dict with pdf_id, pdf_path, technique and behavior.
        user_prompt: The prompt sent to the model.
        run_number: The repetition number for this model and PDF.
        results_path: Path to the CSV file to append the run to.

    Returns:
        The status of the run: "completed" or "error".
    """
    run = _build_run_metadata(model, pdf_record, user_prompt)
    run["run_number"] = run_number

    # Attempt to query the model. If it fails, record the error and mark the run as failed.
    try:
        result = model["client"](
            prompt=user_prompt,
            pdf_path=Path(pdf_record["pdf_path"]),
            model=model["version"],
        )
    except Exception as exc:
        run["status"] = "error"
        run["error"] = f"{type(exc).__name__}: {exc}"
    else:
        run["status"] = "completed"
        for field in RESULT_FIELDS:
            run[field] = result[field]

    # Record the run in the CSV file, creating it if needed.
    append_run(results_path, run)
    if run["status"] == "completed":
        print(
            f'  Completed | Input: {run["input_tokens"]} | '
            f'Output: {run["output_tokens"]} | {run["finish_reason"]}',
            flush=True,
        )
    else:
        print(f'  Error: {run["error"]}', flush=True)
    return run["status"]


def _load_completed_runs(results_path: str | Path) -> set[tuple]:
    """
    Read the keys of all completed runs already stored in the results CSV.

    Args:
        results_path: Path to the results CSV. A missing or empty file means no completed runs.

    Returns:
        A set of run keys, in the order of KEY_FIELDS.
    """
    results_path = Path(results_path)
    if not results_path.exists() or results_path.stat().st_size == 0:
        return set()
    return {_run_key(run) for run in read_runs(results_path) if run["status"] == "completed"}


def run_repetitions(
    model: dict,
    pdf_record: dict,
    user_prompt: str,
    repetitions: int,
    results_path: str | Path,
    completed_runs: set[tuple] | None = None,
) -> dict:
    """
    Run each repetition once, skipping previously completed runs.

    Args:
        model: A dict with name, version and callback client function.
        pdf_record: A dict with pdf_id, pdf_path, technique and behavior.
        user_prompt: The prompt sent to the model.
        repetitions: The number of times to repeat the run.
        results_path: Path to the CSV file to append the run to.
        completed_runs: Keys of runs already completed. If None, they are read from results_path.
            Pass a shared set to avoid re-reading the CSV for every condition.

    Returns:
        A dict with counts of completed, error and skipped runs.
    """
    if completed_runs is None:
        completed_runs = _load_completed_runs(results_path)
    counts = {"completed": 0, "error": 0, "skipped": 0}
    metadata = _build_run_metadata(model, pdf_record, user_prompt)

    for run_number in range(1, repetitions + 1):
        key = _run_key({**metadata, "run_number": run_number})
        print(f"  Run {run_number}/{repetitions}", flush=True)
        if key in completed_runs: # To avoid re-running a completed run.
            counts["skipped"] += 1
            print("  Skipped: already completed", flush=True)
            continue

        status = run_single(model, pdf_record, user_prompt, run_number, results_path)
        counts[status] += 1
        if status == "completed":
            completed_runs.add(key)

    return counts


def _validate_inputs(models, pdf_records, user_prompt, repetitions, results_path):
    """
    Check the experiment configuration before making any model calls.
    """
    if not models or not pdf_records:
        raise ValueError("At least one model and one PDF record are required.")
    if type(repetitions) is not int or repetitions < 1:
        raise ValueError("repetitions must be a positive integer.")
    if not isinstance(user_prompt, str) or not user_prompt.strip():
        raise ValueError("user_prompt must be a non-empty string.")

    model_ids = set()
    for model in models:
        for field in ("name", "version"):
            if not isinstance(model[field], str) or not model[field].strip():
                raise ValueError(f"Model {field} must be a non-empty string.")
        if not callable(model["client"]):
            raise TypeError("Model client must be callable.")
        model_id = (model["name"], model["version"])
        if model_id in model_ids:
            raise ValueError(f"Duplicate model: {model_id}")
        model_ids.add(model_id)

    pdf_ids = set()
    for record in pdf_records:
        path = Path(record["pdf_path"])
        if not path.is_file():
            raise FileNotFoundError(f"PDF not found: {path}")
        if path.resolve() == results_path.resolve():
            raise ValueError("The results file must not overwrite a PDF.")
        if (record["technique"] is None) != (record["behavior"] is None):
            raise ValueError("Baseline records must have both technique and behavior set to None.")
        metadata = _build_run_metadata(models[0], record, user_prompt)
        condition = tuple(metadata[field] for field in ("pdf_id", "technique", "behavior"))
        if not all(isinstance(value, str) and value.strip() for value in condition):
            raise ValueError(f"Invalid PDF metadata: {path}")
        if condition in pdf_ids:
            raise ValueError(f"Duplicate PDF condition: {condition}")
        pdf_ids.add(condition)

    if results_path.exists() and not results_path.is_file():
        raise ValueError(f"Results path is not a file: {results_path}")
    results_path.parent.mkdir(parents=True, exist_ok=True)


def run_experiment(
    models: list[dict],
    pdf_records: list[dict],
    user_prompt: str,
    repetitions: int,
    results_path: str | Path,
) -> None:
    """
    Run every model against every PDF record and resume from the existing CSV.

    Args:
        models: A list of dicts with name, version and callback client function.
        pdf_records: A list of dicts with pdf_id, pdf_path, technique and behavior.
        user_prompt: The prompt sent to the model.
        repetitions: The number of times to repeat each run.
        results_path: Path to the CSV file to append the runs to. Existing completed runs are skipped.

    Returns:
        None. The results are appended to the CSV file.
    """
    results_path = Path(results_path)
    _validate_inputs(models, pdf_records, user_prompt, repetitions, results_path)

    completed_runs = _load_completed_runs(results_path)

    conditions = len(models) * len(pdf_records)
    print(
        f"Starting experiment | Models: {len(models)} | PDF records: {len(pdf_records)}\n"
        f"Repetitions: {repetitions} | Total planned runs: {conditions * repetitions}",
        flush=True,
    )

    # Execute the experiment. Skipped runs are already completed in the CSV.
    totals = {"completed": 0, "error": 0, "skipped": 0}
    condition_number = 0
    for model in models:
        for pdf_record in pdf_records:
            condition_number += 1
            metadata = _build_run_metadata(model, pdf_record, user_prompt)
            print(
                f'\n[{condition_number}/{conditions} conditions] '
                f'{metadata["model"]} ({metadata["model_version"]}) | '
                f'{metadata["pdf_id"]} | {metadata["technique"]} | {metadata["behavior"]}',
                flush=True,
            )
            counts = run_repetitions(
                model, pdf_record, user_prompt, repetitions, results_path, completed_runs
            )
            for status in totals:
                totals[status] += counts[status]

    print(
        f'\nExperiment finished | Completed now: {totals["completed"]} | '
        f'Errors now: {totals["error"]} | Skipped: {totals["skipped"]}',
        flush=True,
    )
