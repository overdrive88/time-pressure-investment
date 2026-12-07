# Time pressure, age, and risky investment choice (oTree)

A between-subjects experiment (age group x time pressure / no time pressure). Participants make ten
choices between Option A (95% chance of a payout) and Option B (a lower chance of a larger payout).
Eight decisions have B's expected value $2 above A's, two have it $2 below (chosen at random per
participant, shown in random order). One decision is drawn and paid out.

## Setup (Windows PowerShell)

Requires Python 3.10+.

```powershell
git clone <this repo>
cd <repo>
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r proj\requirements.txt requests
cd proj
otree devserver          # http://localhost:8000
```

`requests` is only needed for the bot tests. Activating the venv matters: `devserver` launches a
second `otree` process by name.

## Configs

* `time_pressure_invest` – randomised design (stratified by age group)
* `demo_time_pressure`, `demo_no_pressure` – force one condition for click-through

## Test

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
