from __future__ import annotations

from urllib.parse import quote

import httpx

from config import Settings


class AdoApiError(RuntimeError):
    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


def _raise_for_ado(response: httpx.Response, context: str) -> None:
    if response.status_code == 401:
        raise AdoApiError(
            f"{context}: authentication failed (401). Check AZURE_DEVOPS_PAT.",
            401,
        )
    if response.status_code == 404:
        raise AdoApiError(
            f"{context}: not found (404). Check organization, project, and repository names.",
            404,
        )
    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as e:
        raise AdoApiError(
            f"{context}: HTTP {response.status_code} {response.reason_phrase}.",
            response.status_code,
        ) from e


def _pat_client(settings: Settings) -> httpx.Client:
    return httpx.Client(
        auth=httpx.BasicAuth("", settings.pat),
        headers={"Accept": "application/json"},
        timeout=30.0,
    )


def _project_root(settings: Settings) -> str:
    org = quote(settings.organization, safe="")
    project = quote(settings.project, safe="")
    return f"https://dev.azure.com/{org}/{project}"


def resolve_repository_id(settings: Settings, repo_name: str) -> str:
    url = f"{_project_root(settings)}/_apis/git/repositories"
    params = {"api-version": settings.api_version}
    with _pat_client(settings) as client:
        response = client.get(url, params=params)
    _raise_for_ado(response, "Listing repositories")
    data = response.json()
    for repo in data.get("value", []):
        if repo.get("name") == repo_name:
            return str(repo["id"])
    raise AdoApiError(
        f"No repository named {repo_name!r} in project {settings.project!r}.",
        None,
    )


def _pull_requests_url(settings: Settings, repository_id: str) -> str:
    return (
        f"{_project_root(settings)}/_apis/git/repositories/"
        f"{repository_id}/pullrequests"
    )


def _list_pull_requests_page(
    settings: Settings,
    repository_id: str,
    *,
    status: str,
    min_time_iso: str | None = None,
    max_time_iso: str | None = None,
    skip: int = 0,
    top: int = 100,
) -> list[dict]:
    params: dict[str, str | int] = {
        "searchCriteria.status": status,
        "api-version": settings.api_version,
        "$skip": skip,
        "$top": top,
    }
    if min_time_iso is not None:
        params["searchCriteria.minTime"] = min_time_iso
    if max_time_iso is not None:
        params["searchCriteria.maxTime"] = max_time_iso

    url = _pull_requests_url(settings, repository_id)
    with _pat_client(settings) as client:
        response = client.get(url, params=params)
    _raise_for_ado(response, "Listing pull requests")
    return list(response.json().get("value", []))


def list_pull_requests_all_pages(
    settings: Settings,
    repository_id: str,
    *,
    status: str,
    min_time_iso: str,
    max_time_iso: str | None = None,
    page_size: int = 100,
) -> list[dict]:
    results: list[dict] = []
    skip = 0
    while True:
        page = _list_pull_requests_page(
            settings,
            repository_id,
            status=status,
            min_time_iso=min_time_iso,
            max_time_iso=max_time_iso,
            skip=skip,
            top=page_size,
        )
        results.extend(page)
        if len(page) < page_size:
            break
        skip += page_size
    return results


def list_active_and_completed_pull_requests_since(
    settings: Settings,
    repository_id: str,
    *,
    min_time_iso: str,
    max_time_iso: str | None = None,
    page_size: int = 100,
) -> list[dict]:
    active = list_pull_requests_all_pages(
        settings,
        repository_id,
        status="active",
        min_time_iso=min_time_iso,
        max_time_iso=max_time_iso,
        page_size=page_size,
    )
    completed = list_pull_requests_all_pages(
        settings,
        repository_id,
        status="completed",
        min_time_iso=min_time_iso,
        max_time_iso=max_time_iso,
        page_size=page_size,
    )
    by_id: dict[int, dict] = {}
    for pr in (*active, *completed):
        pid = pr.get("pullRequestId")
        if pid is not None:
            by_id[int(pid)] = pr
    return list(by_id.values())


def list_pull_request_threads(
    settings: Settings,
    repository_id: str,
    pull_request_id: int,
) -> list[dict]:
    url = (
        f"{_project_root(settings)}/_apis/git/repositories/"
        f"{repository_id}/pullrequests/{pull_request_id}/threads"
    )
    params = {"api-version": settings.api_version}
    with _pat_client(settings) as client:
        response = client.get(url, params=params)
    _raise_for_ado(response, f"Listing threads for PR {pull_request_id}")
    return list(response.json().get("value", []))


def list_pull_request_updates(
    settings: Settings,
    repository_id: str,
    pull_request_id: int,
) -> list[dict]:
    url = (
        f"{_project_root(settings)}/_apis/git/repositories/"
        f"{repository_id}/pullrequests/{pull_request_id}/updates"
    )
    params = {"api-version": settings.api_version}
    with _pat_client(settings) as client:
        response = client.get(url, params=params)
    if response.status_code == 404:
        return []
    _raise_for_ado(response, f"Listing updates for PR {pull_request_id}")
    return list(response.json().get("value", []))


def list_pull_request_reviewers(
    settings: Settings,
    repository_id: str,
    pull_request_id: int,
) -> list[dict]:
    url = (
        f"{_project_root(settings)}/_apis/git/repositories/"
        f"{repository_id}/pullrequests/{pull_request_id}/reviewers"
    )
    params = {"api-version": settings.api_version}
    with _pat_client(settings) as client:
        response = client.get(url, params=params)
    if response.status_code == 404:
        return []
    _raise_for_ado(response, f"Listing reviewers for PR {pull_request_id}")
    data = list(response.json().get("value", []))
    return data


def list_pull_requests(
    settings: Settings,
    *,
    status: str = "all",
    top: int | None = None,
) -> list[dict]:
    names = settings.repository_names
    if not names:
        raise AdoApiError(
            "AZURE_DEVOPS_REPOSITORY must list at least one repository name.",
            None,
        )
    repository_id = resolve_repository_id(settings, names[0])
    params: dict[str, str | int] = {
        "searchCriteria.status": status,
        "api-version": settings.api_version,
    }

    if top is not None:
        params["$top"] = top
    with _pat_client(settings) as client:
        response = client.get(
            _pull_requests_url(settings, repository_id),
            params=params,
        )

    _raise_for_ado(response, "Listing pull requests")

    return list(response.json().get("value", []))
