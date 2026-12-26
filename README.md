# Member list checker (simulated data)

A small app that compares an employer's staff list with an insurer's member list,
and shows who to add, remove or correct in a group health policy.
**All sample data is simulated. No real people, companies or insurers.**

## Run it

1. Install Python 3.10 or newer.
2. Install the packages: `pip install -r requirements.txt`
3. Start the app: `streamlit run app.py`
4. Run the tests: `python test_checks.py`

## What it finds

| Problem | What to do |
|---|---|
| Active but not insured | Send an addition request |
| Left but still insured | Send a deletion request |
| Date of birth differs (also spots a swapped day and month) | Send a correction request |
| Name differs | Send a correction request |
| Date of birth missing or unlikely | Ask HR to confirm |
| Duplicate on either list | Remove the extra entry |
| Insured but not on HR list | Ask HR to confirm |

It also works out the pro rata premium for additions, and warns if the CD balance is too low.

## Files

- `make_data.py`: makes two sample lists and plants the problems
- `checks.py`: the rules
- `app.py`: the Streamlit page
- `test_checks.py`: checks the rules against 30 sets of sample data
- `data/`: two sample Excel files to try in the app

## Limits

- It matches people by employee ID only. A wrong ID shows up as two separate problems.
- It covers employees, not their family members.
- One premium is used for everyone. Real premiums often depend on age and cover.
- Refunds depend on the policy, and are often refused if the person has claimed.
- Finding planted problems does not show accuracy on real lists.

## Credits

Starter code written with AI help. My changes: (list them here)
