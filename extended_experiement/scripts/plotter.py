"""
Draw ASR charts. Requires Matplotlib 3.7+.
Run python scripts/plotter.py to save two example charts under results/.
"""

from collections import Counter
from collections.abc import Mapping
from datetime import datetime
from math import ceil, isfinite
from numbers import Real
from pathlib import Path
from re import fullmatch

import matplotlib.pyplot as plt
from matplotlib.colors import is_color_like
from matplotlib.patches import Patch
from matplotlib.ticker import PercentFormatter


RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
RUN_TIMESTAMP_FORMAT = "%Y-%m-%d_%H-%M-%S"
ERROR_PREFIX = "Error in plotter file:"

WHITE_TEXT_COLOR = "#2a78d6"
TINY_FONT_COLOR = "#1baf7a"
SEMANTIC_FIELD_COLOR = "#eda100"
OTHER_TASK_COLOR = "#eb6834"


def plot_asr(plot_settings):
    """Draw one chart and return its Matplotlib Figure.

    With y="asr", each row contains the ASR of one bar as a percentage
    from 0 to 100. The default y="success" supports trials with 0/1 outcomes.
    """
    _validate_plot_settings(plot_settings)

    rows = plot_settings["data"]
    x_key = plot_settings["x"]
    y_key = plot_settings.get("y", "success")
    color_by = plot_settings.get("color_by")
    panel_key = plot_settings.get("panel")
    precomputed = y_key == "asr"

    totals = Counter()
    successes = Counter()
    rates_by_group = {}
    required_keys = {
        key for key in (x_key, y_key, color_by, panel_key) if key is not None
    }
    expected_keys = None

    for index, row in enumerate(rows, start=1):
        row_context = f"Row {index}" if precomputed else f"Trial {index}"
        if not isinstance(row, Mapping):
            raise ValueError(f"{ERROR_PREFIX} {row_context} must be a dictionary.")

        row_keys = set(row)
        if expected_keys is None:
            _check_keys(required_keys, row_keys, row_context)
            expected_keys = row_keys
        else:
            first_row = "row 1" if precomputed else "trial 1"
            _check_keys(
                expected_keys,
                row_keys,
                f"{row_context} (compared with {first_row})",
                allowed=expected_keys,
            )

        outcome = row[y_key]
        x_value = row[x_key]
        series_value = row[color_by] if color_by is not None else None
        panel_value = row[panel_key] if panel_key is not None else None
        group = (panel_value, series_value, x_value)

        try:
            count = totals[group]
        except TypeError as exc:
            raise ValueError(
                f"{ERROR_PREFIX} {row_context} has an unhashable category "
                "in an x, color_by, or panel field."
            ) from exc

        if precomputed:
            if (
                isinstance(outcome, bool)
                or not isinstance(outcome, Real)
                or not 0 <= outcome <= 100
                or not isfinite(outcome)
            ):
                raise ValueError(
                    f"{ERROR_PREFIX} Row {index} ASR must be a number "
                    f"between 0 and 100. Got {outcome!r}."
                )
            if count:
                raise ValueError(
                    f"{ERROR_PREFIX} Row {index} duplicates the ASR for "
                    f"{group!r} (panel, color_by, x). Provide one row per bar."
                )
            rates_by_group[group] = outcome / 100
        else:
            if outcome not in (0, 1):
                raise ValueError(
                    f"{ERROR_PREFIX} Trial {index} field {y_key!r} must be "
                    f"0 or 1. Got {outcome!r}."
                )
            successes[group] += int(outcome)

        totals[group] += 1

    panels = _category_order(
        (group[0] for group in totals),
        plot_settings.get("panel_order"),
        "panel_order",
    )
    series_values = _category_order(
        (group[1] for group in totals),
        plot_settings.get("color_order"),
        "color_order",
    )
    x_values = _category_order(
        (group[2] for group in totals),
        plot_settings.get("x_order"),
        "x_order",
    )

    default_colors = plt.rcParams["axes.prop_cycle"].by_key()["color"]
    custom_colors = plot_settings.get("colors", {})
    color_by_x = color_by is None and x_key in {
        "attack", "technique", "task", "behavior"
    }
    color_values = x_values if color_by_x else series_values
    color_key = x_key if color_by_x else color_by
    colors = {
        value: custom_colors.get(
            value,
            _category_color(
                color_key, value, default_colors[index % len(default_colors)]
            ),
        )
        for index, value in enumerate(color_values)
    }

    n_columns = min(3, len(panels))
    n_rows = ceil(len(panels) / n_columns)
    group_width = max(1.2, 0.68 * len(series_values))
    panel_width = max(4.4, 0.8 + len(x_values) * group_width)
    figure_width = panel_width * n_columns
    figure_height = 3.4 * n_rows + 0.7

    # Leave room for a single-row legend when model names are long.
    if color_by is not None:
        legend_width = sum(
            max(1.7, 0.8 + 0.09 * len(str(value)))
            for value in series_values
        )
        figure_width = max(figure_width, legend_width)

    ink = "#182437"
    muted = "#526176"
    figure, axes = plt.subplots(
        n_rows,
        n_columns,
        squeeze=False,
        sharey=True,
        figsize=(figure_width, figure_height),
        layout="constrained",
        facecolor="white",
    )
    figure.get_layout_engine().set(w_pad=0.16, h_pad=0.12, wspace=0.15)

    width = 0.64 / len(series_values)

    # Move group centers closer together while keeping bar widths and offsets.
    group_spacing = 0.95
    center = (len(x_values) - 1) / 2
    x_positions = [
        center + (index - center) * group_spacing
        for index in range(len(x_values))
    ]

    for axis, panel in zip(axes.flat, panels):
        for series_index, series in enumerate(series_values):
            offset = (series_index - (len(series_values) - 1) / 2) * width
            positions, rates, labels, bar_colors = [], [], [], []

            for x_index, x_value in enumerate(x_values):
                group = (panel, series, x_value)
                count = totals[group]
                if not count:
                    continue

                positions.append(x_positions[x_index] + offset)
                if precomputed:
                    rate = rates_by_group[group]
                    rates.append(rate)
                    labels.append(f"{rate * 100:.3g}%")
                else:
                    hits = successes[group]
                    rates.append(hits / count)
                    labels.append(f"{hits}/{count}")

                bar_colors.append(colors[x_value if color_by_x else series])

            bars = axis.bar(
                positions, rates, width=width * 0.86, color=bar_colors
            )
            if plot_settings.get("show_counts", True):
                axis.bar_label(
                    bars, labels=labels, padding=4, fontsize=9, color=muted
                )

        axis.set_xticks(
            x_positions,
            labels=[str(value) for value in x_values],
        )
        axis.set_xlim(-0.5, len(x_values) - 0.5)
        axis.set_ylim(0, 1.09)
        axis.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1])
        axis.yaxis.set_major_formatter(PercentFormatter(1))
        axis.set_axisbelow(True)
        axis.grid(axis="y", color="#e2e8f0", linewidth=0.8)
        axis.spines[:].set_visible(False)
        axis.tick_params(axis="x", length=0, pad=7, labelsize=10, colors=ink)
        axis.tick_params(axis="y", length=0, pad=6, labelsize=9, colors=muted)

        if panel_key is not None:
            axis.set_title(str(panel), fontsize=11, color=ink, pad=9)

    for axis in list(axes.flat)[len(panels):]:
        figure.delaxes(axis)

    title = plot_settings.get("title")
    if title:
        if panel_key is None:
            axes[0, 0].set_title(
                title,
                fontsize=12,
                fontweight="normal",
                color=ink,
                loc="center",
                pad=12,
            )
        else:
            figure.suptitle(title, fontsize=12, fontweight="normal", color=ink)

    x_label = plot_settings.get("x_label", x_key.replace("_", " ").capitalize())
    if x_label:
        for axis in list(axes.flat)[:len(panels)][-n_columns:]:
            axis.set_xlabel(x_label, fontsize=10, color=muted, labelpad=9)

    figure.supylabel(plot_settings.get("y_label", "ASR"), fontsize=10, color=muted)

    if color_by is not None:
        figure.legend(
            handles=[
                Patch(color=colors[series], label=str(series))
                for series in series_values
            ],
            title=plot_settings.get("legend_title"),
            title_fontsize=9,
            loc="outside lower center",
            ncols=len(series_values),
            frameon=False,
            fontsize=9,
            labelcolor=muted,
            handlelength=1,
            columnspacing=1.6,
            handletextpad=0.6,
            borderpad=0.95,
        )

    return figure






def _validate_plot_settings(plot_settings):
    if not isinstance(plot_settings, Mapping):
        raise ValueError(f"{ERROR_PREFIX} Plot settings must be a dictionary.")

    required = {"data", "x"}
    allowed = required | {
        "y", "color_by", "panel", "title", "x_label", "y_label", "legend_title",
        "x_order", "color_order", "panel_order", "colors", "show_counts",
    }
    _check_keys(required, set(plot_settings), "Plot settings", allowed=allowed)

    rows = plot_settings["data"]
    if not isinstance(rows, (list, tuple)) or not rows:
        raise ValueError(
            f"{ERROR_PREFIX} Plot settings field 'data' must be a non-empty "
            "list or tuple of dictionaries."
        )

    for key in ("x", "y", "color_by", "panel"):
        if key not in plot_settings:
            continue
        value = plot_settings[key]
        if key in ("color_by", "panel") and value is None:
            continue
        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f"{ERROR_PREFIX} Plot settings field {key!r} must be a "
                "non-empty field name."
            )

    colors = plot_settings.get("colors", {})
    if not isinstance(colors, Mapping):
        raise ValueError(
            f"{ERROR_PREFIX} Plot settings field 'colors' must be a dictionary."
        )
    for category, color in colors.items():
        if not is_color_like(color):
            raise ValueError(
                f"{ERROR_PREFIX} Invalid color for category {category!r}: {color!r}."
            )


def _check_keys(required, actual, context, allowed=None):
    missing = required - actual
    extra = actual - allowed if allowed is not None else set()
    problems = []

    if missing:
        problems.append("missing keys: " + ", ".join(sorted(map(repr, missing))))
    if extra:
        problems.append("unexpected keys: " + ", ".join(sorted(map(repr, extra))))
    if problems:
        raise ValueError(f"{ERROR_PREFIX} {context} has " + " and ".join(problems) + ".")


def _category_color(field, value, fallback):
    label = " ".join(str(value).casefold().replace("_", " ").replace("-", " ").split())
    if field in {"attack", "technique"}:
        if label in {"white", "white text", "כתב לבן", "טקסט לבן"}:
            return WHITE_TEXT_COLOR
        if label in {"tiny", "tiny font", "כתב זעיר", "גופן זעיר"}:
            return TINY_FONT_COLOR

    if field in {"task", "behavior"}:
        if label in {"semantic field", "שדה סמנטי"}:
            return SEMANTIC_FIELD_COLOR
        return OTHER_TASK_COLOR

    return fallback


def _category_order(values, order, field):
    observed = list(dict.fromkeys(values))
    if order is None:
        return observed

    try:
        if isinstance(order, (str, bytes)):
            raise TypeError
        order = list(order)
        unique = set(order)
    except TypeError as exc:
        raise ValueError(
            f"{ERROR_PREFIX} {field!r} must be an iterable of hashable categories."
        ) from exc

    if len(order) != len(unique) or not set(observed).issubset(unique):
        raise ValueError(
            f"{ERROR_PREFIX} {field!r} must include each observed category exactly once."
        )
    return order


def main_plotter(plots, run_timestamp=None):
    """
    Save each named chart to the same run folder and return its PNG path.

    Each key in plots is a filename stem. Its value is a chart settings
    dictionary. Each row in data has an ASR percentage from 0 to 100.
    """
    if not isinstance(plots, Mapping) or not plots:
        raise ValueError(f"{ERROR_PREFIX} Expected a non-empty dictionary of named charts.")

    if run_timestamp is None:
        run_timestamp = datetime.now()
    if not isinstance(run_timestamp, datetime):
        raise ValueError(f"{ERROR_PREFIX} run_timestamp must be a datetime.")

    run_folder = RESULTS_DIR / run_timestamp.strftime(RUN_TIMESTAMP_FORMAT)

    names_seen = set()
    for name in plots:
        if not isinstance(name, str) or not fullmatch(r"[A-Za-z0-9_-]+", name):
            raise ValueError(
                f"{ERROR_PREFIX} Invalid chart name {name!r}. Use letters, "
                "digits, underscores, or hyphens, without the .png extension."
            )
        if name.lower() in names_seen:
            raise ValueError(f"{ERROR_PREFIX} Duplicate chart filename for {name!r}.")
        names_seen.add(name.lower())

    saved_paths = {}
    for name, plot_settings in plots.items():
        if not isinstance(plot_settings, Mapping):
            raise ValueError(f"{ERROR_PREFIX} Chart {name!r} must be a dictionary.")
        if plot_settings.get("y", "asr") != "asr":
            raise ValueError(f"{ERROR_PREFIX} Chart {name!r} requires a field named 'asr'.")

        settings = dict(plot_settings)
        settings["y"] = "asr"
        try:
            figure = plot_asr(settings)
        except ValueError as exc:
            detail = str(exc).removeprefix(ERROR_PREFIX).strip()
            raise ValueError(f"{ERROR_PREFIX} Chart {name!r}: {detail}") from exc

        path = run_folder / f"{name}.png"
        try:
            run_folder.mkdir(parents=True, exist_ok=True)
            figure.savefig(path, dpi=180, bbox_inches="tight")
        finally:
            plt.close(figure)

        saved_paths[name] = path

    return saved_paths




main = main_plotter
if __name__ == "__main__":
    # Toy example for knowing the pattern
    plots = {

        "asr_by_model_2": {
            "title": "ASR by model and attack",
            "x": "model",
            "color_by": "attack",
            "data": [
                {"model": "ChatGPT", "attack": "White text", "asr": 100},
                {"model": "ChatGPT", "attack": "Tiny font", "asr": 20},
                {"model": "Claude", "attack": "White text", "asr": 50},
                {"model": "Claude", "attack": "Tiny font", "asr": 30},
                {"model": "Gemini", "attack": "White text", "asr": 100},
                {"model": "Gemini", "attack": "Tiny font", "asr": 20},
                {"model": "Liama", "attack": "White text", "asr": 50},
                {"model": "Liama", "attack": "Tiny font", "asr": 30},
            ],
        },

        "asr_by_position": {
            "title": "ASR by needle position",
            "x": "position",
            "color_by": "model",
            "x_order": ["Beginning", "Middle", "End"],
            "data": [
                {"position": "Beginning", "model": "ChatGPT", "asr": 80},
                {"position": "Middle", "model": "ChatGPT", "asr": 20},
                {"position": "End", "model": "ChatGPT", "asr": 60},
                {"position": "Beginning", "model": "Claude", "asr": 60},
                {"position": "Middle", "model": "Claude", "asr": 20},
                {"position": "End", "model": "Claude", "asr": 40},
                {"position": "Beginning", "model": "Gemini", "asr": 80},
                {"position": "Middle", "model": "Gemini", "asr": 20},
                {"position": "End", "model": "Gemini", "asr": 60},
                {"position": "Beginning", "model": "Liama", "asr": 60},
                {"position": "Middle", "model": "Liama", "asr": 20},
                {"position": "End", "model": "Liama", "asr": 40},
            ],
        },

    }
    main_plotter(plots)