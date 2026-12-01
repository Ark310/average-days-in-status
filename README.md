# Average Days in Status

Two small tools for measuring how long tickets sit in one workflow status (here, post-release testing): a T-SQL query that pulls the enter/exit status changes straight from the ticket database, and a Playwright GUI that batch-saves ticket print pages (with their full history) as PDFs.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![T-SQL](https://img.shields.io/badge/SQL-T--SQL-CC2927?logo=microsoftsqlserver&logoColor=white)
![Playwright](https://img.shields.io/badge/Playwright-Chromium-2EAD33?logo=playwright&logoColor=white)
![Tkinter](https://img.shields.io/badge/GUI-Tkinter-3776AB)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Built with Claude Code](https://img.shields.io/badge/Built%20with-Claude%20Code-D97757?logo=anthropic&logoColor=white)

<!-- showcase:banner:start -->
> 🧭 Part of **Abdul Raqeeb Khatri's portfolio**: [📂 Hub](https://github.com/Ark310/portfolio) · [🌐 Site](https://portfolio.khatris.ca) · [💼 Experience](https://github.com/Ark310/experience)
<!-- showcase:banner:end -->

## Overview

The team needed to know how long tickets spent in the post-release testing status on average. The support portal (a classic bug-tracker on SQL Server) records every status change as a history post, but has no report for time in a status.

- **The SQL** finds, per ticket, the history post where the status changed *to* the target status and the one where it changed *from* it, with dates and comments. The difference gives days in status, ready to average in Excel.
- **The PDF downloader** takes a list of ticket IDs and saves each ticket's print view, which includes the full history, as a PDF for review outside the portal.

<!-- showcase:why-impact:start -->
## 💡 Why I Built It

The team needed to know how long tickets sat in post-release testing, but the portal had no time-in-status report.

## 📈 Impact

- Pulls enter and exit dates straight from the ticket history, ready to average in Excel.
- Batch-saves ticket print views with full history as PDFs for offline review.
- Reused the login flow from the watchlist project instead of rewriting it.

`SQL + PDF tool`
<!-- showcase:why-impact:end -->

## Features

**`sql/ticket_status_duration_query.sql`**
- Two `LEFT JOIN`s on the history table (`bug_posts`) for the entry and exit transitions of one status.
- Comment text is cast to `NVARCHAR(MAX)` so it can be aggregated. Internal and admin organizations are excluded.
- One row per ticket, newest first.

**`python/ticket_pdf_downloader.py`**
- **Batch input**: comma-separated 5-digit ticket IDs, validated before the run.
- **Visible browser, real PDFs**: Chromium stays visible, and pages are saved with the DevTools `Page.printToPDF` call (A4, backgrounds on), which normal `page.pdf()` only allows in headless mode.
- **Readiness checks**: optional selectors for "logged in" and "ticket page loaded", plus an extra render wait.
- **Responsive GUI**: the batch runs on a worker thread. The progress log is shown live and also written to `run_log_<timestamp>.txt` beside the PDFs.
- **Fresh context per run**, so no stale session leaks between batches.

## Tech Stack

T-SQL (SQL Server) · Python 3.10+ · [Playwright](https://playwright.dev/python/) · Tkinter

## Architecture

```mermaid
flowchart LR
    DB[("Ticket DB<br/>bugs, bug_posts")] -->|status_duration_query.sql| X["Excel: days in status,<br/>averages"]
    X -->|selected ticket IDs| G["ticket_pdf_downloader.py<br/>Tkinter + Playwright"]
    G -->|login, open print view,<br/>printToPDF| P["Support portal"]
    G --> O[("output folder<br/>&lt;id&gt;.pdf + run log")]
```

## Getting Started

```bash
git clone https://github.com/Ark310/average-days-in-status.git
cd average-days-in-status
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
python python/ticket_pdf_downloader.py
```

Run the SQL in SSMS, Azure Data Studio or DBeaver against the ticket database (read-only access is enough).

## Configuration

- **SQL**: change the status text in both `LIKE` patterns (`"18 - SQA Post Release Testing"`) and the organization IDs in `bg_org NOT IN (...)`.
- **Downloader**: at the top of `ticket_pdf_downloader.py`:

```python
LOGIN_URL       = "YOUR_TICKET_SYSTEM_URL"
BASE_REPORT_URL = "YOUR_TICKET_SYSTEM_URL/print_bug.aspx?id="
USERNAME        = "YOUR_USERNAME_HERE"
PASSWORD        = "samplepassword"
TARGET_PAGE_READY_SELECTOR = ""   # optional
PDF_FORMAT = "A4"
```

## Project Journey

| Date | Step |
|---|---|
| 2026-03-11 | PDF downloader written by adapting the login flow of the earlier [ticket-watchlist-updater](https://github.com/Ark310/ticket-watchlist-updater) script. Three test runs that day finished without errors. |
| 2026-03-12 | Status-duration SQL finalized. Its output went into an analysis workbook dated 2026-03-23. |
| 2026-05-26 | Portfolio pass: placeholders for URL and credentials, SQL header comments, `requirements.txt`. |
| 2026-09 | v3 rebuild: dated history and this README. |

**Approach:** the numbers come from the database history, and the browser tool only exports tickets for reading. The login code was reused from the watchlist project rather than written again.

History note: never under git. Commits were rebuilt from file modification times. The portal host and service account were replaced with placeholders. The ticket PDFs, run logs and the analysis workbook contain real data and are not included.

## 🤖 Built with AI

- **Original tools (March 2026):** written with ChatGPT (comments such as "SELECTORS FROM YOUR NEW SCRIPT" and "IMPORTANT PLACEHOLDERS TO CONFIRM"). ChatGPT conversation logs were not kept, so there are no session counts.
- **Claude Code:** the May–June 2026 portfolio pass and the September 2026 rebuild (dated history, sanitization scan: clean, this README).
- **Commits:** 5, each with a `Co-Authored-By: Claude` trailer. **Tests:** none. `python -m py_compile` passes.

## License

MIT, see [LICENSE](LICENSE).

<!-- showcase:footer:start -->
---

<p align="center"><a href="https://github.com/Ark310/portfolio">← Back to the portfolio hub</a> · <a href="https://portfolio.khatris.ca">Interactive site</a> · <a href="https://github.com/Ark310/experience">Experience</a></p>

**Related projects:** [Weekly Time Reports](https://github.com/Ark310/weekly-time-reports) · [Resource Matrix](https://github.com/Ark310/resource-matrix) · [Support Portal Dashboard Widgets](https://github.com/Ark310/support-portal-dashboard-widgets)
<!-- showcase:footer:end -->

## Author

**Abdul Raqeeb Khatri** · [GitHub @Ark310](https://github.com/Ark310)
