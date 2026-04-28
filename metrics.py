from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
import re
from typing import Any
from zoneinfo import ZoneInfo

TWENTY_MINUTES = timedelta(minutes=20)
TWO_HOURS = timedelta(hours=2)

_SYSTEM_COMMENT_PATTERNS = [
    re.compile(r"added\s+.+?\s+as a reviewer", re.IGNORECASE),
    re.compile(r"joined as a reviewer", re.IGNORECASE),
    re.compile(r"voted\s+\d+", re.IGNORECASE),
    re.compile(r"approved\s+(the\s+)?pull request", re.IGNORECASE),
    re.compile(r"completed\s+(the\s+)?pull request", re.IGNORECASE),
    re.compile(r"abandoned\s+(the\s+)?pull request", re.IGNORECASE),
    re.compile(r"reactivated\s+(the\s+)?pull request", re.IGNORECASE),
    re.compile(r"reset\s+(all\s+)?code\s+reviewer\s+approval", re.IGNORECASE),
    re.compile(r"pushed\s+\d+\s+commit", re.IGNORECASE),
    re.compile(r"updated\s+the\s+pull\s+request", re.IGNORECASE),
    re.compile(r"marked\s+the\s+pull\s+request\s+as\s+draft", re.IGNORECASE),
    re.compile(r"published\s+the\s+pull\s+request", re.IGNORECASE),
    re.compile(r"removed\s+.+?\s+as\s+a\s+reviewer", re.IGNORECASE),
]


def _is_system_comment(comment: dict[str, Any], thread: dict[str, Any]) -> bool:
    comment_type = comment.get("commentType", "")
    if comment_type == "system":
        return True

    props = thread.get("properties") or {}
    crt = props.get("CodeReviewThreadType") or {}
    if crt.get("$value") == "VoteUpdate":
        return True

    content = (comment.get("content") or "").strip()
    if not content:
        return True
    return any(pat.fullmatch(content) for pat in _SYSTEM_COMMENT_PATTERNS)


@dataclass(frozen=True)
class ReviewerComment:
    comment_id: int
    pr_id: int
    pr_title: str
    repo_name: str
    reviewer_name: str
    reviewer_id: str
    content: str
    published_date: str
    file_path: str | None
    thread_context: str


def extract_reviewer_comments(
    threads: list[dict[str, Any]],
    *,
    pr_id: int,
    pr_title: str,
    repo_name: str,
    author_id: str | None,
    reviewer_substrings: list[str] | None = None,
) -> list[ReviewerComment]:
    """Extract non-system, non-author comments left by reviewers."""
    results: list[ReviewerComment] = []
    for thread in threads:
        file_path: str | None = None
        thread_ctx = "general"
        tc = thread.get("threadContext")
        if tc and isinstance(tc, dict):
            fp = tc.get("filePath")
            if fp:
                file_path = str(fp)
                thread_ctx = str(fp)

        for comment in thread.get("comments") or []:
            if _is_system_comment(comment, thread):
                continue

            author = comment.get("author") or {}
            aid = author.get("id")
            if author_id is not None and aid == author_id:
                continue

            display_name = (
                author.get("displayName")
                or author.get("uniqueName")
                or ""
            )
            if not display_name:
                continue

            if reviewer_substrings:
                haystack = f"{display_name} {author.get('uniqueName', '')}".lower()
                if not any(sub.lower() in haystack for sub in reviewer_substrings):
                    continue

            content = (comment.get("content") or "").strip()
            if not content:
                continue

            cid = comment.get("id", 0)
            published = comment.get("publishedDate", "")

            results.append(
                ReviewerComment(
                    comment_id=int(cid),
                    pr_id=pr_id,
                    pr_title=pr_title,
                    repo_name=repo_name,
                    reviewer_name=str(display_name),
                    reviewer_id=str(aid) if aid else "",
                    content=content,
                    published_date=str(published),
                    file_path=file_path,
                    thread_context=thread_ctx,
                )
            )
    return results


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


def _reviewer_state_from_update(update: dict[str, Any]) -> dict[str, int]:
    state: dict[str, int] = {}

    def visit(value: Any) -> None:
        if isinstance(value, list):
            for item in value:
                visit(item)
            return
        if not isinstance(value, dict):
            return

        raw_id = value.get("id")
        has_reviewer_shape = any(
            k in value for k in ("vote", "isRequired", "isContainer", "uniqueName")
        )
        if raw_id is not None and has_reviewer_shape:
            rid = str(raw_id)
            vote_raw = value.get("vote", 0)
            vote = vote_raw if isinstance(vote_raw, int) else 0
            state[rid] = vote

        for key in (
            "reviewers",
            "reviewer",
            "reviewerUpdates",
            "addedReviewers",
            "changedReviewers",
            "added",
            "updated",
            "removed",
            "newValue",
            "oldValue",
            "value",
            "changeEntries",
        ):
            if key in value:
                visit(value.get(key))

    visit(update)
    return state


def reviewer_display_names_from_updates(
    updates: list[dict[str, Any]],
) -> dict[str, str]:
    names: dict[str, str] = {}

    def visit(value: Any) -> None:
        if isinstance(value, list):
            for item in value:
                visit(item)
            return
        if not isinstance(value, dict):
            return
        raw_id = value.get("id")
        display = (
            value.get("displayName")
            or value.get("uniqueName")
            or value.get("name")
            or ""
        )
        has_reviewer_shape = any(
            k in value for k in ("vote", "isRequired", "isContainer", "uniqueName")
        )
        if raw_id is not None and has_reviewer_shape and display:
            names[str(raw_id)] = str(display)
        for key in (
            "reviewers",
            "reviewer",
            "reviewerUpdates",
            "addedReviewers",
            "changedReviewers",
            "added",
            "updated",
            "removed",
            "newValue",
            "oldValue",
            "value",
            "changeEntries",
        ):
            if key in value:
                visit(value.get(key))

    for update in updates:
        visit(update)
    return names


def _update_timestamp(update: dict[str, Any]) -> datetime | None:
    for key in ("publishedDate", "timestamp", "creationDate", "createdDate", "date"):
        ts = parse_ado_datetime(update.get(key))
        if ts is not None:
            return ts
    return None


def reviewer_assignment_times(
    updates: list[dict[str, Any]],
) -> dict[str, datetime]:
    assignments: dict[str, datetime] = {}
    seen: set[str] = set()
    sorted_updates = sorted(updates, key=lambda u: _update_timestamp(u) or datetime.max)

    for update in sorted_updates:
        at = _update_timestamp(update)
        if at is None:
            continue
        reviewers = _reviewer_state_from_update(update)
        if not reviewers:
            continue
        current_ids = set(reviewers.keys())
        newly_seen = current_ids - seen
        for rid in newly_seen:
            if rid not in assignments:
                assignments[rid] = at
        seen.update(current_ids)
    return assignments


def _normalize_person_name(value: str) -> str:
    return " ".join(value.lower().split())


def reviewer_assignment_times_from_threads(
    threads: list[dict[str, Any]],
    reviewers: list[dict[str, Any]] | None,
) -> dict[str, datetime]:
    assignments: dict[str, datetime] = {}
    name_to_id: dict[str, str] = {}
    for reviewer in reviewers or []:
        rid = reviewer.get("id")
        if rid is None:
            continue
        rid_s = str(rid)
        for candidate in (
            reviewer.get("displayName"),
            reviewer.get("uniqueName"),
            reviewer.get("name"),
        ):
            if not candidate:
                continue
            name_to_id[_normalize_person_name(str(candidate))] = rid_s

    added_pattern = re.compile(r"added\s+(.+?)\s+as a reviewer", re.IGNORECASE)
    joined_pattern = re.compile(r"joined as a reviewer", re.IGNORECASE)
    for thread in threads:
        for comment in thread.get("comments") or []:
            published = parse_ado_datetime(comment.get("publishedDate"))
            if published is None:
                continue
            content = (comment.get("content") or "").strip()
            if not content:
                continue
            match = added_pattern.search(content)
            if match:
                normalized = _normalize_person_name(match.group(1))
                rid = name_to_id.get(normalized)
                if rid is not None and (
                    rid not in assignments or published < assignments[rid]
                ):
                    assignments[rid] = published
                continue
            if joined_pattern.search(content):
                aid = (comment.get("author") or {}).get("id")
                if aid is None:
                    continue
                rid = str(aid)
                if rid not in assignments or published < assignments[rid]:
                    assignments[rid] = published
    return assignments


def reviewer_first_vote_times(
    updates: list[dict[str, Any]],
) -> dict[str, datetime]:
    first_votes: dict[str, datetime] = {}
    sorted_updates = sorted(updates, key=lambda u: _update_timestamp(u) or datetime.max)
    for update in sorted_updates:
        at = _update_timestamp(update)
        if at is None:
            continue
        for rid, vote in _reviewer_state_from_update(update).items():
            if vote == 0:
                continue
            if rid not in first_votes:
                first_votes[rid] = at
    return first_votes


def reviewer_first_comment_times(
    threads: list[dict[str, Any]],
) -> dict[str, datetime]:
    first_comments: dict[str, datetime] = {}
    for thread in threads:
        for comment in thread.get("comments") or []:
            author_id = (comment.get("author") or {}).get("id")
            if author_id is None:
                continue
            published = parse_ado_datetime(comment.get("publishedDate"))
            if published is None:
                continue
            rid = str(author_id)
            current = first_comments.get(rid)
            if current is None or published < current:
                first_comments[rid] = published
    return first_comments


def reviewer_display_names_from_threads(
    threads: list[dict[str, Any]],
) -> dict[str, str]:
    names: dict[str, str] = {}
    for thread in threads:
        for comment in thread.get("comments") or []:
            author = comment.get("author") or {}
            aid = author.get("id")
            if aid is None:
                continue
            display = author.get("displayName") or author.get("uniqueName") or ""
            if display:
                names[str(aid)] = str(display)
    return names


def _working_minutes_between(
    start: datetime,
    end: datetime,
    *,
    timezone_name: str = "UTC",
    workday_start_hour: int = 8,
    workday_end_hour: int = 16,
) -> float:
    if end <= start:
        return 0.0

    tz = ZoneInfo(timezone_name)
    start_local = start.astimezone(tz)
    end_local = end.astimezone(tz)
    total = 0.0
    current_day: date = start_local.date()
    last_day: date = end_local.date()

    while current_day <= last_day:
        if current_day.weekday() < 5:
            work_start = datetime.combine(
                current_day,
                time(hour=workday_start_hour),
                tzinfo=tz,
            )
            work_end = datetime.combine(
                current_day,
                time(hour=workday_end_hour),
                tzinfo=tz,
            )
            span_start = max(start_local, work_start)
            span_end = min(end_local, work_end)
            if span_end > span_start:
                total += (span_end - span_start).total_seconds() / 60.0
        current_day += timedelta(days=1)

    return total


@dataclass(frozen=True)
class ApproverAverageRow:
    approver_id: str
    approver_label: str
    avg_minutes: float
    sample_count: int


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
    approver_initial_review_avg_rows: list[ApproverAverageRow]


def compute_metrics(
    pull_requests: list[dict[str, Any]],
    threads_by_pr_id: dict[int, list[dict[str, Any]]],
    *,
    updates_by_pr_id: dict[int, list[dict[str, Any]]] | None = None,
    reviewers_by_pr_id: dict[int, list[dict[str, Any]]] | None = None,
    abandoned_pull_requests: list[dict[str, Any]] | None = None,
    now: datetime | None = None,
    working_hours_timezone: str = "UTC",
    working_day_start_hour: int = 8,
    working_day_end_hour: int = 16,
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
    approver_minutes_sum_by_id: dict[str, float] = {}
    approver_samples_by_id: dict[str, int] = {}
    approver_label_by_id: dict[str, str] = {}
    for pr in merged:
        pr_id = pr.get("pullRequestId")
        if pr_id is None:
            continue
        threads = threads_by_pr_id.get(int(pr_id), [])
        updates = (updates_by_pr_id or {}).get(int(pr_id), [])
        reviewers = (reviewers_by_pr_id or {}).get(int(pr_id), [])

        assigned_times = reviewer_assignment_times(updates)
        if not assigned_times:
            assigned_times = reviewer_assignment_times_from_threads(threads, reviewers)
        if assigned_times:
            first_votes = reviewer_first_vote_times(updates)
            first_comments = reviewer_first_comment_times(threads)
            update_names = reviewer_display_names_from_updates(updates)
            thread_names = reviewer_display_names_from_threads(threads)
            for reviewer_id, assigned_at in assigned_times.items():
                first_vote = first_votes.get(reviewer_id)
                first_comment = first_comments.get(reviewer_id)
                action_times = [t for t in (first_vote, first_comment) if t is not None]
                if not action_times:
                    continue
                first_action = min(action_times)
                if first_action < assigned_at:
                    continue
                minutes = _working_minutes_between(
                    assigned_at,
                    first_action,
                    timezone_name=working_hours_timezone,
                    workday_start_hour=working_day_start_hour,
                    workday_end_hour=working_day_end_hour,
                )
                approver_minutes_sum_by_id[reviewer_id] = (
                    approver_minutes_sum_by_id.get(reviewer_id, 0.0) + minutes
                )
                approver_samples_by_id[reviewer_id] = (
                    approver_samples_by_id.get(reviewer_id, 0) + 1
                )
                label = (
                    update_names.get(reviewer_id)
                    or thread_names.get(reviewer_id)
                    or reviewer_id
                )
                approver_label_by_id.setdefault(reviewer_id, label)

        created_by = (pr.get("createdBy") or {}).get("id")
        created = parse_ado_datetime(pr.get("creationDate"))
        if created is None:
            continue
        first_outside = first_non_author_comment_time(threads, created_by)
        if first_outside is None:
            continue
        sum_initial_review_minutes += _working_minutes_between(
            created,
            first_outside,
            timezone_name=working_hours_timezone,
            workday_start_hour=working_day_start_hour,
            workday_end_hour=working_day_end_hour,
        )
        initial_review_samples += 1

    avg_initial: float | None
    if initial_review_samples == 0:
        avg_initial = None
    else:
        avg_initial = sum_initial_review_minutes / initial_review_samples

    approver_rows: list[ApproverAverageRow] = []
    for approver_id, total_minutes in approver_minutes_sum_by_id.items():
        sample_count = approver_samples_by_id.get(approver_id, 0)
        if sample_count <= 0:
            continue
        approver_rows.append(
            ApproverAverageRow(
                approver_id=approver_id,
                approver_label=approver_label_by_id.get(approver_id, approver_id),
                avg_minutes=total_minutes / sample_count,
                sample_count=sample_count,
            )
        )
    approver_rows.sort(key=lambda row: row.avg_minutes, reverse=True)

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
        approver_initial_review_avg_rows=approver_rows,
    )
