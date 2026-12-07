from os import environ

# ---------------------------------------------------------------------------
# Session configs. Every tunable experiment parameter lives here or in a C class.
# ---------------------------------------------------------------------------
_BASE = dict(
    app_sequence=['intro', 'invest', 'post'],
    num_demo_participants=4,
    decision_timeout=10,  # [DECISION] seconds allowed per decision under time pressure
    younger_max_age=35,  # [DECISION] age <= this -> 'younger'
    older_min_age=60,  # [DECISION] age >= this -> 'older'; in between -> 'middle'
    practice_round=False,  # not in the protocol document; set True to add one unscored practice decision
    pay_random_round=True,  # one random decision is paid out (real money, dollars as shown)
    force_treatment=None,  # None / 'time_pressure' / 'no_pressure'
)

SESSION_CONFIGS = [
    dict(
        name='time_pressure_invest',
        display_name='Time pressure & investment choice',
        **_BASE,
    ),
    dict(
        name='demo_time_pressure',
        display_name='DEMO: time-pressure condition',
        **{**_BASE, 'force_treatment': 'time_pressure'},
    ),
    dict(
        name='demo_no_pressure',
        display_name='DEMO: no-time-pressure condition',
        **{**_BASE, 'force_treatment': 'no_pressure'},
    ),
]

# Payoffs are real US dollars exactly as shown to participants (USE_POINTS = False).
SESSION_CONFIG_DEFAULTS = dict(real_world_currency_per_point=1, participation_fee=0.00, doc="")

PARTICIPANT_FIELDS = [
    # set in intro
    'excluded',
    'exclusion_reason',
    'age',
    'age_group',
    'fin_familiarity',
    'has_invested',
    'initial_comp_attempts',
    'initial_comp_first_try_correct',
    'passed_initial_comp',
    'treatment',
    # set in invest
    'round_order',
    'lower_ev_ids',
    'paid_info',
    # set in post
    'ev_better_exists',
    'risk_attitude',
    'time_limit_impact',
]
SESSION_FIELDS = ['queues']  # per-age-stratum treatment queues (block randomization)

LANGUAGE_CODE = 'en'
REAL_WORLD_CURRENCY_CODE = 'USD'
USE_POINTS = False

ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = environ.get('OTREE_ADMIN_PASSWORD')

DEMO_PAGE_INTRO_HTML = """
<p>Time pressure and risky investment choice. Use the two DEMO links to click
through each condition, or the first link for the real (randomised) design.</p>
"""

SECRET_KEY = '5295758245192'
