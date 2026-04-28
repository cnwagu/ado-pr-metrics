import argparse
import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from ado_client import (
    AdoApiError,
    list_active_and_completed_pull_requests_since,
    list_pull_request_reviewers,
    list_pull_request_threads,
    list_pull_request_updates,
    list_pull_requests_all_pages,
    resolve_repository_id,
)
from config import Settings
from datetime import UTC, datetime

from dataclasses import asdict
from metrics import (
    MetricsResult,
    ReviewerComment,
    compute_metrics,
    extract_reviewer_comments,
    parse_ado_datetime,
    pr_matches_creator_substrings,
)
from report import (
    aggregate_metrics_to_report_repo,
    build_report_context,
    metrics_result_to_report_repo,
    pull_request_row_for_report,
    render_report_html,
    with_comment_analysis,
)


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


def _print_repo_metrics(
    repo_name: str,
    m: MetricsResult,
    abandoned_count: int,
) -> None:
    print()
    print(f"Repository: {repo_name}")
    print(f"  Total PRs: {m.total_prs}")
    print(f"  Completed PRs: {m.completed_prs}")
    print(f"  Abandoned PRs: {abandoned_count}")
    print(
        f"  Initial review within 20 min: {_fmt_pct(m.initial_review_within_20m_pct)} "
        f"({m.initial_review_within_20m} / {m.initial_review_eligible} eligible)"
    )
    print(
        f"  Initial review within 20 min (incl. abandoned w/ review): "
        f"{_fmt_pct(m.initial_review_incl_abandoned_pct)} "
        f"({m.initial_review_incl_abandoned_within_20m} / "
        f"{m.initial_review_incl_abandoned_eligible} eligible; "
        f"abandoned with no reviewer comment excluded)"
    )
    print(
        f"  Completed within 2 hours: {_fmt_pct(m.completed_within_2h_pct)} "
        f"({m.completed_within_2h} / {m.completed_prs} completed)"
    )
    print(
        f"  Active PRs still inside 20 min window (excluded from initial-review %): "
        f"{m.active_still_inside_20m_window}"
    )
    print(
        f"  Avg time to first reviewer comment (active+completed+abandoned): "
        f"{_fmt_avg_minutes(m.avg_initial_review_minutes)} "
        f"({m.avg_initial_review_sample_count} PRs with >=1 reviewer comment)"
    )


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Azure DevOps pull request metrics (AI challenge, author filter).",
    )
    parser.add_argument(
        "--html",
        metavar="PATH",
        help="Write a self-contained HTML report to PATH after a successful run.",
    )
    parser.add_argument(
        "--dump-context",
        metavar="PATH",
        help=(
            "After a successful live run, write the Jinja render context to PATH as JSON "
            "(for offline HTML regeneration)."
        ),
    )
    parser.add_argument(
        "--render-from-context",
        metavar="PATH",
        help=(
            "Load render context from PATH (JSON) and write HTML via --html; skips Azure DevOps."
        ),
    )
    parser.add_argument(
        "--dump-comments",
        metavar="PATH",
        help="Write extracted reviewer comments to PATH as JSON for agent classification.",
    )
    parser.add_argument(
        "--comment-analysis",
        metavar="PATH",
        help=(
            "Load classified comment analysis from PATH (JSON) and merge into the report context."
        ),
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()

    if args.render_from_context:
        if not args.html and not args.dump_context:
            print(
                "error: --html or --dump-context is required when using --render-from-context",
                flush=True,
            )
            raise SystemExit(2)
        ctx_path = Path(args.render_from_context)
        if not ctx_path.is_file():
            print(f"Context file not found: {ctx_path.resolve()}", flush=True)
            raise SystemExit(1)
        context: dict[str, Any] = json.loads(ctx_path.read_text(encoding="utf-8"))
        if args.comment_analysis:
            ca_path = Path(args.comment_analysis)
            if not ca_path.is_file():
                print(f"Comment analysis file not found: {ca_path.resolve()}", flush=True)
                raise SystemExit(1)
            comment_analysis = json.loads(ca_path.read_text(encoding="utf-8"))
            context = with_comment_analysis(context, comment_analysis)
            print(f"Loaded comment analysis from: {ca_path.resolve()}", flush=True)
        if args.dump_context:
            dump = Path(args.dump_context)
            dump.parent.mkdir(parents=True, exist_ok=True)
            dump.write_text(json.dumps(context, indent=2), encoding="utf-8")
            print(f"Wrote report context from context: {dump.resolve()}", flush=True)
        if args.html:
            out = Path(args.html)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(render_report_html(context), encoding="utf-8")
            print(f"Wrote HTML report from context: {out.resolve()}", flush=True)
        return

    try:
        settings = Settings()
    except ValidationError as e:
        print("Invalid configuration (set env vars or use a .env file):")
        print(e)
        raise SystemExit(1) from e

    substrings = settings.metrics_creator_substring_list
    min_time = settings.metrics_min_time_iso
    max_time = settings.metrics_max_time_iso
    since_display = settings.metrics_since.isoformat()
    until_display = settings.metrics_until.isoformat() if settings.metrics_until else "present"
    reviewer_substrings = settings.metrics_reviewer_substring_list or None
    all_comments: list[ReviewerComment] = []
    repo_rows: list[dict[str, Any]] = []
    overall_total_prs = 0
    overall_completed_prs = 0
    overall_abandoned_count = 0
    overall_active_still_inside_20m_window = 0
    overall_initial_review_within_20m = 0
    overall_initial_review_eligible = 0
    overall_initial_review_incl_abandoned_within_20m = 0
    overall_initial_review_incl_abandoned_eligible = 0
    overall_completed_within_2h = 0
    overall_initial_review_minutes_sum = 0.0
    overall_initial_review_sample_count = 0
    overall_approver_minutes_sum_by_id: dict[str, float] = {}
    overall_approver_samples_by_id: dict[str, int] = {}
    overall_approver_label_by_id: dict[str, str] = {}

    try:
        print("AI challenge PR metrics (active + completed, author filter applied)")
        print(f"  Organization: {settings.organization}")
        print(f"  Project: {settings.project}")
        print(f"  Since (UTC): {since_display}")
        print(f"  Until (UTC): {until_display}")
        print(f"  Author substrings: {substrings!r}")
        print(
            "  Work-hours window for average timing: "
            f"Mon-Fri {settings.metrics_workday_start_hour:02d}:00-"
            f"{settings.metrics_workday_end_hour:02d}:00 "
            f"({settings.metrics_work_hours_timezone})"
        )

        for repo_name in settings.repository_names:
            repository_id = resolve_repository_id(settings, repo_name)
            raw_prs = list_active_and_completed_pull_requests_since(
                settings,
                repository_id,
                min_time_iso=min_time,
                max_time_iso=max_time,
            )
            raw_abandoned = list_pull_requests_all_pages(
                settings,
                repository_id,
                status="abandoned",
                min_time_iso=min_time,
                max_time_iso=max_time,
            )
            abandoned_prs = [
                pr
                for pr in raw_abandoned
                if pr.get("status") == "abandoned"
                and pr_matches_creator_substrings(pr, substrings)
            ]
            abandoned_count = len(abandoned_prs)
            prs = [
                pr
                for pr in raw_prs
                if pr.get("status") in ("active", "completed")
                and pr_matches_creator_substrings(pr, substrings)
            ]

            threads_by_pr_id: dict[int, list] = {}
            updates_by_pr_id: dict[int, list] = {}
            reviewers_by_pr_id: dict[int, list] = {}
            for pr in prs:
                pr_id = pr.get("pullRequestId")
                if pr_id is None:
                    continue
                threads_by_pr_id[int(pr_id)] = list_pull_request_threads(
                    settings,
                    repository_id,
                    int(pr_id),
                )
                updates_by_pr_id[int(pr_id)] = list_pull_request_updates(
                    settings,
                    repository_id,
                    int(pr_id),
                )
                reviewers_by_pr_id[int(pr_id)] = list_pull_request_reviewers(
                    settings,
                    repository_id,
                    int(pr_id),
                )
            for pr in abandoned_prs:
                pr_id = pr.get("pullRequestId")
                if pr_id is None:
                    continue
                threads_by_pr_id[int(pr_id)] = list_pull_request_threads(
                    settings,
                    repository_id,
                    int(pr_id),
                )
                updates_by_pr_id[int(pr_id)] = list_pull_request_updates(
                    settings,
                    repository_id,
                    int(pr_id),
                )
                reviewers_by_pr_id[int(pr_id)] = list_pull_request_reviewers(
                    settings,
                    repository_id,
                    int(pr_id),
                )

            m = compute_metrics(
                prs,
                threads_by_pr_id,
                updates_by_pr_id=updates_by_pr_id,
                reviewers_by_pr_id=reviewers_by_pr_id,
                abandoned_pull_requests=abandoned_prs,
                working_hours_timezone=settings.metrics_work_hours_timezone,
                working_day_start_hour=settings.metrics_workday_start_hour,
                working_day_end_hour=settings.metrics_workday_end_hour,
            )
            _print_repo_metrics(repo_name, m, abandoned_count)

            for pr in [*prs, *abandoned_prs]:
                pr_id = pr.get("pullRequestId")
                if pr_id is None:
                    continue
                threads = threads_by_pr_id.get(int(pr_id), [])
                author_id = (pr.get("createdBy") or {}).get("id")
                pr_title = (pr.get("title") or "").strip() or "(no title)"
                all_comments.extend(
                    extract_reviewer_comments(
                        threads,
                        pr_id=int(pr_id),
                        pr_title=pr_title,
                        repo_name=repo_name,
                        author_id=author_id,
                        reviewer_substrings=reviewer_substrings,
                    )
                )

            def _pr_sort_ts(p: dict[str, Any]) -> datetime:
                dt = parse_ado_datetime(p.get("creationDate"))
                if dt is None:
                    return datetime.min.replace(tzinfo=UTC)
                return dt

            combined_prs = [p for p in (*prs, *abandoned_prs) if p.get("pullRequestId") is not None]
            combined_prs.sort(key=_pr_sort_ts, reverse=True)
            pr_summaries = [
                pull_request_row_for_report(
                    p,
                    organization=settings.organization,
                    project=settings.project,
                    repository_name=repo_name,
                )
                for p in combined_prs
            ]
            repo_rows.append(
                metrics_result_to_report_repo(
                    repo_name,
                    m,
                    abandoned_count,
                    pull_requests=pr_summaries,
                )
            )

            overall_total_prs += m.total_prs
            overall_completed_prs += m.completed_prs
            overall_abandoned_count += abandoned_count
            overall_active_still_inside_20m_window += m.active_still_inside_20m_window
            overall_initial_review_within_20m += m.initial_review_within_20m
            overall_initial_review_eligible += m.initial_review_eligible
            overall_initial_review_incl_abandoned_within_20m += (
                m.initial_review_incl_abandoned_within_20m
            )
            overall_initial_review_incl_abandoned_eligible += (
                m.initial_review_incl_abandoned_eligible
            )
            overall_completed_within_2h += m.completed_within_2h
            if m.avg_initial_review_minutes is not None and m.avg_initial_review_sample_count > 0:
                overall_initial_review_minutes_sum += (
                    m.avg_initial_review_minutes * m.avg_initial_review_sample_count
                )
            overall_initial_review_sample_count += m.avg_initial_review_sample_count
            for row in m.approver_initial_review_avg_rows:
                overall_approver_minutes_sum_by_id[row.approver_id] = (
                    overall_approver_minutes_sum_by_id.get(row.approver_id, 0.0)
                    + (row.avg_minutes * row.sample_count)
                )
                overall_approver_samples_by_id[row.approver_id] = (
                    overall_approver_samples_by_id.get(row.approver_id, 0)
                    + row.sample_count
                )
                overall_approver_label_by_id.setdefault(
                    row.approver_id,
                    row.approver_label,
                )

        if repo_rows:
            overall_avg_initial_review_minutes: float | None = None
            if overall_initial_review_sample_count > 0:
                overall_avg_initial_review_minutes = (
                    overall_initial_review_minutes_sum / overall_initial_review_sample_count
                )
            overall_approver_initial_review_avg_rows: list[dict[str, Any]] = []
            for approver_id, total_minutes in overall_approver_minutes_sum_by_id.items():
                sample_count = overall_approver_samples_by_id.get(approver_id, 0)
                if sample_count <= 0:
                    continue
                overall_approver_initial_review_avg_rows.append(
                    {
                        "approver_id": approver_id,
                        "approver_label": overall_approver_label_by_id.get(
                            approver_id,
                            approver_id,
                        ),
                        "avg_minutes": total_minutes / sample_count,
                        "sample_count": sample_count,
                    }
                )
            overall_approver_initial_review_avg_rows.sort(
                key=lambda row: row["avg_minutes"],
                reverse=True,
            )
            repo_rows.insert(
                0,
                aggregate_metrics_to_report_repo(
                    repo_name="Overall",
                    total_prs=overall_total_prs,
                    completed_prs=overall_completed_prs,
                    abandoned_count=overall_abandoned_count,
                    active_still_inside_20m_window=overall_active_still_inside_20m_window,
                    initial_review_within_20m=overall_initial_review_within_20m,
                    initial_review_eligible=overall_initial_review_eligible,
                    initial_review_incl_abandoned_within_20m=(
                        overall_initial_review_incl_abandoned_within_20m
                    ),
                    initial_review_incl_abandoned_eligible=(
                        overall_initial_review_incl_abandoned_eligible
                    ),
                    completed_within_2h=overall_completed_within_2h,
                    avg_initial_review_minutes=overall_avg_initial_review_minutes,
                    avg_initial_review_sample_count=overall_initial_review_sample_count,
                    approver_initial_review_avg_rows=(
                        overall_approver_initial_review_avg_rows
                    ),
                ),
            )

        print(f"\n  Extracted {len(all_comments)} reviewer comment(s) for analysis.")

        if args.dump_comments:
            dump_c = Path(args.dump_comments)
            dump_c.parent.mkdir(parents=True, exist_ok=True)
            dump_c.write_text(
                json.dumps([asdict(c) for c in all_comments], indent=2),
                encoding="utf-8",
            )
            print(f"Wrote reviewer comments: {dump_c.resolve()}")

        comment_analysis: dict[str, Any] | None = None
        if args.comment_analysis:
            ca_path = Path(args.comment_analysis)
            if not ca_path.is_file():
                print(f"Comment analysis file not found: {ca_path.resolve()}", flush=True)
                raise SystemExit(1)
            comment_analysis = json.loads(ca_path.read_text(encoding="utf-8"))
            print(f"Loaded comment analysis from: {ca_path.resolve()}")

        comments_for_context = [asdict(c) for c in all_comments]

        if args.dump_context or args.html:
            context = build_report_context(
                organization=settings.organization,
                project=settings.project,
                since_utc=since_display,
                until_utc=until_display,
                author_substrings=substrings,
                repo_rows=repo_rows,
                reviewer_comments=comments_for_context,
                comment_analysis=comment_analysis,
            )
            if args.dump_context:
                dump = Path(args.dump_context)
                dump.parent.mkdir(parents=True, exist_ok=True)
                dump.write_text(json.dumps(context, indent=2), encoding="utf-8")
                print()
                print(f"Wrote report context: {dump.resolve()}")
            if args.html:
                out = Path(args.html)
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(render_report_html(context), encoding="utf-8")
                print()
                print(f"Wrote HTML report: {out.resolve()}")
    except AdoApiError as e:
        print(e)
        raise SystemExit(1) from e


if __name__ == "__main__":
    main()
