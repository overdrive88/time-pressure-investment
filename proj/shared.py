"""Helpers shared by all apps (progress indicator, money formatting)."""

STEPS = [
    'Consent',
    'About you',
    'Instructions',
    'Comprehension check',
    'Decisions',
    'Follow-up questions',
    'Payout',
    'Thank you',
]

NUM_DECISIONS = 10  # real (scored) decisions per participant; invest.C.NUM_DECISIONS reads this


def progress(step, label=None):
    """Return the js_vars dict used by _templates/global/Page.html."""
    return dict(step=step, total=len(STEPS), label=label or STEPS[step - 1])


def dollars(cents):
    """12345 -> '$123.45'"""
    return f'${cents / 100:,.2f}'


_WORDS = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten',
          'eleven', 'twelve', 'thirteen', 'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen',
          'nineteen', 'twenty']


def number_word(n):
    """10 -> 'ten' (falls back to digits above twenty)."""
    return _WORDS[n] if isinstance(n, int) and 0 <= n < len(_WORDS) else str(n)
