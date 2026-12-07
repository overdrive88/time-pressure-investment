from otree.api import *

from . import *

CASES = ['no_consent', 'retry', 'timeout', 'no_pressure']


def right_answers(treatment):
    answers = dict(comp_paid='one', comp_options='two')
    if treatment == 'time_pressure':
        answers['comp_time'] = 'ten'
    return answers


class PlayerBot(Bot):
    # Each case is a full run of the session; all apps list the same cases.
    cases = CASES

    def play_round(self):
        if self.case == 'no_consent':
            yield Consent, dict(consent=False)
            assert self.participant.excluded is True
            assert self.participant.exclusion_reason == 'no_consent'
            return

        yield Consent, dict(consent=True)
        yield Demographics, dict(age=25, fin_familiarity=3, has_invested=True)
        assert self.participant.age_group == 'younger'
        treatment = self.participant.treatment
        assert treatment in ('time_pressure', 'no_pressure')
        assert self.player.treatment == treatment
        yield Instructions

        right = right_answers(treatment)
        if self.case == 'retry':
            # a wrong answer is blocked server-side too (the page script normally does it first)
            yield SubmissionMustFail(Comprehension, dict(right, comp_paid='all', comp_options='ten'))
            yield Comprehension, right
            assert self.player.initial_comp_attempts == 2
            assert self.player.initial_comp_first_try_correct is False
        else:
            yield Comprehension, right
            assert self.player.initial_comp_attempts == 1
            assert self.player.initial_comp_first_try_correct is True
        assert self.participant.passed_initial_comp is True
