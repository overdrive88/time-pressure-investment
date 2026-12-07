import random
import time
from decimal import Decimal

from otree.api import *

from shared import NUM_DECISIONS, dollars, progress

doc = """Investment decision task: Option A (95% chance) vs Option B, optional timer."""


def _ev_a(a_c):
    return a_c * 95 / 100  # in cents


def _ev_b(b_c, b_prob):
    return b_c * b_prob / 100  # in cents


class C(BaseConstants):
    NAME_IN_URL = 'invest'
    PLAYERS_PER_GROUP = None
    NUM_DECISIONS = NUM_DECISIONS  # 10 real decisions
    # Round 1 is the practice slot (skipped unless practice_round=True), rounds 2..11 are real.
    NUM_ROUNDS = NUM_DECISIONS + 1
    DECISION_TIMEOUT = 10  # default; session config `decision_timeout` overrides
    A_PROB = 95  # Option A always pays out with 95% probability (avoids a "sacred" 100%)
    B_PROB_MIN, B_PROB_MAX = 20, 85  # allowed chance for Option B, in multiples of 5
    A_MIN_C, A_MAX_C = 300, 1000  # Option A pays $3.00 to $10.00, in 5-cent steps
    EV_GAP_HIGHER_C = 200  # b_higher: EV(B) = EV(A) + $2.00
    EV_GAP_LOWER_C = -200  # b_lower:  EV(B) = EV(A) - $2.00

    # Ten base decisions. Amounts are in CENTS so expected values are exact.
    # A pays a_c with 95%; B pays with probability b_prob. B's payout depends on the decision's
    # type, which is drawn at random for each participant (see creating_session):
    #   b_higher -> b_hi_c  (8 of the 10 decisions)
    #   b_lower  -> b_lo_c  (2 of the 10 decisions)
    # Every base decision works as either type, and B's payout is always above $0.
    DECISIONS = [
        dict(id=1, a_c=300, b_prob=20, b_hi_c=2425, b_lo_c=425),
        dict(id=2, a_c=440, b_prob=20, b_hi_c=3090, b_lo_c=1090),
        dict(id=3, a_c=350, b_prob=25, b_hi_c=2130, b_lo_c=530),
        dict(id=4, a_c=550, b_prob=25, b_hi_c=2890, b_lo_c=1290),
        dict(id=5, a_c=480, b_prob=40, b_hi_c=1640, b_lo_c=640),
        dict(id=6, a_c=720, b_prob=40, b_hi_c=2210, b_lo_c=1210),
        dict(id=7, a_c=500, b_prob=50, b_hi_c=1350, b_lo_c=550),
        dict(id=8, a_c=850, b_prob=50, b_hi_c=2015, b_lo_c=1215),
        dict(id=9, a_c=480, b_prob=80, b_hi_c=820, b_lo_c=320),
        dict(id=10, a_c=880, b_prob=80, b_hi_c=1295, b_lo_c=795),
    ]
    NUM_LOWER_EV = 2  # how many of the ten are b_lower for each participant
    PRACTICE = dict(id=0, a_c=500, b_prob=50, b_hi_c=950, b_lo_c=950)  # unscored

    # Sanity-check the design at import time.
    C_B_MIN, C_B_MAX = B_PROB_MIN, B_PROB_MAX
    for _d in DECISIONS:
        assert _d['a_c'] % 5 == 0 and _d['b_hi_c'] % 5 == 0 and _d['b_lo_c'] % 5 == 0, _d
        assert A_MIN_C <= _d['a_c'] <= A_MAX_C, _d
        assert C_B_MIN <= _d['b_prob'] <= C_B_MAX and _d['b_prob'] % 5 == 0, _d
        assert abs(_ev_b(_d['b_hi_c'], _d['b_prob']) - _ev_a(_d['a_c']) - EV_GAP_HIGHER_C) < 1e-9, _d
        assert abs(_ev_b(_d['b_lo_c'], _d['b_prob']) - _ev_a(_d['a_c']) - EV_GAP_LOWER_C) < 1e-9, _d
        assert _d['b_lo_c'] > 0 and _d['b_hi_c'] > 0, _d  # payouts never below zero
    assert len(DECISIONS) == NUM_DECISIONS and 0 < NUM_LOWER_EV < NUM_DECISIONS
    del _d, C_B_MIN, C_B_MAX


class Subsession(BaseSubsession):
    pass


class Group(BaseGroup):
    pass


class Player(BasePlayer):
    treatment = models.StringField()
    is_practice = models.BooleanField(initial=False)
    trial = models.IntegerField()  # 0 = practice, 1..10 = position of this decision for the participant
    decision_id = models.IntegerField()
    ev_type = models.StringField()  # b_higher (+$2) / b_lower (-$2); drawn per participant
    a_amount = models.FloatField()  # dollars
    a_prob = models.IntegerField()  # percent
    b_amount = models.FloatField()  # dollars
    b_prob = models.IntegerField()  # percent
    ev_a = models.FloatField()
    ev_b = models.FloatField()

    # blank=True so a timed-out submission can never fail validation.
    choice = models.StringField(
        choices=[['A', 'Option A'], ['B', 'Option B']],
        blank=True,
    )
    chose_risky = models.BooleanField()  # True = chose Option B (the lower-probability option)
    timed_out = models.BooleanField(initial=False)
    rt_ms = models.IntegerField(blank=True)  # client-side, from hidden input
    rt_server_ms = models.IntegerField()  # server-side backup
    page_loaded_at = models.FloatField()  # unix seconds
    submitted_at = models.FloatField()

    paid_this_round = models.BooleanField(initial=False)
    won_lottery = models.BooleanField()


# ---------------------------------------------------------------------------
def timeout_for(player):
    return player.session.config.get('decision_timeout', C.DECISION_TIMEOUT)


def creating_session(subsession):
    for p in subsession.get_players():
        pt = p.participant
        if subsession.round_number == 1:
            ids = [d['id'] for d in C.DECISIONS]
            order = ids[:]
            random.shuffle(order)  # random presentation order
            pt.round_order = order
            pt.lower_ev_ids = sorted(random.sample(ids, C.NUM_LOWER_EV))  # random lower-EV decisions
        if subsession.round_number == 1:
            spec, trial, lower = C.PRACTICE, 0, False
            ev_type = 'practice'
        else:
            trial = subsession.round_number - 1
            spec = next(d for d in C.DECISIONS if d['id'] == pt.round_order[trial - 1])
            lower = spec['id'] in pt.lower_ev_ids
            ev_type = 'b_lower' if lower else 'b_higher'
        b_c = spec['b_lo_c'] if lower else spec['b_hi_c']
        p.is_practice = trial == 0
        p.trial = trial
        p.decision_id = spec['id']
        p.ev_type = ev_type
        p.a_amount = spec['a_c'] / 100
        p.a_prob = C.A_PROB
        p.b_amount = b_c / 100
        p.b_prob = spec['b_prob']
        p.ev_a = _ev_a(spec['a_c']) / 100
        p.ev_b = _ev_b(b_c, spec['b_prob']) / 100


def settle_payment(player):
    """Pick one real decision at random, resolve it with a random draw, record the result."""
    rounds = [p for p in player.in_all_rounds() if not p.is_practice]
    drawn = random.choice(rounds)
    choice = drawn.field_maybe_none('choice')
    won, outcome_c = None, 0
    if not drawn.timed_out and choice is not None:
        prob, amount_c = (
            (drawn.a_prob, round(drawn.a_amount * 100)) if choice == 'A'
            else (drawn.b_prob, round(drawn.b_amount * 100))
        )
        won = random.random() * 100 < prob
        outcome_c = amount_c if won else 0
    drawn.paid_this_round = True
    drawn.won_lottery = won
    if player.session.config.get('pay_random_round', True):
        drawn.payoff = cu(Decimal(outcome_c) / 100)
    player.participant.paid_info = dict(
        trial=drawn.trial,
        choice=choice,
        timed_out=bool(drawn.timed_out),
        won=won,
        outcome=dollars(outcome_c),
        a_amount=f'{drawn.a_amount:.2f}',
        a_prob=drawn.a_prob,
        b_amount=f'{drawn.b_amount:.2f}',
        b_prob=drawn.b_prob,
        b_miss=100 - drawn.b_prob,
    )


# ---------------------------------------------------------------------------
class Decision(Page):
    form_model = 'player'
    form_fields = ['choice', 'rt_ms']
    timer_text = 'Time Remaining:'

    @staticmethod
    def is_displayed(player):
        if player.is_practice:
            return player.session.config.get('practice_round', False)
        return True

    @staticmethod
    def get_timeout_seconds(player):
        if player.participant.treatment == 'time_pressure':
            return timeout_for(player)
        return None

    @staticmethod
    def js_vars(player):
        # ran_out: previous decision timed out -> show a message beside the timer for 2 seconds
        ran_out = False
        if player.round_number > 1 and player.participant.treatment == 'time_pressure':
            ran_out = bool(player.in_round(player.round_number - 1).timed_out)
        if player.is_practice:
            return dict(progress(5, 'Practice decision (does not count)'), ran_out=ran_out)
        return dict(progress(5, f'Decision {player.trial} of {C.NUM_DECISIONS}'), ran_out=ran_out)

    @staticmethod
    def vars_for_template(player):
        if player.field_maybe_none('page_loaded_at') is None:
            player.page_loaded_at = time.time()
        a_c, b_c = round(player.a_amount * 100), round(player.b_amount * 100)
        return dict(
            a_amount=dollars(a_c),
            a_prob=player.a_prob,
            a_miss=100 - player.a_prob,
            b_amount=dollars(b_c),
            b_prob=player.b_prob,
            b_miss=100 - player.b_prob,
            practice=player.is_practice,
        )

    @staticmethod
    def before_next_page(player, timeout_happened):
        now = time.time()
        player.treatment = player.participant.treatment
        player.submitted_at = now
        loaded = player.field_maybe_none('page_loaded_at')
        player.rt_server_ms = round((now - loaded) * 1000) if loaded else None
        player.timed_out = bool(timeout_happened)
        choice = player.field_maybe_none('choice')
        # A choice is never invented on timeout.
        player.chose_risky = None if choice is None else (choice == 'B')
        if timeout_happened:
            player.rt_ms = None
        if not player.is_practice and player.trial == C.NUM_DECISIONS:
            settle_payment(player)


page_sequence = [Decision]


# ---------------------------------------------------------------------------
# Custom export: one row per participant-decision (long format), practice excluded
# ---------------------------------------------------------------------------
def participant_value(pt, name):
    """Participant field, or None if it was never set (e.g. dropout before that page)."""
    try:
        return getattr(pt, name)
    except Exception:
        return None


def custom_export(players):
    yield [
        'participant_code', 'session_code', 'age', 'age_group', 'treatment',
        'fin_familiarity', 'has_invested',
        'initial_comp_attempts', 'initial_comp_first_try_correct', 'passed_initial_comp',
        'round_number', 'decision_id', 'ev_type',
        'a_amount', 'a_prob', 'b_amount', 'b_prob', 'ev_a', 'ev_b',
        'choice', 'chose_risky', 'timed_out', 'rt_ms', 'rt_server_ms',
        'paid_this_round', 'won_lottery',
        'ev_better_exists', 'risk_attitude', 'time_limit_impact',
        'excluded', 'exclusion_reason',
    ]
    for p in players:
        if p.is_practice or p.field_maybe_none('submitted_at') is None:
            continue  # practice rounds and decisions never reached/submitted
        pt = p.participant
        f = lambda name: participant_value(pt, name)
        yield [
            pt.code, p.session.code, f('age'), f('age_group'), f('treatment'),
            f('fin_familiarity'), f('has_invested'),
            f('initial_comp_attempts'), f('initial_comp_first_try_correct'), f('passed_initial_comp'),
            p.trial, p.decision_id, p.ev_type,
            p.a_amount, p.a_prob, p.b_amount, p.b_prob, p.ev_a, p.ev_b,
            p.field_maybe_none('choice'), p.field_maybe_none('chose_risky'), p.timed_out,
            p.field_maybe_none('rt_ms'), p.field_maybe_none('rt_server_ms'),
            p.paid_this_round, p.field_maybe_none('won_lottery'),
            f('ev_better_exists'), f('risk_attitude'), f('time_limit_impact'),
            f('excluded'), f('exclusion_reason'),
        ]
