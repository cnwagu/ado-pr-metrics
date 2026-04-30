# ado-pr-metrics

Queries Azure DevOps pull requests for configured repos, computes PR metrics, extracts reviewer comments, and can generate a self-contained HTML report.

Configuration is read from environment variables with the `AZURE_DEVOPS_` prefix or from a `.env` file in the project directory. See [`config.py`](config.py) for available settings and defaults.

## Install

```bash
pip install -e .
```

Then you can also run `ado-pr-metrics` if your environment exposes the console script from `pyproject.toml`.

## Required config

Set these in `.env` or your environment:

- `AZURE_DEVOPS_ORGANIZATION`
- `AZURE_DEVOPS_PROJECT`
- `AZURE_DEVOPS_REPOSITORY`
- `AZURE_DEVOPS_PAT`

Common metric filters:

```dotenv
AZURE_DEVOPS_METRICS_SINCE=2026-03-01
AZURE_DEVOPS_METRICS_UNTIL=2026-03-31
AZURE_DEVOPS_METRICS_CREATOR_SUBSTRINGS=Shami,Micah
```

- `AZURE_DEVOPS_METRICS_SINCE` is inclusive at UTC start-of-day.
- `AZURE_DEVOPS_METRICS_UNTIL` is inclusive at UTC end-of-day; omit it to run through the present.
- Startup fails if `AZURE_DEVOPS_METRICS_UNTIL` is earlier than `AZURE_DEVOPS_METRICS_SINCE`.

## Business-hours timing

Average timing metrics count only business minutes:

- Monday through Friday
- Between configured start/end hours
- In a configured IANA timezone

This affects:

- Average time to first reviewer comment
- Approver average initial review timing

Example:

```dotenv
AZURE_DEVOPS_METRICS_WORK_HOURS_TIMEZONE=America/Chicago
AZURE_DEVOPS_METRICS_WORKDAY_START_HOUR=8
AZURE_DEVOPS_METRICS_WORKDAY_END_HOUR=16
```

## Common workflows

All commands below assume you are in the project root.

### Fetch PR metrics only

```bash
.\.venv\Scripts\python.exe main.py
```

### Fetch PR metrics and generate HTML

```bash
.\.venv\Scripts\python.exe main.py --html report/report.html
```

### Fetch PR metrics and save report context JSON

Use `--dump-context` when you want to regenerate HTML later without calling Azure DevOps again.

```bash
.\.venv\Scripts\python.exe main.py --dump-context report/report-context.json
```

### Fetch PR metrics, save context JSON, and generate HTML

```bash
.\.venv\Scripts\python.exe main.py --dump-context report/report-context.json --html report/report.html
```

### Regenerate HTML from saved context only

Use this after `report/report-context.json` already exists.

```bash
.\.venv\Scripts\python.exe main.py --render-from-context report/report-context.json --html report/report.html
```

If you change metric logic or Python formatting, run a fresh live fetch and overwrite the JSON. Template-only changes do not require another API call.

### Fetch PR metrics and export reviewer comments

```bash
.\.venv\Scripts\python.exe main.py --dump-comments report/comments.json
```

### Categorize reviewer comments

Take `report/comments.json` and prompt the AI to classify each reviewer comment into one of:

- `nitpick_style` (displayed as Style / Standard)
- `minor_suggestion`
- `significant_issue`
- `clarification`

Save the result as `report/classified-comments.json`.

### Generate HTML with comment analysis

```bash
.\.venv\Scripts\python.exe main.py --comment-analysis report/classified-comments.json --html report/report.html
```

### Regenerate HTML from saved context with comment analysis

Use this after `report/report-context.json` and `report/classified-comments.json` already exist. This skips Azure DevOps and is useful for changing the comment analysis UI.

```bash
.\.venv\Scripts\python.exe main.py --render-from-context report/report-context.json --comment-analysis report/classified-comments.json --html report/report.html
```

### Generate HTML with comment analysis and save final context

```bash
.\.venv\Scripts\python.exe main.py --comment-analysis report/classified-comments.json --dump-context report/report-context.json --html report/report.html
```
