from datetime import date

import pandas as pd
import streamlit as st

from checks import HR_COLUMNS, INSURER_COLUMNS, compare, missing_columns
from make_data import make

st.set_page_config(page_title="Member list checker (simulated)", layout="wide")
st.title("Member list checker")
st.write("Compares an employer's staff list with the insurer's list and shows what to fix.")
st.warning("The sample data is SIMULATED. Please do not upload real personal data to this demo.")


def read(file):
    if file.name.lower().endswith(".csv"):
        return pd.read_csv(file)
    return pd.read_excel(file)


side = st.sidebar
hr_file = side.file_uploader("HR list", type=["xlsx", "csv"])
insurer_file = side.file_uploader("Insurer list", type=["xlsx", "csv"])
premium = side.number_input("Annual premium per employee, Rs (assumed)", 1000, 100000, 9000)
balance = side.number_input("CD balance, Rs (assumed)", 0, 10000000, 25000)
policy_start = side.date_input("Policy starts", date(2026, 4, 1))
policy_end = side.date_input("Policy ends", date(2027, 3, 31))

if policy_end <= policy_start:
    st.error("The policy must end after it starts.")
    st.stop()

if hr_file and insurer_file:
    hr, insurer = read(hr_file), read(insurer_file)
elif hr_file or insurer_file:
    st.info("Please upload both lists.")
    st.stop()
else:
    hr, insurer, _ = make()
    st.caption("Showing the built-in sample. Upload two files to check your own test data.")

for label, df, needed in [("HR list", hr, HR_COLUMNS), ("Insurer list", insurer, INSURER_COLUMNS)]:
    missing = missing_columns(df, needed)
    if missing:
        st.error(f"{label} is missing these columns: {', '.join(missing)}")
        st.stop()

result = compare(hr, insurer, premium, policy_start, policy_end, date.today())
additions = -result.loc[result["premium_effect"] < 0, "premium_effect"].sum()
refunds = result.loc[result["premium_effect"] > 0, "premium_effect"].sum()
after_additions = balance - additions

a, b, c, d = st.columns(4)
a.metric("Problems found", len(result))
b.metric("Premium for additions", f"Rs {additions:,.0f}")
c.metric("Possible refunds", f"Rs {refunds:,.0f}")
d.metric("CD balance after additions", f"Rs {after_additions:,.0f}")

if after_additions < 0:
    st.error(f"The CD balance is short by Rs {-after_additions:,.0f}. "
             "Ask the employer to top it up before sending the additions.")

if result.empty:
    st.success("The two lists match.")
    st.stop()

st.subheader("Problems by type")
st.bar_chart(result["problem"].value_counts())

st.subheader("What to fix")
choice = st.selectbox("Show", ["All"] + sorted(result["problem"].unique()))
view = result if choice == "All" else result[result["problem"] == choice]
st.dataframe(view, hide_index=True)
st.download_button("Download this list (CSV)", view.to_csv(index=False).encode("utf-8"),
                   "problems.csv", "text/csv")
st.caption("Refunds depend on the policy and are often refused if the person has claimed. "
           "Amounts leave out tax.")
