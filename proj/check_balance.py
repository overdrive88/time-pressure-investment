"""Simulate stratified block randomisation and print condition counts per age stratum.

Run from the project folder:  python check_balance.py
"""
import random
from collections import Counter

from intro import compute_age_group, draw_treatment

N = 40
rng = random.Random(2024)

queues = {}
counts = {}
for i in range(N):
    age = rng.choice([22, 28, 34, 45, 52, 61, 68, 74])  # mix of younger / middle / older
    stratum = compute_age_group(age, 35, 60)
    treatment, queues = draw_treatment(queues, stratum, rng=rng)
    counts.setdefault(stratum, Counter())[treatment] += 1

print(f'{N} simulated participants (block size 4 within each age stratum)')
for stratum, c in sorted(counts.items()):
    n = sum(c.values())
    diff = abs(c['time_pressure'] - c['no_pressure'])
    print(f'  {stratum:8s} n={n:2d}  time_pressure={c["time_pressure"]:2d}  '
          f'no_pressure={c["no_pressure"]:2d}  |difference|={diff}')
    assert diff <= 2, 'block randomisation should keep each stratum within 2 of balance'
print('OK: each stratum is balanced to within one incomplete block (difference <= 2).')
