from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

TWENTY_MINUTES = timedelta(minutes=20)
TWO_HOURS = timedelta(hours=2)


def parse_ado_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    s = value
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt


def pr_matches_creator_substrings(pr: dict[str, Any], substrings: list[str]) -> bool:
    if not substrings:
        return False
    created = pr.get("createdBy") or {}
    display = (created.get("displayName") or "").lower()
    unique = (created.get("uniqueName") or "").lower()
    haystack = f"{display} {unique}"
    return any(sub.lower() in haystack for sub in substrings)


def first_non_author_comment_time(
    threads: list[dict[str, Any]],
    author_id: str | None,
) -> datetime | None:
    earliest: datetime | None = None
    for thread in threads:
        for comment in thread.get("comments") or []:
            aid = (comment.get("author") or {}).get("id")
            if author_id is not None and aid == author_id:
                continue
            published = parse_ado_datetime(comment.get("publishedDate"))
            if published is None:
                continue
            if earliest is None or published < earliest:
                earliest = published
    return earliest


def reviewer_thread_count(threads: list[dict[str, Any]], author_id: str | None) -> int:
    """Threads that include at least one non-author comment with a parseable published time."""
    n = 0
    for thread in threads:
        for comment in thread.get("comments") or []:
            aid = (comment.get("author") or {}).get("id")
            if author_id is not None and aid == author_id:
                continue
            if parse_ado_datetime(comment.get("publishedDate")) is None:
                continue
            n += 1
            break
    return n


@dataclass(frozen=True)
class MetricsResult:
    total_prs: int
    completed_prs: int
    completed_within_2h: int
    completed_within_2h_pct: float | None
    initial_review_eligible: int
    initial_review_within_20m: int
    initial_review_within_20m_pct: float | None
    active_still_inside_20m_window: int
    initial_review_incl_abandoned_eligible: int
    initial_review_incl_abandoned_within_20m: int
    initial_review_incl_abandoned_pct: float | None
    avg_initial_review_minutes: float | None
    avg_initial_review_sample_count: int
    avg_review_rounds: float | None
    review_rounds_pr_count: int


def compute_metrics(
    pull_requests: list[dict[str, Any]],
    threads_by_pr_id: dict[int, list[dict[str, Any]]],
    *,
    abandoned_pull_requests: list[dict[str, Any]] | None = None,
    now: datetime | None = None,
) -> MetricsResult:
    now_utc = now or datetime.now(UTC)
    if now_utc.tzinfo is None:
        now_utc = now_utc.replace(tzinfo=UTC)

    total = len(pull_requests)
    completed = [pr for pr in pull_requests if pr.get("status") == "completed"]
    completed_count = len(completed)

    within_2h = 0
    for pr in completed:
        created = parse_ado_datetime(pr.get("creationDate"))
        closed = parse_ado_datetime(pr.get("closedDate"))
        if created is None or closed is None:
            continue
        if closed - created <= TWO_HOURS:
            within_2h += 1

    pct_2h: float | None
    if completed_count == 0:
        pct_2h = None
    else:
        pct_2h = 100.0 * within_2h / completed_count

    eligible_20m = 0
    met_20m = 0
    active_inside_20m = 0

    for pr in pull_requests:
        pr_id = pr.get("pullRequestId")
        if pr_id is None:
            continue
        threads = threads_by_pr_id.get(int(pr_id), [])
        created_by = (pr.get("createdBy") or {}).get("id")
        created = parse_ado_datetime(pr.get("creationDate"))
        if created is None:
            continue

        first_outside = first_non_author_comment_time(threads, created_by)
        status = pr.get("status")

        if status == "completed":
            eligible_20m += 1
            if first_outside is not None and first_outside - created <= TWENTY_MINUTES:
                met_20m += 1
            continue

        if status == "active":
            if first_outside is not None:
                eligible_20m += 1
                if first_outside - created <= TWENTY_MINUTES:
                    met_20m += 1
            elif now_utc - created > TWENTY_MINUTES:
                eligible_20m += 1
            else:
                active_inside_20m += 1

    pct_20m: float | None
    if eligible_20m == 0:
        pct_20m = None
    else:
        pct_20m = 100.0 * met_20m / eligible_20m

    abandoned_eligible = 0
    abandoned_met = 0
    if abandoned_pull_requests:
        for pr in abandoned_pull_requests:
            pr_id = pr.get("pullRequestId")
            if pr_id is None:
                continue
            threads = threads_by_pr_id.get(int(pr_id), [])
            created_by = (pr.get("createdBy") or {}).get("id")
            created = parse_ado_datetime(pr.get("creationDate"))
            if created is None:
                continue
            first_outside = first_non_author_comment_time(threads, created_by)
            if first_outside is None:
                continue
            abandoned_eligible += 1
            if first_outside - created <= TWENTY_MINUTES:
                abandoned_met += 1

    eligible_incl_abandoned = eligible_20m + abandoned_eligible
    met_incl_abandoned = met_20m + abandoned_met
    pct_incl_abandoned: float | None
    if eligible_incl_abandoned == 0:
        pct_incl_abandoned = None
    else:
        pct_incl_abandoned = 100.0 * met_incl_abandoned / eligible_incl_abandoned

    merged: list[dict[str, Any]] = [
        *pull_requests,
        *(abandoned_pull_requests or []),
    ]
    sum_initial_review_minutes = 0.0
    initial_review_samples = 0
    sum_review_rounds = 0
    review_rounds_pr_count = 0
    for pr in merged:
        pr_id = pr.get("pullRequestId")
        if pr_id is None:
            continue
        threads = threads_by_pr_id.get(int(pr_id), [])
        created_by = (pr.get("createdBy") or {}).get("id")
        created = parse_ado_datetime(pr.get("creationDate"))
        review_rounds_pr_count += 1
        sum_review_rounds += reviewer_thread_count(threads, created_by)
        if created is None:
            continue
        first_outside = first_non_author_comment_time(threads, created_by)
        if first_outside is None:
            continue
        delta = first_outside - created
        sum_initial_review_minutes += delta.total_seconds() / 60.0
        initial_review_samples += 1

    avg_initial: float | None
    if initial_review_samples == 0:
        avg_initial = None
    else:
        avg_initial = sum_initial_review_minutes / initial_review_samples

    avg_rounds: float | None
    if review_rounds_pr_count == 0:
        avg_rounds = None
    else:
        avg_rounds = sum_review_rounds / review_rounds_pr_count

    return MetricsResult(
        total_prs=total,
        completed_prs=completed_count,
        completed_within_2h=within_2h,
        completed_within_2h_pct=pct_2h,
        initial_review_eligible=eligible_20m,
        initial_review_within_20m=met_20m,
        initial_review_within_20m_pct=pct_20m,
        active_still_inside_20m_window=active_inside_20m,
        initial_review_incl_abandoned_eligible=eligible_incl_abandoned,
        initial_review_incl_abandoned_within_20m=met_incl_abandoned,
        initial_review_incl_abandoned_pct=pct_incl_abandoned,
        avg_initial_review_minutes=avg_initial,
        avg_initial_review_sample_count=initial_review_samples,
        avg_review_rounds=avg_rounds,
        review_rounds_pr_count=review_rounds_pr_count,
    )
