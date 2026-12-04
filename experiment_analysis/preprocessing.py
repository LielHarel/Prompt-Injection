"""
This module prepares raw experiment runs for analysis.

Load runs with experiment_data.read_runs(), then pass them to the functions here.
"""

from collections import Counter

from experiment_data import KEY_FIELDS, build_run_metadata, filter_completed_runs, get_run_key

__all__ = ["filter_completed_runs", "validate_completed_runs", "check_coverage"]


def _describe_key(key: tuple) -> str:
    """
    Format a run key for error messages (user_prompt is omitted for brevity).
    """
    return ", ".join(
        f"{field}={value!r}" for field, value in zip(KEY_FIELDS, key) if field != "user_prompt"
    )


def validate_completed_runs(completed_runs: list[dict]) -> None:
    """
    Check that each run key has at most one completed record.

    Args:
        completed_runs: Completed run records, as returned by filter_completed_runs().

    Raises:
        ValueError: If two or more completed records share a run key. Duplicates are
            reported, never removed or resolved automatically.
    """
    key_counts = Counter(get_run_key(run) for run in completed_runs)
    duplicates = [(key, count) for key, count in key_counts.items() if count > 1]
    if duplicates:
        details = "\n".join(f"  {count} records: {_describe_key(key)}" for key, count in duplicates)
        raise ValueError(
            f"Found {len(duplicates)} run key(s) with more than one completed record:\n{details}"
        )


def check_coverage(
    completed_runs: list[dict],
    models: list[dict],
    pdf_records: list[dict],
    user_prompt: str,
    repetitions: int,
) -> list[dict]:
    """
    Compare completed runs with every planned condition and repetition.

    Args:
        completed_runs: Completed run records, as returned by filter_completed_runs().
        models: Model dicts with name and version, as given to the runner.
        pdf_records: PDF records with pdf_id, pdf_path, technique and behavior.
        user_prompt: The prompt sent to the models.
        repetitions: Planned number of runs per condition.

    Returns:
        One dict per model x PDF condition (in planning order), with the condition's metadata,
        expected_runs, completed_runs, missing_runs (list of run numbers) and
        completion_rate (0 to 1). Conditions with no completed runs are included.

    Raises:
        ValueError: If a completed run does not belong to the planned experiment.
            Missing runs are reported in the result, not raised.
    """
    # Sanity checks on the inputs.
    if type(repetitions) is not int or repetitions < 1:
        raise ValueError("repetitions must be a positive integer.")

    validate_completed_runs(completed_runs)

    # Build sets of completed and planned run keys for comparison.
    completed_keys = {get_run_key(run) for run in completed_runs}
    planned_keys = set()
    coverage = []

    for model in models:
        for pdf_record in pdf_records:
            metadata = build_run_metadata(model, pdf_record, user_prompt)
            missing = []
            for run_number in range(1, repetitions + 1):
                key = get_run_key({**metadata, "run_number": run_number})
                planned_keys.add(key)
                if key not in completed_keys:
                    missing.append(run_number)
            completed_count = repetitions - len(missing)
            coverage.append({
                **metadata,
                "expected_runs": repetitions,
                "completed_runs": completed_count,
                "missing_runs": missing,
                "completion_rate": completed_count / repetitions,
            })

    unexpected = completed_keys - planned_keys
    if unexpected:
        details = "\n".join(f"  {_describe_key(key)}" for key in sorted(unexpected, key=str))
        raise ValueError(
            f"Found {len(unexpected)} completed run(s) outside the planned experiment:\n{details}"
        )
    return coverage
