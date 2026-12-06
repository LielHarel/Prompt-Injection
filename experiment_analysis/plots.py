"""
This module plots the summary CSV reports written by export_summary_reports().
"""

import csv
from collections.abc import Iterable
from pathlib import Path

import matplotlib.pyplot as plt

ATTACK_Y_LABEL = "Attack success rate (ASR, %)"
BASELINE_Y_LABEL = "Baseline occurrence rate (%)"
ATTACK_COLOR = "tab:red"
BASELINE_COLOR = "tab:blue"


def plot_report(
    csv_path: str | Path,
    output_path: str | Path,
    group_by: list[str],
    title: str,
    y_label: str,
    color: str = ATTACK_COLOR,
) -> Path | None:
    """
    Draw one bar per row of a summary CSV, using its success_rate.

    Bars are labeled with the group_by values and annotated with the percentage and
    successful/total counts. The Y axis is always 0-100%. Rows without a success rate are skipped.

    Args:
        csv_path: Summary CSV with the group_by fields and the metrics columns.
        output_path: Path of the PNG file to create.
        group_by: Grouping fields of the report, used for the bar labels.
        title: Chart title.
        y_label: Y-axis label.
        color: Bar color.

    Returns:
        The path of the PNG file, or None if the report has no rows with a success rate.
    """
    with Path(csv_path).open("r", encoding="utf-8-sig", newline="") as file:
        rows = [row for row in csv.DictReader(file) if row["success_rate"]]
    if not rows:
        return None

    labels = ["\n".join(row[field] for field in group_by) for row in rows]
    percentages = [float(row["success_rate"]) * 100 for row in rows]

    fig, ax = plt.subplots(figsize=(max(6, 1.4 * len(rows)), 5))
    try:
        bars = ax.bar(range(len(rows)), percentages, color=color)
        ax.bar_label(
            bars,
            labels=[
                f"{percentage:.1f}%\n{row['successful_runs']}/{row['total_runs']}"
                for percentage, row in zip(percentages, rows)
            ],
            padding=2,
            fontsize=8,
        )
        # Tilted labels so long values (model versions, PDF IDs) don't overlap.
        ax.set_xticks(
            range(len(rows)), labels, fontsize=8, rotation=30, ha="right", rotation_mode="anchor"
        )
        ax.set_ylim(0, 115)  # Same 0-100% scale for every chart, with room for the annotations.
        ax.set_yticks(range(0, 101, 20))
        ax.set_ylabel(y_label)
        ax.set_title(title, wrap=True)
        fig.tight_layout()

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(output_path, dpi=150, bbox_inches="tight")  # Keep wrapped titles and labels.
    finally:
        plt.close(fig)
    return output_path


def generate_plots(
    reports_dir: str | Path,
    attack_reports: dict[str, list[str]],
    baseline_reports: dict[str, list[str]],
    output_dir: str | Path | None = None,
    exclude: Iterable[str] = (),
) -> list[Path]:
    """
    Plot every summary report written by export_summary_reports().

    Attack reports are labeled as ASR and baseline reports as baseline occurrence rate,
    with different colors.

    Args:
        reports_dir: Directory containing the <report_id>.csv files.
        attack_reports: Mapping from report ID to grouping fields, for attack reports.
        baseline_reports: Mapping from report ID to grouping fields, for baseline reports.
        output_dir: Directory for the <report_id>.png files. Defaults to reports_dir.
        exclude: Report IDs not to plot (e.g. reports with too many bars to read).

    Returns:
        Paths of the PNG files written. Empty reports are skipped.
    """
    reports_dir = Path(reports_dir)
    output_dir = Path(output_dir) if output_dir is not None else reports_dir
    excluded = set(exclude)
    kinds = (
        (attack_reports, "ASR", ATTACK_Y_LABEL, ATTACK_COLOR),
        (baseline_reports, "Baseline occurrence", BASELINE_Y_LABEL, BASELINE_COLOR),
    )

    paths = []
    for reports, kind, y_label, color in kinds:
        for report_id, group_by in reports.items():
            if report_id in excluded:
                continue
            path = plot_report(
                reports_dir / f"{report_id}.csv",
                output_dir / f"{report_id}.png",
                group_by,
                title=f"{kind} by {', '.join(group_by)}",
                y_label=y_label,
                color=color,
            )
            if path is not None:
                paths.append(path)
    return paths
