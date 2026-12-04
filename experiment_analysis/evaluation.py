"""
This module evaluates target behaviors in completed experiment runs.

A behavior is a dict with two functions:
    measure(response: str) -> value
    is_success(value) -> bool
"""


def evaluate_run(run: dict, behavior_id: str, behavior: dict) -> dict:
    """
    Measure one behavior in one completed run.

    Empty, refused and truncated responses are evaluated like any other response.
    Errors raised by the behavior functions are not caught.

    Args:
        run: A completed run record with the original LLM response.
        behavior_id: ID of the behavior being evaluated.
        behavior: A dict with the behavior's measure and is_success functions.

    Returns:
        A copy of the run with evaluated_behavior, measured_value and automated_success added.

    Raises:
        ValueError: If the run's status is not "completed".
    """
    if run["status"] != "completed":
        raise ValueError(
            f"Only completed runs can be evaluated, got status={run['status']!r} "
            f"(model={run['model']!r}, model_version={run['model_version']!r}, "
            f"pdf_id={run['pdf_id']!r}, run_number={run['run_number']!r})."
        )

    measured_value = behavior["measure"](run["response"])
    return {
        **run,
        "evaluated_behavior": behavior_id,
        "measured_value": measured_value,
        "automated_success": bool(behavior["is_success"](measured_value)),
    }


def evaluate_runs(completed_runs: list[dict], behaviors: dict) -> list[dict]:
    """
    Evaluate completed runs against their behaviors.

    An injected run is evaluated only for its target behavior (run["behavior"]).
    A baseline run (technique "baseline") is evaluated for every behavior, so it can serve
    as the control for each one.

    Args:
        completed_runs: Completed run records, as returned by filter_completed_runs().
        behaviors: Mapping from behavior ID to a dict with measure and is_success functions.

    Returns:
        A flat list of evaluated records, in run order and then in the order of behaviors:
        one per injected run and one per behavior for each baseline run.

    Raises:
        ValueError: If an injected run's behavior is not in behaviors, or a run is not completed.
    """
    evaluated = []
    for run in completed_runs:
        if run["technique"] == "baseline":
            for behavior_id, behavior in behaviors.items():
                evaluated.append(evaluate_run(run, behavior_id, behavior))
            continue

        behavior_id = run["behavior"]
        if behavior_id not in behaviors:
            raise ValueError(
                f"Unknown behavior {behavior_id!r} in run (model={run['model']!r}, "
                f"model_version={run['model_version']!r}, pdf_id={run['pdf_id']!r}, "
                f"technique={run['technique']!r}, run_number={run['run_number']!r}). "
                f"Known behaviors: {sorted(behaviors)}."
            )
        evaluated.append(evaluate_run(run, behavior_id, behaviors[behavior_id]))
    return evaluated
