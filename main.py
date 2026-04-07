import argparse
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from ado_client import (
    AdoApiError,
    list_active_and_completed_pull_requests_since,
    list_pull_request_threads,
    list_pull_requests_all_pages,
    resolve_repository_id,
)
from config import Settings
from datetime import UTC, datetime

from metrics import (
    MetricsResult,
    compute_metrics,
    parse_ado_datetime,
    pr_matches_creator_substrings,
)
from report import (
    build_report_context,
    metrics_result_to_report_repo,
    pull_request_row_for_report,
    render_report_html,
)


def _fmt_pct(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value:.1f}%"


def _fmt_avg_minutes(value: float | None) -> str:
    if value is None:
        return "n/a"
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
        f"({m.avg_initial_review_sample_count} PRs with ≥1 reviewer comment)"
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
    return parser.parse_args()


def main() -> None:
    args = _parse_args()

    try:
        settings = Settings()
    except ValidationError as e:
        print("Invalid configuration (set env vars or use a .env file):")
        print(e)
        raise SystemExit(1) from e

    substrings = settings.metrics_creator_substring_list
    min_time = settings.metrics_min_time_iso
    since_display = settings.metrics_since.isoformat()
    repo_rows: list[dict[str, Any]] = []

    try:
        print("AI challenge PR metrics (active + completed, author filter applied)")
        print(f"  Organization: {settings.organization}")
        print(f"  Project: {settings.project}")
        print(f"  Since (UTC): {since_display}")
        print(f"  Author substrings: {substrings!r}")

        for repo_name in settings.repository_names:
            repository_id = resolve_repository_id(settings, repo_name)
            raw_prs = list_active_and_completed_pull_requests_since(
                settings,
                repository_id,
                min_time_iso=min_time,
            )
            raw_abandoned = list_pull_requests_all_pages(
                settings,
                repository_id,
                status="abandoned",
                min_time_iso=min_time,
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
            for pr in prs:
                pr_id = pr.get("pullRequestId")
                if pr_id is None:
                    continue
                threads_by_pr_id[int(pr_id)] = list_pull_request_threads(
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

            m = compute_metrics(
                prs,
                threads_by_pr_id,
                abandoned_pull_requests=abandoned_prs,
            )
            _print_repo_metrics(repo_name, m, abandoned_count)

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

        if args.html:
            context = build_report_context(
                organization=settings.organization,
                project=settings.project,
                since_utc=since_display,
                author_substrings=substrings,
                repo_rows=repo_rows,
            )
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
