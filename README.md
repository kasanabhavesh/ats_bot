# recruit

24/7 job search and apply CLI for macOS with human-in-the-loop approval.

## Features

- Discover jobs via Adzuna, JSearch (RapidAPI), and LinkedIn (Playwright)
- LLM fit scoring and tailored resume + cover letter (PDF)
- Approval queue: `recruit review`, `approve`, `reject`
- LinkedIn Easy Apply assist (fills form, stops before Submit)
- Foreground worker: `recruit worker start` (Ctrl+C to stop)

## Requirements

- Python 3.11+
- macOS (MVP target)
- API keys in `~/.recruit/.env` (see `.env.example`)
- Optional: `brew install pango` + `pip install weasyprint` for PDF output (otherwise HTML artifacts are generated)

## Install

```bash
cd job_bot
python3 -m venv .venv
source .venv/bin/activate
make install    # pip install -e ".[dev]" && playwright install chromium
```

## First-time setup

```bash
recruit init
recruit profile import --from-resume ../resume/data/resume.ts
recruit login
recruit doctor
```

## Daily use

```bash
recruit discover run          # fetch jobs once
recruit run-once              # discover + score + tailor one cycle
recruit review                # pending approvals
recruit approve <id>
recruit apply <id>            # Easy Apply prep (headed browser)
```

## Continuous polling (foreground)

Keep a Terminal tab open:

```bash
recruit worker start
# Ctrl+C to stop
```

Check last run from another tab:

```bash
recruit worker status
```

## Build & rebuild after code changes

With editable install (`pip install -e ".[dev]"`):

1. Save code changes
2. **Ctrl+C** the worker tab if running
3. `recruit worker start` again

```bash
make test
recruit doctor
make rebuild   # reinstall + reminder to restart worker
```

## Configuration

- `~/.recruit/config.yaml` — search keywords, score threshold, poll interval
- `~/.recruit/.env` — API keys
- `~/.recruit/profiles/master.json` — your profile

## Disclaimer

Automated job applications may violate site terms of service. Use at your own risk. Always review tailored documents before applying.
