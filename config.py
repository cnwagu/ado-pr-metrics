from datetime import date

from typing import Self
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AZURE_DEVOPS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    organization: str = Field(..., description="Azure DevOps organization name (URL segment)")
    project: str = Field(..., description="Project name")
    repository: str = Field(
        ...,
        min_length=1,
        description=(
            "Git repository name(s): one name, or comma-separated names in the same project "
            "(each gets its own metrics section)"
        ),
    )
    pat: str = Field(..., description="Personal access token")
    api_version: str = Field(default="7.1", description="Azure DevOps REST API version")

    metrics_since: date = Field(
        default=date(2026, 3, 1),
        description="Only PRs created on or after this date (UTC start of day) for metrics",
    )
    metrics_until: date | None = Field(
        default=None,
        description=(
            "Only PRs created on or before this date (UTC end of day) for metrics; "
            "if omitted, range ends at present"
        ),
    )
    metrics_creator_substrings: str = Field(
        default="Shami,Micah",
        description="Comma-separated substrings matched against PR author display or unique name",
    )
    metrics_reviewer_substrings: str = Field(
        default="",
        description=(
            "Comma-separated substrings matched against reviewer display or unique name "
            "for comment analysis; empty means all reviewers"
        ),
    )
    metrics_work_hours_timezone: str = Field(
        default="UTC",
        description=(
            "IANA timezone used to evaluate business-hour timing "
            "(e.g. America/Chicago)"
        ),
    )
    metrics_workday_start_hour: int = Field(
        default=8,
        ge=0,
        le=23,
        description="Business day start hour (inclusive, 24-hour clock)",
    )
    metrics_workday_end_hour: int = Field(
        default=16,
        ge=1,
        le=24,
        description="Business day end hour (exclusive, 24-hour clock)",
    )

    @property
    def repository_names(self) -> list[str]:
        return [s.strip() for s in self.repository.split(",") if s.strip()]

    @model_validator(mode="after")
    def _repository_names_non_empty(self) -> Self:
        if not self.repository_names:
            raise ValueError(
                "repository must contain at least one non-empty name "
                "(comma-separated list allowed)"
            )
        return self

    @model_validator(mode="after")
    def _metrics_date_range_valid(self) -> Self:
        if self.metrics_until is not None and self.metrics_until < self.metrics_since:
            raise ValueError("metrics_until must be on or after metrics_since")
        return self

    @model_validator(mode="after")
    def _workday_hours_valid(self) -> Self:
        if self.metrics_workday_end_hour <= self.metrics_workday_start_hour:
            raise ValueError(
                "metrics_workday_end_hour must be greater than metrics_workday_start_hour"
            )
        return self

    @model_validator(mode="after")
    def _work_hours_timezone_valid(self) -> Self:
        try:
            ZoneInfo(self.metrics_work_hours_timezone)
        except ZoneInfoNotFoundError as exc:
            raise ValueError(
                "metrics_work_hours_timezone must be a valid IANA timezone "
                "(e.g. America/Chicago)"
            ) from exc
        return self

    @property
    def metrics_creator_substring_list(self) -> list[str]:
        return [
            s.strip()
            for s in self.metrics_creator_substrings.split(",")
            if s.strip()
        ]

    @property
    def metrics_reviewer_substring_list(self) -> list[str]:
        return [
            s.strip()
            for s in self.metrics_reviewer_substrings.split(",")
            if s.strip()
        ]

    @property
    def metrics_min_time_iso(self) -> str:
        return f"{self.metrics_since.isoformat()}T00:00:00Z"

    @property
    def metrics_max_time_iso(self) -> str | None:
        if self.metrics_until is None:
            return None
        return f"{self.metrics_until.isoformat()}T23:59:59Z"

    @property
    def base_url(self) -> str:
        return f"https://dev.azure.com/{self.organization}"
