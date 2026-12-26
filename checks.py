"""Compares an HR list with an insurer list. Simple rules, no machine learning."""
import pandas as pd

HR_COLUMNS = ["emp_id", "name", "dob", "status", "joined", "left"]
INSURER_COLUMNS = ["emp_id", "name", "dob"]
RESULT_COLUMNS = ["emp_id", "name", "problem", "detail", "action", "premium_effect"]


def missing_columns(df, needed):
    return [c for c in needed if c not in df.columns]


def to_date(value):
    """Reads 1990-07-05 as year first and 05-07-1990 as day first: both are 5 July."""
    text = str(value).strip()
    year_first = text[:4].isdigit()
    return pd.to_datetime(text, errors="coerce", dayfirst=not year_first)


def clean(df):
    """Same format for both lists, so that they can be compared fairly."""
    df = df.copy()
    # IDs as text: Excel may turn 1001 into 1001.0
    df["emp_id"] = df["emp_id"].astype(str).str.strip().str.replace(r"\.0$", "", regex=True)
    # Remove extra spaces and ignore capital letters in names
    df["name"] = df["name"].astype(str).str.split().str.join(" ").str.title()
    for col in ["dob", "joined", "left"]:
        if col in df:
            df[col] = df[col].map(to_date).astype("datetime64[ns]")
    if "status" in df:
        df["status"] = df["status"].astype(str).str.strip().str.title()
    return df


def pro_rata(annual_premium, first_day, policy_start, policy_end):
    """Premium for the days of cover left, counting both the first and last day."""
    first_day = max(first_day, policy_start)
    days = max((policy_end - first_day).days + 1, 0)
    total_days = (policy_end - policy_start).days + 1
    return round(annual_premium * days / total_days, 2)


def compare(hr, insurer, annual_premium, policy_start, policy_end, today):
    """Returns one row for each problem found."""
    hr, insurer = clean(hr), clean(insurer)
    policy_start, policy_end = pd.Timestamp(policy_start), pd.Timestamp(policy_end)
    today = pd.Timestamp(today)
    found = []

    def add(row, problem, detail, action, effect=0.0):
        found.append([row["emp_id"], row["name"], problem, detail, action, effect])

    # 1. Duplicates in either list
    for label, df in [("HR list", hr), ("insurer list", insurer)]:
        for _, r in df[df.duplicated("emp_id")].iterrows():
            add(r, f"Duplicate on {label}", "Same ID appears again", "Remove the extra entry")
    hr = hr.drop_duplicates("emp_id")
    insurer = insurer.drop_duplicates("emp_id")

    # 2. Date of birth missing, or age outside 18 to 80
    age = (today - hr["dob"]).dt.days / 365.25
    bad_dob = hr["dob"].isna() | (age < 18) | (age > 80)
    for _, r in hr[bad_dob & (hr["status"] == "Active")].iterrows():
        add(r, "Date of birth missing or unlikely", "Check the HR record", "Ask HR to confirm")

    # 3. Put the two lists side by side
    both = hr.merge(insurer, on="emp_id", how="outer", suffixes=("", "_ins"), indicator=True)

    for _, r in both.iterrows():
        if r["_merge"] == "right_only":
            r["name"] = r["name_ins"]
            add(r, "Insured but not on HR list", "HR has no such ID", "Ask HR to confirm")

        elif r["_merge"] == "left_only":
            if r["status"] == "Active":
                if pd.isna(r["joined"]):
                    add(r, "Active but not insured", "Joining date missing", "Ask HR, then add")
                    continue
                cost = pro_rata(annual_premium, r["joined"], policy_start, policy_end)
                add(r, "Active but not insured", f"Joined {r['joined']:%d-%m-%Y}",
                    "Send addition request", -cost)

        else:
            if r["status"] == "Left":
                if pd.isna(r["left"]):
                    add(r, "Left but still insured", "Leaving date missing", "Ask HR, then remove")
                    continue
                refund = pro_rata(annual_premium, r["left"] + pd.Timedelta(days=1),
                                  policy_start, policy_end)
                add(r, "Left but still insured", f"Left {r['left']:%d-%m-%Y}",
                    "Send deletion request", refund)
                continue
            if pd.notna(r["dob"]) and r["dob"] != r["dob_ins"]:
                add(r, "Date of birth differs", dob_detail(r["dob"], r["dob_ins"]),
                    "Send correction request")
            if r["name"] != r["name_ins"]:
                add(r, "Name differs", f"Insurer has {r['name_ins']}", "Send correction request")

    return pd.DataFrame(found, columns=RESULT_COLUMNS)


def dob_detail(hr_dob, insurer_dob):
    if pd.isna(insurer_dob):
        return "Blank at the insurer"
    text = f"HR {hr_dob:%d-%m-%Y}, insurer {insurer_dob:%d-%m-%Y}"
    swapped = (hr_dob.year == insurer_dob.year and hr_dob.day == insurer_dob.month
               and hr_dob.month == insurer_dob.day)
    return text + (" (day and month swapped)" if swapped else "")
