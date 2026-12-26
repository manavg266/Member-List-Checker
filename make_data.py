"""Creates two SIMULATED member lists with problems planted on purpose.

No real people, companies or insurers. Run: python make_data.py
"""
import random
from datetime import date, timedelta

import pandas as pd

FIRST = ["Asha", "Ravi", "Neha", "Imran", "Kiran", "Meera", "Arjun", "Fatima", "Joseph", "Simran",
         "Vikram", "Pooja", "Rahul", "Anita", "Suresh", "Divya", "Karan", "Leela", "Mohan", "Tara"]
LAST = ["Sharma", "Khan", "Patel", "Singh", "Iyer", "Das", "Thomas", "Reddy", "Kaur", "Joshi"]


def make(seed=5, n=200):
    """Returns (hr, insurer, planted). planted = {problem: [employee IDs]}."""
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        rows.append({
            "emp_id": 1001 + i,
            "name": f"{rng.choice(FIRST)} {rng.choice(LAST)}",
            "dob": date(rng.randint(1970, 2001), rng.randint(1, 12), rng.randint(1, 28)),
            "status": "Active",
            "joined": date(2022, 1, 1) + timedelta(days=rng.randint(0, 1400)),
            "left": None,
        })
    ids = rng.sample(range(n), 25)     # 25 different employees get a problem
    joiners, leavers, swapped, wrong, dup, blank = (
        ids[:8], ids[8:13], ids[13:16], ids[16:18], ids[18:21], ids[21:23])

    for i in joiners:                  # joined recently, insurer not told
        rows[i]["joined"] = date(2026, 10, 1) + timedelta(days=rng.randint(0, 75))
    for i in leavers:                  # left recently, insurer not told
        rows[i]["status"] = "Left"
        rows[i]["left"] = date(2026, 10, 1) + timedelta(days=rng.randint(0, 75))
    for i in swapped:                  # day and month will be swapped at the insurer
        rows[i]["dob"] = date(1990, 5, 7 + swapped.index(i))

    insurer = [{"emp_id": r["emp_id"], "name": r["name"], "dob": r["dob"]}
               for i, r in enumerate(rows) if i not in joiners]
    by_id = {r["emp_id"]: r for r in insurer}
    for i in swapped:
        r = by_id[1001 + i]
        r["dob"] = date(r["dob"].year, r["dob"].day, r["dob"].month)
    for i in wrong:
        by_id[1001 + i]["dob"] += timedelta(days=400)
    for i in dup:
        insurer.append(dict(by_id[1001 + i]))
    for i in blank:
        rows[i]["dob"] = None
    insurer.append({"emp_id": 9001, "name": "Unknown Person", "dob": date(1988, 8, 8)})

    planted = {
        "Active but not insured": [1001 + i for i in joiners],
        "Left but still insured": [1001 + i for i in leavers],
        "Date of birth differs": [1001 + i for i in swapped + wrong],
        "Duplicate on insurer list": [1001 + i for i in dup],
        "Date of birth missing or unlikely": [1001 + i for i in blank],
        "Insured but not on HR list": [9001],
    }
    return pd.DataFrame(rows), pd.DataFrame(insurer), planted


if __name__ == "__main__":
    hr, insurer, planted = make()
    hr.to_excel("data/hr_list.xlsx", index=False)
    insurer.to_excel("data/insurer_list.xlsx", index=False)
    print(f"HR list: {len(hr)} rows. Insurer list: {len(insurer)} rows.")
    print("Problems planted:", {k: len(v) for k, v in planted.items()})
