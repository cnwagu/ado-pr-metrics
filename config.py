from datetime import date

from typing import Self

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
    metrics_creator_substrings: str = Field(
        default="Shami,Micah",
        description="Comma-separated substrings matched against PR author display or unique name",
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

    @property
    def metrics_creator_substring_list(self) -> list[str]:
        return [
            s.strip()
            for s in self.metrics_creator_substrings.split(",")
            if s.strip()
        ]

    @property
    def metrics_min_time_iso(self) -> str:
        return f"{self.metrics_since.isoformat()}T00:00:00Z"

    @property
    def base_url(self) -> str:
        return f"https://dev.azure.com/{self.organization}"
