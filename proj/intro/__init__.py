import copy
import random

from otree.api import *

from shared import NUM_DECISIONS, number_word, progress

doc = """Consent, background questions, instructions, comprehension check,
stratified block randomisation to condition."""


class C(BaseConstants):
    NAME_IN_URL = 'intro'
    PLAYERS_PER_GROUP = None
    NUM_ROUNDS = 1

    # Defaults; each can be overridden from the session config.
    YOUNGER_MAX_AGE = 35
    OLDER_MIN_AGE = 60
    DECISION_TIMEOUT = 10
    BLOCK_SIZE = 4  # two time-pressure + two no-pressure per block
    TREATMENTS = ['time_pressure', 'no_pressure']

    # Comprehension check: field -> (correct value, message shown when wrong).
    # comp_time is only asked in the time-pressure condition.
    COMP_QUESTIONS = dict(
        comp_paid=('one', 'One of your decisions will be paid out. Please re-answer question one.'),
        comp_options=('two', 'You select from two options. Please re-answer question two.'),
        comp_time=('ten', 'You get ten seconds to choose an option. Please re-answer question three.'),
    )


class Subsession(BaseSubsession):
    pass


class Group(BaseGroup):
    pass


class Player(BasePlayer):
    consent = models.BooleanField(
        label='Do you agree to participate in this study?',
        choices=[[True, 'YES'], [False, 'NO']],
        widget=widgets.RadioSelect,
    )

    age = models.IntegerField(label='What is your age?', min=18, max=100)
    age_group = models.StringField()
    fin_familiarity = models.IntegerField(
        label='How familiar are you with investing?',
        choices=[[1, '1 – Not at all Familiar'], [2, '2 – Not Very Familiar'], [3, '3 – Familiar'],
                 [4, '4 – Extremely Familiar']],
        widget=widgets.RadioSelect,
    )
    has_invested = models.BooleanField(
        label='Do you personally invest in stocks or bonds?',
        choices=[[True, 'Yes'], [False, 'No']],
        widget=widgets.RadioSelect,
    )

    comp_paid = models.StringField(
        label='How many decisions will be paid out?',
        choices=[('none', 'None'), ('one', 'One'), ('three', 'Three'), ('all', 'All of them')],
        widget=widgets.RadioSelect,
    )
    comp_options = models.StringField(
        label='How many options will I select from, for each decision?',
        choices=[('two', 'Two'), ('four', 'Four'), ('five', 'Five'), ('ten', 'Ten')],
        widget=widgets.RadioSelect,
    )
    comp_time = models.StringField(
        label='How much time will I get to choose an option?',
        choices=[('five', 'Five seconds'), ('ten', 'Ten Seconds'), ('twenty', 'Twenty Seconds'),
                 ('unlimited', 'Unlimited Time')],
        widget=widgets.RadioSelect,
    )
    comp_wrong_selections = models.IntegerField(blank=True)  # hidden; counted in the browser
    initial_comp_attempts = models.IntegerField(initial=0)  # server-side submissions
    initial_comp_first_try_correct = models.BooleanField()
    passed_initial_comp = models.BooleanField()

    treatment = models.StringField()  # copy of participant.treatment for exports


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def cfg(player, key, default):
    return player.session.config.get(key, default)


def compute_age_group(age, younger_max, older_min):
    if age <= younger_max:
        return 'younger'
    if age >= older_min:
        return 'older'
    return 'middle'


def draw_treatment(queues, stratum, rng=random, force=None, block_size=C.BLOCK_SIZE):
    """Block randomisation within a stratum. Returns (treatment, new_queues).

    Each stratum has its own queue. When empty it is refilled with a freshly
    shuffled block of `block_size` (half time_pressure, half no_pressure).
    """
    queues = copy.deepcopy(queues) if queues else {}
    queue = queues.setdefault(stratum, [])
    if not queue:
        block = (C.TREATMENTS * (block_size // 2))[:block_size]
        rng.shuffle(block)
        queue.extend(block)
    drawn = queue.pop(0)
    return (force or drawn), queues


def creating_session(subsession):
    for p in subsession.get_players():
        p.participant.excluded = False
        p.participant.exclusion_reason = ''
    subsession.session.queues = {}


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
class Consent(Page):
    form_model = 'player'
    form_fields = ['consent']

    @staticmethod
    def js_vars(player):
        return progress(1)

    @staticmethod
    def before_next_page(player, timeout_happened):
        if not player.consent:
            player.participant.excluded = True
            player.participant.exclusion_reason = 'no_consent'

    @staticmethod
    def app_after_this_page(player, upcoming_apps):
        if not player.consent:
            return 'post'  # post's first page is the polite end page for non-consenters


class Demographics(Page):
    form_model = 'player'
    form_fields = ['age', 'fin_familiarity', 'has_invested']

    @staticmethod
    def js_vars(player):
        return progress(2)

    @staticmethod
    def before_next_page(player, timeout_happened):
        p = player.participant
        group = compute_age_group(
            player.age,
            cfg(player, 'younger_max_age', C.YOUNGER_MAX_AGE),
            cfg(player, 'older_min_age', C.OLDER_MIN_AGE),
        )
        player.age_group = group
        p.age = player.age
        p.age_group = group
        p.fin_familiarity = player.fin_familiarity
        p.has_invested = player.has_invested
        # Stratified block randomisation (stratum = age group). Done here because the
        # instructions that follow differ by condition.
        treatment, queues = draw_treatment(
            player.session.queues, group, force=cfg(player, 'force_treatment', None)
        )
        player.session.queues = queues
        p.treatment = treatment
        player.treatment = treatment


class Instructions(Page):
    @staticmethod
    def js_vars(player):
        return progress(3)

    @staticmethod
    def vars_for_template(player):
        return dict(
            time_pressure=player.participant.treatment == 'time_pressure',
            pay=cfg(player, 'pay_random_round', True),
            num_decisions=number_word(NUM_DECISIONS),
            timeout=number_word(cfg(player, 'decision_timeout', C.DECISION_TIMEOUT)),
        )


class Comprehension(Page):
    form_model = 'player'

    @staticmethod
    def get_form_fields(player):
        fields = ['comp_paid', 'comp_options', 'comp_wrong_selections']
        if player.participant.treatment == 'time_pressure':
            fields.insert(2, 'comp_time')
        return fields

    @staticmethod
    def js_vars(player):
        # Also carries the rules for the page script, so Next stays greyed out until
        # every answer is correct.
        asked = ['comp_paid', 'comp_options']
        if player.participant.treatment == 'time_pressure':
            asked.append('comp_time')
        rules = {f: dict(correct=C.COMP_QUESTIONS[f][0], message=C.COMP_QUESTIONS[f][1]) for f in asked}
        return dict(progress(4), comp_rules=rules)

    @staticmethod
    def vars_for_template(player):
        return dict(time_pressure=player.participant.treatment == 'time_pressure')

    @staticmethod
    def error_message(player, values):
        """Server-side backstop (the page script normally blocks wrong answers first)."""
        player.initial_comp_attempts += 1
        msgs = [
            msg for field, (correct, msg) in C.COMP_QUESTIONS.items()
            if field in values and values[field] != correct
        ]
        if msgs:
            return ' '.join(msgs)

    @staticmethod
    def before_next_page(player, timeout_happened):
        p = player.participant
        wrong = player.field_maybe_none('comp_wrong_selections') or 0
        player.initial_comp_first_try_correct = wrong == 0 and player.initial_comp_attempts <= 1
        player.passed_initial_comp = True  # must answer everything correctly to get here
        p.initial_comp_attempts = player.initial_comp_attempts
        p.initial_comp_first_try_correct = player.initial_comp_first_try_correct
        p.passed_initial_comp = player.passed_initial_comp


page_sequence = [Consent, Demographics, Instructions, Comprehension]
