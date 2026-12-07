from otree.api import *
from otree.database import db

from . import *

TIMEOUT_TRIAL = 3  # in the 'timeout' case, time-pressure participants time out on this decision


class PlayerBot(Bot):
    cases = ['no_consent', 'retry', 'timeout', 'no_pressure']

    def play_round(self):
        if self.case == 'no_consent':
            return  # skipped by app_after_this_page
        rn = self.round_number
        player = self.player
        if player.is_practice and not self.session.config['practice_round']:
            return

        treatment = self.participant.treatment
        if self.case == 'timeout' and treatment == 'time_pressure' and player.trial == TIMEOUT_TRIAL:
            yield Submission(Decision, {}, timeout_happened=True)
            db.expire_all()  # bot session caches objects loaded before the submit
            assert self.player.in_round(rn).timed_out is True
            assert self.player.in_round(rn).field_maybe_none('choice') is None
            assert self.player.in_round(rn).field_maybe_none('chose_risky') is None
            assert self.player.in_round(rn).field_maybe_none('rt_ms') is None
        else:
            choice = 'B' if rn % 2 == 0 else 'A'
            yield Decision, dict(choice=choice, rt_ms=1500)
            db.expire_all()
            assert self.player.in_round(rn).timed_out is False
            assert self.player.in_round(rn).chose_risky == (choice == 'B')
            assert self.player.in_round(rn).rt_ms == 1500

        if rn == C.NUM_ROUNDS:
            order = self.participant.round_order
            assert sorted(order) == list(range(1, C.NUM_DECISIONS + 1))
            info = self.participant.paid_info
            assert 1 <= info['trial'] <= C.NUM_DECISIONS
            paid = [p for p in self.player.in_all_rounds() if p.paid_this_round]
            assert len(paid) == 1
