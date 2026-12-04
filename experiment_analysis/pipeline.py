"""
This module runs the full analysis: raw results CSV -> CSV reports and plots.
"""

from collections.abc import Iterable
from pathlib import Path

from experiment_data import RUN_FIELDS, filter_completed_runs, read_runs

from .analysis import calculate_metrics, split_evaluated_runs
from .evaluation import evaluate_runs
from .plots import generate_plots
from .preprocessing import check_coverage, validate_completed_runs
from .reports import export_csv, export_summary_reports

# Columns of evaluated_runs.csv: the stored run fields plus those added by evaluate_run().
# Given explicitly so the file has a header even when there are no evaluated runs.
EVALUATED_RUN_FIELDS = [*RUN_FIELDS, "evaluated_behavior", "measured_value", "automated_success"]


def analyze_experiment(
    results_path: str | Path,
    output_dir: str | Path,
    models: list[dict],
    pdf_records: list[dict],
    user_prompt: str,
    repetitions: int,
    behaviors: dict,
    attack_reports: dict[str, list[str]],
    baseline_reports: dict[str, list[str]],
    exclude_plots: Iterable[str] = (),
) -> list[Path]:
    """
    Analyze the raw results and write all reports and plots. The results CSV is only read.

    Missing runs are reported in coverage.csv and do not stop the analysis.
    Technical errors are excluded before evaluation, so they never count as failed attacks.

    Args:
        results_path: The raw results CSV written by the runner.
        output_dir: Directory for the CSV reports and PNG plots.
        models: Model dicts with name and version, as given to the runner.
        pdf_records: PDF records with pdf_id, pdf_path, technique and behavior.
        user_prompt: The prompt sent to the models.
        repetitions: Planned number of runs per condition.
        behaviors: Mapping from behavior ID to a dict with measure and is_success functions.
        attack_reports: Mapping from report ID to grouping fields, for attack evaluations.
        baseline_reports: Mapping from report ID to grouping fields, for baseline evaluations.
        exclude_plots: Report IDs to export as CSV but not plot.

    Returns:
        Paths of all written files: coverage, evaluated runs, summary reports, then plots.

    Raises:
        ValueError: If completed runs are duplicated or do not belong to the planned experiment.
    """
    output_dir = Path(output_dir)

    runs = read_runs(results_path)
    completed_runs = filter_completed_runs(runs)
    validate_completed_runs(completed_runs)
    coverage = check_coverage(completed_runs, models, pdf_records, user_prompt, repetitions)
    evaluated_runs = evaluate_runs(completed_runs, behaviors)

    paths = [
        export_csv(coverage, output_dir / "coverage.csv"),
        export_csv(evaluated_runs, output_dir / "evaluated_runs.csv", EVALUATED_RUN_FIELDS),
    ]
    paths += export_summary_reports(evaluated_runs, attack_reports, baseline_reports, output_dir)
    paths += generate_plots(output_dir, attack_reports, baseline_reports, exclude=exclude_plots)

    attack_runs, _ = split_evaluated_runs(evaluated_runs)
    overall = calculate_metrics(attack_runs)
    asr = "N/A" if overall["success_rate"] is None else (
        f"{overall['success_rate']:.1%} ({overall['successful_runs']}/{overall['total_runs']})"
    )
    print(
        f"\nAnalysis summary\n"
        f"  Completed runs:    {len(completed_runs)}\n"
        f"  Technical errors:  {len(runs) - len(completed_runs)} (failed attempts, excluded)\n"
        f"  Missing runs:      {sum(len(condition['missing_runs']) for condition in coverage)}\n"
        f"  Overall ASR:       {asr} (attack evaluations only)\n"
        f"  Files written:     {len(paths)} in {output_dir}"
    )
    return paths
