from __future__ import annotations

import base64
from datetime import UTC, datetime
from importlib.resources import files
from typing import Any
from urllib.parse import quote

from metrics import MetricsResult


def _ado_pr_web_href(
    organization: str,
    project: str,
    repository_name: str,
    pull_request_id: int,
) -> str:
    o = quote(organization, safe="")
    p = quote(project, safe="")
    r = quote(repository_name, safe="")
    return f"https://dev.azure.com/{o}/{p}/_git/{r}/pullrequest/{pull_request_id}"


def pull_request_row_for_report(
    pr: dict[str, Any],
    *,
    organization: str,
    project: str,
    repository_name: str,
) -> dict[str, Any]:
    raw_id = pr.get("pullRequestId")
    title = (pr.get("title") or "").strip() or "(no title)"
    status = (pr.get("status") or "").strip() or "unknown"
    if raw_id is None:
        return {
            "id": None,
            "title": title,
            "status": status,
            "href": None,
        }
    pid = int(raw_id)
    return {
        "id": pid,
        "title": title,
        "status": status,
        "href": _ado_pr_web_href(organization, project, repository_name, pid),
    }


def _fmt_pct(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value:.1f}%"


def _fmt_avg_minutes(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value:.1f} min"


def _bar_width_pct(value: float | None) -> float | None:
    if value is None:
        return None
    return max(0.0, min(100.0, value))


def metrics_result_to_report_repo(
    repo_name: str,
    m: MetricsResult,
    abandoned_count: int,
    *,
    pull_requests: list[dict[str, Any]] | None = None,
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
        "initial_review_incl_abandoned_pct_display": _fmt_pct(
            m.initial_review_incl_abandoned_pct
        ),
        "initial_review_incl_abandoned_detail": (
            f"{m.initial_review_incl_abandoned_within_20m} / "
            f"{m.initial_review_incl_abandoned_eligible} eligible"
        ),
        "initial_review_incl_abandoned_bar_pct": _bar_width_pct(
            m.initial_review_incl_abandoned_pct
        ),
        "completed_2h_pct_display": _fmt_pct(m.completed_within_2h_pct),
        "completed_2h_detail": f"{m.completed_within_2h} / {m.completed_prs} completed",
        "completed_2h_bar_pct": _bar_width_pct(m.completed_within_2h_pct),
        "avg_initial_review_display": _fmt_avg_minutes(m.avg_initial_review_minutes),
        "avg_initial_review_detail": (
            f"{m.avg_initial_review_sample_count} PRs with ≥1 reviewer comment "
            f"(active, completed, abandoned)"
        ),
        "pull_requests": list(pull_requests) if pull_requests is not None else [],
    }


def build_report_context(
    *,
    organization: str,
    project: str,
    since_utc: str,
    author_substrings: list[str],
    repo_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    now_utc = datetime.now(UTC)
    return {
        "generated_at_utc": now_utc.strftime("%Y-%m-%d %H:%M:%S UTC"),
        "report_date": now_utc.strftime("%Y-%m-%d"),
        "organization": organization,
        "project": project,
        "since_utc": since_utc,
        "author_substrings": author_substrings,
        "repos": repo_rows,
    }


def _logo_data_uri() -> str | None:
    root = files("ado_pr_metrics")
    logo = root.joinpath("static", "midmark-logo.png")
    try:
        if not logo.is_file():
            return None
        data = logo.read_bytes()
    except OSError:
        return None
    if not data:
        return None
    b64 = base64.standard_b64encode(data).decode("ascii")
    return f"data:image/png;base64,{b64}"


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
    ctx = dict(context)
    if "logo_data_uri" not in ctx:
        ctx["logo_data_uri"] = _logo_data_uri()
    return template.render(**ctx)
