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
    if value > 60:
        rounded_minutes = int(round(value))
        hours, minutes = divmod(rounded_minutes, 60)
        return f"{hours} hr {minutes} min"
    return f"{value:.1f} min"


def _bar_width_pct(value: float | None) -> float | None:
    if value is None:
        return None
    return max(0.0, min(100.0, value))


def _approver_chart_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for row in rows:
        approver_id = str(row.get("approver_id", ""))
        approver_label = str(
            row.get("approver_label") or row.get("approver_id") or "Unknown"
        )
        identity_haystack = f"{approver_id} {approver_label}".lower()
        if "microsoft.visualstudio" in identity_haystack:
            continue
        avg_minutes = float(row.get("avg_minutes", 0.0))
        normalized.append(
            {
                "approver_id": approver_id,
                "approver_label": approver_label,
                "avg_minutes": avg_minutes,
                "avg_minutes_display": _fmt_avg_minutes(avg_minutes),
                "sample_count": int(row.get("sample_count", 0)),
            }
        )
    max_minutes = max((r["avg_minutes"] for r in normalized), default=0.0)
    for row in normalized:
        row["height_pct"] = 0.0 if max_minutes <= 0 else 100.0 * row["avg_minutes"] / max_minutes
    return normalized


def metrics_result_to_report_repo(
    repo_name: str,
    m: MetricsResult,
    abandoned_count: int,
    *,
    pull_requests: list[dict[str, Any]] | None = None,
    is_overall: bool = False,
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
        "approver_initial_review_chart_rows": (
            _approver_chart_rows(
                [
                    {
                        "approver_id": row.approver_id,
                        "approver_label": row.approver_label,
                        "avg_minutes": row.avg_minutes,
                        "sample_count": row.sample_count,
                    }
                    for row in m.approver_initial_review_avg_rows
                ]
            )
            if is_overall
            else []
        ),
        "is_overall": is_overall,
        "pull_requests": list(pull_requests) if pull_requests is not None else [],
    }


def aggregate_metrics_to_report_repo(
    *,
    repo_name: str,
    total_prs: int,
    completed_prs: int,
    abandoned_count: int,
    active_still_inside_20m_window: int,
    initial_review_within_20m: int,
    initial_review_eligible: int,
    initial_review_incl_abandoned_within_20m: int,
    initial_review_incl_abandoned_eligible: int,
    completed_within_2h: int,
    avg_initial_review_minutes: float | None,
    avg_initial_review_sample_count: int,
    approver_initial_review_avg_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    completed_within_2h_pct: float | None = None
    if completed_prs > 0:
        completed_within_2h_pct = 100.0 * completed_within_2h / completed_prs

    initial_review_within_20m_pct: float | None = None
    if initial_review_eligible > 0:
        initial_review_within_20m_pct = (
            100.0 * initial_review_within_20m / initial_review_eligible
        )

    initial_review_incl_abandoned_pct: float | None = None
    if initial_review_incl_abandoned_eligible > 0:
        initial_review_incl_abandoned_pct = (
            100.0
            * initial_review_incl_abandoned_within_20m
            / initial_review_incl_abandoned_eligible
        )

    return {
        "name": repo_name,
        "total_prs": total_prs,
        "completed_prs": completed_prs,
        "abandoned_count": abandoned_count,
        "active_still_inside_20m_window": active_still_inside_20m_window,
        "initial_review_pct_display": _fmt_pct(initial_review_within_20m_pct),
        "initial_review_detail": (
            f"{initial_review_within_20m} / {initial_review_eligible} eligible"
        ),
        "initial_review_bar_pct": _bar_width_pct(initial_review_within_20m_pct),
        "initial_review_incl_abandoned_pct_display": _fmt_pct(
            initial_review_incl_abandoned_pct
        ),
        "initial_review_incl_abandoned_detail": (
            f"{initial_review_incl_abandoned_within_20m} / "
            f"{initial_review_incl_abandoned_eligible} eligible"
        ),
        "initial_review_incl_abandoned_bar_pct": _bar_width_pct(
            initial_review_incl_abandoned_pct
        ),
        "completed_2h_pct_display": _fmt_pct(completed_within_2h_pct),
        "completed_2h_detail": f"{completed_within_2h} / {completed_prs} completed",
        "completed_2h_bar_pct": _bar_width_pct(completed_within_2h_pct),
        "avg_initial_review_display": _fmt_avg_minutes(avg_initial_review_minutes),
        "avg_initial_review_detail": (
            f"{avg_initial_review_sample_count} PRs with ≥1 reviewer comment "
            f"(active, completed, abandoned)"
        ),
        "approver_initial_review_chart_rows": _approver_chart_rows(
            approver_initial_review_avg_rows
        ),
        "is_overall": True,
        "pull_requests": [],
    }


def _build_comment_analysis_summary(
    comments: list[dict[str, Any]],
    analysis: dict[str, Any] | None,
) -> dict[str, Any]:
    """Build summary stats for comment analysis display in the report."""
    total = len(comments)
    if not analysis or not analysis.get("comments"):
        return {
            "has_analysis": False,
            "total_comments": total,
            "categories": [],
            "by_reviewer": [],
            "classified_comments": [],
        }

    classified = analysis["comments"]
    category_counts: dict[str, int] = {}
    by_reviewer: dict[str, dict[str, int]] = {}
    for item in classified:
        cat = item.get("category", "uncategorized")
        category_counts[cat] = category_counts.get(cat, 0) + 1
        reviewer = item.get("reviewer_name", "Unknown")
        if reviewer not in by_reviewer:
            by_reviewer[reviewer] = {}
        by_reviewer[reviewer][cat] = by_reviewer[reviewer].get(cat, 0) + 1

    classified_total = len(classified)
    categories = []
    category_order = ["significant_issue", "minor_suggestion", "clarification", "nitpick_style"]
    category_labels = {
        "nitpick_style": "Style / Standard",
        "minor_suggestion": "Minor Suggestion",
        "significant_issue": "Significant Issue",
        "clarification": "Clarification",
    }
    category_colors = {
        "nitpick_style": "#6cb4ee",
        "minor_suggestion": "#f5c542",
        "significant_issue": "#e05252",
        "clarification": "#8bc78b",
    }
    for cat in category_order:
        count = category_counts.pop(cat, 0)
        pct = (100.0 * count / classified_total) if classified_total > 0 else 0.0
        categories.append({
            "key": cat,
            "label": category_labels.get(cat, cat),
            "count": count,
            "pct": round(pct, 1),
            "color": category_colors.get(cat, "#999"),
        })
    for cat, count in sorted(category_counts.items()):
        pct = (100.0 * count / classified_total) if classified_total > 0 else 0.0
        categories.append({
            "key": cat,
            "label": cat.replace("_", " ").title(),
            "count": count,
            "pct": round(pct, 1),
            "color": "#999",
        })

    reviewer_rows = []
    all_cats = [c["key"] for c in categories]
    for reviewer_name, cats in sorted(by_reviewer.items()):
        reviewer_total = sum(cats.values())
        row_cats = []
        for cat in all_cats:
            c = cats.get(cat, 0)
            row_cats.append({
                "key": cat,
                "count": c,
                "pct": round(100.0 * c / reviewer_total, 1) if reviewer_total > 0 else 0.0,
            })
        reviewer_rows.append({
            "name": reviewer_name,
            "total": reviewer_total,
            "categories": row_cats,
        })

    return {
        "has_analysis": True,
        "total_comments": total,
        "classified_total": classified_total,
        "categories": categories,
        "by_reviewer": reviewer_rows,
        "classified_comments": classified,
    }


def build_report_context(
    *,
    organization: str,
    project: str,
    since_utc: str,
    until_utc: str,
    author_substrings: list[str],
    repo_rows: list[dict[str, Any]],
    reviewer_comments: list[dict[str, Any]] | None = None,
    comment_analysis: dict[str, Any] | None = None,
) -> dict[str, Any]:
    now_utc = datetime.now(UTC)
    comments = reviewer_comments or []
    analysis_summary = _build_comment_analysis_summary(comments, comment_analysis)
    return {
        "generated_at_utc": now_utc.strftime("%Y-%m-%d %H:%M:%S UTC"),
        "report_date": now_utc.strftime("%Y-%m-%d"),
        "organization": organization,
        "project": project,
        "since_utc": since_utc,
        "until_utc": until_utc,
        "author_substrings": author_substrings,
        "repos": repo_rows,
        "reviewer_comments": comments,
        "comment_analysis": analysis_summary,
    }


def with_comment_analysis(
    context: dict[str, Any],
    analysis: dict[str, Any] | None,
) -> dict[str, Any]:
    """Return a render context with comment analysis rebuilt from saved comments."""
    updated = dict(context)
    comments = list(updated.get("reviewer_comments") or [])
    updated["comment_analysis"] = _build_comment_analysis_summary(comments, analysis)
    return updated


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
