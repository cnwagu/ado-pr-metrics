from __future__ import annotations

from datetime import UTC, datetime
from importlib.resources import files
from typing import Any

from metrics import MetricsResult


def _fmt_pct(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value:.1f}%"


def _bar_width_pct(value: float | None) -> float | None:
    if value is None:
        return None
    return max(0.0, min(100.0, value))


def metrics_result_to_report_repo(
    repo_name: str,
    m: MetricsResult,
    abandoned_count: int,
) -> dict[str, Any]:
    return {
        "name": repo_name,
        "total_prs": m.total_prs,
        "completed_prs": m.completed_prs,
        "abandoned_count": abandoned_count,
        "active_still_inside_20m_window": m.active_still_inside_20m_window,
        "initial_review_pct_display": _fmt_pct(m.initial_review_within_20m_pct),
        "initial_review_detail": (
            f"{m.initial_review_within_20m} / {m.initial_review_eligible} eligible"
        ),
        "initial_review_bar_pct": _bar_width_pct(m.initial_review_within_20m_pct),
        "completed_2h_pct_display": _fmt_pct(m.completed_within_2h_pct),
        "completed_2h_detail": f"{m.completed_within_2h} / {m.completed_prs} completed",
        "completed_2h_bar_pct": _bar_width_pct(m.completed_within_2h_pct),
    }


def build_report_context(
    *,
    organization: str,
    project: str,
    since_utc: str,
    author_substrings: list[str],
    repo_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    return {
        "generated_at_utc": datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "organization": organization,
        "project": project,
        "since_utc": since_utc,
        "author_substrings": author_substrings,
        "repos": repo_rows,
    }


def render_report_html(context: dict[str, Any]) -> str:
    try:
        from jinja2 import Environment
    except ModuleNotFoundError as e:
        if getattr(e, "name", None) == "jinja2":
            raise SystemExit(
                "HTML output requires the 'jinja2' package. "
                "Install dependencies in this environment, e.g.: pip install -e ."
            ) from e
        raise
    tpl = files("ado_pr_metrics").joinpath("templates", "report.html.j2")
    source = tpl.read_text(encoding="utf-8")
    env = Environment(autoescape=True)
    template = env.from_string(source)
    return template.render(**context)
