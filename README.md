# Time pressure, age, and risky investment choice (oTree)

A between-subjects experiment (age group x time pressure / no time pressure). Participants make ten
choices between Option A (95% chance of a payout) and Option B (a lower chance of a larger payout).
Eight decisions have B's expected value $2 above A's, two have it $2 below (chosen at random per
participant, shown in random order). One decision is drawn and paid out.

## Quick start

Install [Python 3.10+](https://www.python.org/downloads/) first (on Windows, tick "Add python.exe to PATH").
Then download or clone this repo and:

| System | Start the study | Run the tests |
|---|---|---|
| Windows | double-click `run.bat` | `.un.ps1 -Test` |
| macOS / Linux | `./run.sh` | `./run.sh test` |

The first run creates a private Python environment and installs oTree (about two minutes). After that it
starts immediately. Open **http://localhost:8000** in your browser and click a config. Press Ctrl+C
(or close the window) to stop.

Manual setup, if you prefer:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1        # macOS/Linux: source .venv/bin/activate
pip install -r proj/requirements.txt
cd proj
otree devserver
```

Activating the venv matters: `devserver` launches a second `otree` process by name.

## Configs

* `time_pressure_invest` – randomised design (stratified by age group)
* `demo_time_pressure`, `demo_no_pressure` – force one condition for click-through

## Test

From `proj/` with the environment active:

```powershell
otree test time_pressure_invest      # bots: no consent, retry, timeout, no pressure
python check_balance.py              # block-randomisation balance check
```

## Data

* Standard oTree export (all fields are model/participant fields).
* Custom export `invest`: one row per participant x real decision (long format).

## Where to change things

* Session parameters (timeout, age cutoffs, payment on/off, practice round): `proj/settings.py`
* Decisions and ranges: `proj/invest/__init__.py` (`C.DECISIONS`; amounts in cents, checked at startup)
* Comprehension questions and messages: `proj/intro/__init__.py` (`C.COMP_QUESTIONS`)
* Completion code / redirect URL (optional): `proj/post/__init__.py`
* Before real data collection: set `SECRET_KEY` and `OTREE_ADMIN_PASSWORD`, and add the IRB consent text
  to `proj/intro/Consent.html`.
