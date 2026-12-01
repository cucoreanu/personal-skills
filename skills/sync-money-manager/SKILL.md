---
name: sync-money-manager
description: >-
  Reconcile MAIB card statements with the Realbyte Money Manager app on the
  user's phone and add missing entries only after approval. Use when the user
  wants to sync, compare, or import extrase de cont, MAIB PDFs, or card
  statements into Money Manager or the phone expense app.
---

# Sync Money Manager

Compare MAIB statements with the Money Manager books and add only the missing rows, after the user approves the list. Write nothing before that approval.

## Inputs

Every run needs three things. The URL and the password change; do not reuse them from an old chat, this skill, or notes.

1. One or more MAIB statement PDFs. The user says which card each file is (salary, cashback, online, and so on).
2. The app base URL (the phone's address).
3. The app password.

If any input is missing, ask before opening a PDF or the app. Never write the password into a file, a note, a comment, or the report.

## Parse the statements

Run `scripts/parse_maib.py` from this skill. Install `pypdf` into a temporary venv when the script says it is missing. Do not install it into the system Python.

```bash
python scripts/parse_maib.py \
  --label "Visa Gold" "/path/visa gold.pdf" \
  --label "Main" "/path/main card.pdf"
```

The script prints one JSON document. `reconciled` must be true for every account. If it is not, stop and show `problems`. A partial parse is not a basis for a diff.

`internal: true` means the line is a transfer between the statements passed in this run. Two masks on one PDF are the same account.

Field meanings, the Money Manager API, and the space-encoding bug are in [reference.md](reference.md).

## Read the books

Open the base URL with `ardia browse`. The app is on the phone's LAN and behind a password; `WebFetch` only sees the login shell. If Ardia cannot be reached, say so.

Fill the password field and submit Login. If the books are already on screen, skip login.

The app keeps spending on one account, named Card. Read its id and the category ids from `GET /moneyBook/getInitData` on each run. That payload is a JavaScript object, not JSON. The month starts on `multiBooks[].baseDate` (the day of the month, not a full date).

Load transactions with `GET /moneyBook/getDataByPeriod` for the whole statement window, not the month shown on screen. Rows dated before `baseDate` sit in the previous app month. Leave existing dates where the user put them.

## Match

Do this before proposing anything.

- Skip every line with `internal: true`. Those are top-ups between the user's own cards.
- A negative amount already in the app is a reimbursement: the user paid for someone else and was paid back. Leave it. Do not delete it, and do not add a new line to restore the bank's gross amount.
- Match a bank line to an app row when the amounts are within 1.00 and the dates are within 5 days. The user rounds to the leu and often enters the salary-day batch on the app's month-start day, so lines from the statement's first date through that day may match rows dated on that day.
- One app row may be the sum of several bank lines, and the reverse. A same-day sum can match under a different label.
- An external `a2a`, `transfer`, `p2p`, or `mia` line is often already booked under the user's own name (rent, mortgage, a subscription). Match it before calling it missing.
- A matched line, including a rounded one, is not a correction. Do not edit it unless the user asks.

## Report, then stop

Write the report in the user's language. Then stop. Do not create, edit, or delete rows in this step.

Include:

- The statement period, each card's closing balance, and what is still processing.
- Lines that already match, in a short table. State a date shift or a rounding difference only when it is larger than 1.00 or the dates differ.
- Money that came back from the user's other accounts (an incoming `a2a` that names an account outside this run). This is context, not a row to add.
- The proposed adds, one row per line: date, signed amount, description, card label, and the category name you would use.

The default proposal is every unmatched `merchant`, `cash`, `fee`, outgoing external `p2p` / `mia` / `transfer` / `a2a`, every `pending` line, and incoming money that is not a return from the user's own account (salary if missing, cashback, incoming P2P, incoming MIA).

Map a merchant to an existing expense category when the name is obvious (groceries, eating out, transport, services, health). Anything unclear goes to Other. Say which rows landed on Other.

## After approval

"Add what's missing" means the default proposal. A narrower reply means only that subset. Still skip internal transfers and still leave reimbursement rows alone.

`POST /moneyBook/create` for each approved row. Encode the body with `encodeURIComponent`. Put the card label in `mbDetailContent`. For a pending line, append ` · în procesare`. Use the statement date and the exact amount, not a rounded one.

Then fetch the same period again. The new rows must match the approved list as a multiset of date, amount, content, and detail. If a name contains a literal `+`, delete only that new id (`POST /moneyBook/delete`, `ids` prefixed with `:`) and recreate it. Never delete a row this run did not create.

Tell the user the counts and sums added, which dates fall before `baseDate` and so show in the previous app month, and that the phone app needs a refresh.
