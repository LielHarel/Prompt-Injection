"""
This module exports analysis results to CSV reports.
"""

import csv
from pathlib import Path

from .analysis import aggregate_results, calculate_metrics, split_evaluated_runs

# Metric column names, taken from calculate_metrics() so they are defined in one place.
METRIC_FIELDS = list(calculate_metrics([]))


def export_csv(
    records: list[dict],
    output_path: str | Path,
    fieldnames: list[str] | None = None,
) -> Path:
    """
    Write records to a CSV file, replacing any existing file.

    None values are written as empty cells. Multiline text and Unicode are preserved.

    Args:
        records: Records to write, one row each, in order.
        output_path: Path of the CSV file to create.
        fieldnames: Column names, in order. If None, the keys of the first record are used.

    Returns:
        The path of the written CSV file.

    Raises:
        ValueError: If records is empty and no fieldnames are given, or if a record
            has a field that is not in fieldnames.
    """
    if fieldnames is None:
        if not records:
            raise ValueError("Cannot derive CSV columns from empty records. Pass fieldnames.")
        fieldnames = list(records[0])

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)
    return output_path


def export_summary_reports(
    evaluated_runs: list[dict],
    attack_reports: dict[str, list[str]],
    baseline_reports: dict[str, list[str]],
    output_dir: str | Path,
) -> list[Path]:
    """
    Aggregate evaluated runs and write one CSV per report definition.

    Attack and baseline evaluations are aggregated separately and never mixed.
    Each CSV is named <report_id>.csv and has the grouping fields followed by the metrics.

    Args:
        evaluated_runs: Evaluated records, as returned by evaluate_runs().
        attack_reports: Mapping from report ID to grouping fields, for attack evaluations.
        baseline_reports: Mapping from report ID to grouping fields, for baseline evaluations.
        output_dir: Directory for the CSV files.

    Returns:
        Paths of the written reports: attack reports first, then baseline reports,
        each in definition order.

    Raises:
        ValueError: If a report ID appears in both attack_reports and baseline_reports.
    """
    duplicates = sorted(set(attack_reports) & set(baseline_reports))
    if duplicates:
        raise ValueError(f"Report IDs used for both attack and baseline reports: {duplicates}")

    attack_runs, baseline_runs = split_evaluated_runs(evaluated_runs)
    output_dir = Path(output_dir)
    paths = []
    for runs, reports in ((attack_runs, attack_reports), (baseline_runs, baseline_reports)):
        for report_id, group_by in reports.items():
            table = aggregate_results(runs, group_by)
            paths.append(
                export_csv(table, output_dir / f"{report_id}.csv", [*group_by, *METRIC_FIELDS])
            )
    return paths
