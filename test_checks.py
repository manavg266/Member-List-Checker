"""Run: python test_checks.py"""
from datetime import date

import pandas as pd

from checks import clean, compare, missing_columns, pro_rata, to_date
from make_data import make

START, END, TODAY = date(2026, 4, 1), date(2027, 3, 31), date(2026, 12, 26)


def test_finds_every_planted_problem_and_nothing_else():
    for seed in range(30):
        hr, insurer, planted = make(seed)
        result = compare(hr, insurer, 9000, START, END, TODAY)
        found = {(p, i) for p, i in zip(result["problem"], result["emp_id"])}
        expected = {(p, str(i)) for p, ids in planted.items() for i in ids}
        assert found == expected, (seed, found ^ expected)


def test_pro_rata():
    s, e = pd.Timestamp(START), pd.Timestamp(END)
    assert pro_rata(9000, s, s, e) == 9000                              # full year
    assert pro_rata(9000, pd.Timestamp("2027-03-31"), s, e) == 24.66    # one day
    assert pro_rata(9000, pd.Timestamp("2020-01-01"), s, e) == 9000     # joined long ago
    assert pro_rata(9000, pd.Timestamp("2027-04-05"), s, e) == 0        # after the policy


def test_messy_input():
    df = clean(pd.DataFrame({"emp_id": [101.0, " 102 "], "name": ["  asha   SHARMA", "Ravi Khan"],
                             "dob": ["05-07-1990", "not a date"]}))
    assert list(df["emp_id"]) == ["101", "102"]
    assert df["name"][0] == "Asha Sharma"
    assert df["dob"][0] == pd.Timestamp(1990, 7, 5)      # 5 July, not 7 May
    assert pd.isna(df["dob"][1])


def test_both_date_styles_mean_the_same_day():
    for text in ["1990-07-05", "05-07-1990", "05/07/1990", "1990-07-05 00:00:00"]:
        assert to_date(text) == pd.Timestamp(1990, 7, 5), text
    assert pd.isna(to_date(None))


def test_missing_columns():
    assert missing_columns(pd.DataFrame({"emp_id": []}), ["emp_id", "dob"]) == ["dob"]


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("passed:", name)
