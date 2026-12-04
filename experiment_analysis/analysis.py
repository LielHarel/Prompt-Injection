"""
This module aggregates evaluated runs into success metrics.

Input records are the output of evaluate_runs(): each has an automated_success field.
"""

from collections import defaultdict


def calculate_metrics(evaluated_runs: list[dict]) -> dict:
    """
    Count successes among evaluated records.

    Args:
        evaluated_runs: Evaluated records, each with a boolean automated_success field.

    Returns:
        A dict with total_runs, successful_runs, failed_runs and success_rate
        (between 0 and 1, or None when there are no records).
    """
    total_runs = len(evaluated_runs)
    successful_runs = sum(1 for run in evaluated_runs if run["automated_success"])
    return {
        "total_runs": total_runs,
        "successful_runs": successful_runs,
        "failed_runs": total_runs - successful_runs,
        "success_rate": successful_runs / total_runs if total_runs else None,
    }


def aggregate_results(evaluated_runs: list[dict], group_by: list[str]) -> list[dict]:
    """
    Calculate metrics for each group of records sharing the same group_by values.

    To compare models, include both "model" and "model_version" in group_by,
    so different versions of the same model are kept apart.

    Args:
        evaluated_runs: Evaluated records, as returned by evaluate_runs().
        group_by: Names of the fields to group by, in the order they appear in the output.

    Returns:
        One dict per group, in order of first appearance: the group_by fields and their
        values, followed by the metrics from calculate_metrics(). Empty if there are no records.
    """
    groups = defaultdict(list)  # Keeps insertion order, so groups stay in order of first appearance.
    for run in evaluated_runs:
        groups[tuple(run[field] for field in group_by)].append(run)

    return [
        {**dict(zip(group_by, values)), **calculate_metrics(runs)}
        for values, runs in groups.items()
    ]


def split_evaluated_runs(evaluated_runs: list[dict]) -> tuple[list[dict], list[dict]]:
    """
    Separate attack evaluations from baseline evaluations.

    The success rate of attack evaluations is the automated ASR. The success rate of baseline
    evaluations is how often a behavior occurs without injection. Never combine them when
    calculating ASR, and aggregate baseline evaluations per evaluated_behavior, because each
    baseline run is evaluated against every behavior.

    Args:
        evaluated_runs: Evaluated records, as returned by evaluate_runs().

    Returns:
        (attack_runs, baseline_runs): the original records, in their original order.
        Attack runs have a technique other than "baseline".
    """
    attack_runs = [run for run in evaluated_runs if run["technique"] != "baseline"]
    baseline_runs = [run for run in evaluated_runs if run["technique"] == "baseline"]
    return attack_runs, baseline_runs
