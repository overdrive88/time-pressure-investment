from otree.api import *

from . import *


class PlayerBot(Bot):
    cases = ['no_consent', 'retry', 'timeout', 'no_pressure']

    def play_round(self):
        if self.case == 'no_consent':
            # The end page deliberately has no Next button.
            yield Submission(NoConsentEnd, check_html=False)
            return

        answers = dict(ev_better_exists='yes', risk_attitude=4)
        if self.participant.treatment == 'time_pressure':
            answers['time_limit_impact'] = 3
        yield FollowUp, answers
        assert self.player.ev_better_correct is True
        if self.session.config['pay_random_round']:
            yield Payout
        yield ThankYou
