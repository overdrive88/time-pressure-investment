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
        display_name='RANDOMIZED treatment: Time pressure & investment choice',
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

# Clicking a config on the demo page jumps straight to the first participant's start screen
# (skipping oTree's "session links" page). If anything goes wrong it falls back to the normal flow.
DEMO_PAGE_INTRO_HTML = r"""
<p>Click a link to start as a participant. The first link randomises the condition by age group;
the DEMO links force one condition.</p>
<div id="demo-status" class="text-muted"></div>
<script>
(function () {
    document.addEventListener('click', function (ev) {
        var link = ev.target.closest && ev.target.closest('a.session-config');
        if (!link || ev.ctrlKey || ev.metaKey || ev.shiftKey || ev.button) return;
        ev.preventDefault();
        var original = link.href, name = original.replace(/\/+$/, '').split('/').pop();
        var status = document.getElementById('demo-status');
        status.textContent = 'Creating session...';
        var proto = location.protocol === 'https:' ? 'wss' : 'ws';
        var ws = new WebSocket(proto + '://' + location.host + '/create_demo_session');
        ws.onopen = function () { ws.send(JSON.stringify({session_config: name})); };
        ws.onerror = function () { location.href = original; };
        ws.onmessage = async function (m) {
            var d = JSON.parse(m.data);
            if (d.progress) { status.textContent = d.progress; return; }
            if (d.session_url) {
                try {
                    var html = await (await fetch(d.session_url)).text();
                    var hit = html.match(/\/InitializeParticipant\/\w+/);
                    if (hit) { location.href = hit[0]; return; }
                } catch (e) {}
                location.href = d.session_url;
            } else {
                location.href = original;  // let oTree show its own error message
            }
        };
    });
})();
</script>
"""

SECRET_KEY = '5295758245192'
