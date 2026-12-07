from otree.api import *

from shared import progress

doc = """Follow-up questions, payout, thank-you."""


class C(BaseConstants):
    NAME_IN_URL = 'post'
    PLAYERS_PER_GROUP = None
    NUM_ROUNDS = 1

    # Optional: shown on the final page only if non-empty (e.g. for Prolific).
    COMPLETION_CODE = ''
    COMPLETION_URL = ''  # e.g. 'https://app.prolific.com/submissions/complete?cc=XXXXXXXX'


class Subsession(BaseSubsession):
    pass


class Group(BaseGroup):
    pass


class Player(BasePlayer):
    ev_better_exists = models.StringField(
        label='For at least some of these questions, is there a choice that selected repeatedly, '
        'would average out to earning you more money than the other option?',
        choices=[('yes', 'Yes'), ('no', 'No'), ('unsure', 'Unsure')],
        widget=widgets.RadioSelect,
    )
    ev_better_correct = models.BooleanField()  # 'yes' is correct: some decisions have a higher-EV option
    risk_attitude = models.IntegerField(
        label='To what extent do you consider yourself risk-averse or risk-loving?',
        choices=[
            [1, '1 – I am very risk averse.'],
            [2, '2 – I am risk averse.'],
            [3, '3 – I am somewhat risk-averse.'],
            [4, '4 – I am neither risk-averse nor risk-loving.'],
            [5, '5 – I am somewhat risk-loving.'],
            [6, '6 – I am risk-loving.'],
            [7, '7 – I am very risk-loving.'],
        ],
        widget=widgets.RadioSelect,
    )
    time_limit_impact = models.IntegerField(  # time-pressure condition only
        label='From a scale of 1-5, to what extent did the time-limit impact your ability to make these decisions?',
        choices=[
            [1, '1 – It did not impact my ability to make these decisions at all.'],
            [2, '2'],
            [3, '3'],
            [4, '4'],
            [5, '5 – It significantly impacted my ability to make these decisions.'],
        ],
        widget=widgets.RadioSelect,
    )


def paid(player):
    return player.session.config.get('pay_random_round', True)


class NoConsentEnd(Page):
    """Polite end page for people who did not consent (reached via app_after_this_page)."""

    @staticmethod
    def is_displayed(player):
        return player.participant.exclusion_reason == 'no_consent'


class FollowUp(Page):
    form_model = 'player'

    @staticmethod
    def is_displayed(player):
        return not player.participant.excluded

    @staticmethod
    def get_form_fields(player):
        fields = ['ev_better_exists', 'risk_attitude']
        if player.participant.treatment == 'time_pressure':
            fields.append('time_limit_impact')
        return fields

    @staticmethod
    def js_vars(player):
        return progress(6)

    @staticmethod
    def vars_for_template(player):
        return dict(pay=paid(player))

    @staticmethod
    def before_next_page(player, timeout_happened):
        pt = player.participant
        player.ev_better_correct = player.ev_better_exists == 'yes'
        pt.ev_better_exists = player.ev_better_exists
        pt.risk_attitude = player.risk_attitude
        if pt.treatment == 'time_pressure':
            pt.time_limit_impact = player.time_limit_impact


class Payout(Page):
    @staticmethod
    def is_displayed(player):
        return not player.participant.excluded and paid(player)

    @staticmethod
    def js_vars(player):
        return progress(7)

    @staticmethod
    def vars_for_template(player):
        info = player.participant.paid_info
        return dict(info=info, chose_a=info['choice'] == 'A', chose_b=info['choice'] == 'B')


class ThankYou(Page):
    @staticmethod
    def is_displayed(player):
        return not player.participant.excluded

    @staticmethod
    def js_vars(player):
        return progress(8)

    @staticmethod
    def vars_for_template(player):
        return dict(completion_code=C.COMPLETION_CODE, completion_url=C.COMPLETION_URL)


page_sequence = [NoConsentEnd, FollowUp, Payout, ThankYou]
