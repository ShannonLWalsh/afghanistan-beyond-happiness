"""Equal-odds arithmetic benchmark from existing paired, annual weighted proportions.
No new microdata estimates or inferential tests. Run from any directory.
"""
from pathlib import Path
import pandas as pd
import numpy as np
ROOT = Path(__file__).resolve().parent
ITEMS = ['fear_demonstration','fear_voting','fear_public_office']
def calculate():
    p = pd.read_csv(ROOT/'paired_base_rate.csv')
    p = p[p.item.isin(ITEMS)].copy()
    assert len(p)==18 and not p.duplicated(['year','item']).any()
    assert p[['male_unhappy','female_unhappy','male_adverse','female_adverse']].apply(lambda x:x.between(0,1,inclusive='neither')).all().all()
    r = (p.female_unhappy/(1-p.female_unhappy))/(p.male_unhappy/(1-p.male_unhappy))
    p['unhappiness_odds_ratio'] = r
    p['implied_female_adverse_equal_or'] = r*p.male_adverse/(1-p.male_adverse+r*p.male_adverse)
    p['expected_equal_or_gap'] = p.implied_female_adverse_equal_or-p.male_adverse
    p['actual_minus_equal_or_gap'] = p.actual_gap-p.expected_equal_or_gap
    p.to_csv(ROOT/'paired_equal_odds.csv',index=False)
    return p
if __name__ == '__main__':
    p = calculate()
    print((100*p.groupby('item')[['actual_gap','expected_equal_pr_gap','expected_equal_or_gap','actual_minus_equal_or_gap']].mean()).round(4).to_string())
