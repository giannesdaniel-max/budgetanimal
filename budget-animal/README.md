# Budget Animal

A nightlife spending log for people who would rather be on the dance floor than in a spreadsheet. Euro only. Step 1 is the app shell: a dark neon theme and quick expense entry, saved on this computer.

Drinks stays selected, so a round at a chip price is one tap. Anything else is two: pick a category, then an amount. A note is optional and never blocks the save.

## Setup

Python 3.10 or newer.

```bash
cd budget-animal
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows, activate the virtual environment with `.venv\Scripts\activate`.

## Run

Desktop window:

```bash
flet run
```

Browser:

```bash
flet run --web
```

Phone, through the Flet app. The phone and the computer need to be on the same Wi-Fi.

Install the Flet app from the App Store or Google Play, then:

```bash
flet run --ios
```

or:

```bash
flet run --android
```

A QR code is printed in the terminal. On iPhone, scan it with the Camera app. On Android, scan it with the Camera app or a QR scanner. Open the link in the Flet app. The screen updates when you save a file in this project.

## Tests

```bash
pytest
```

## Where the money is saved

Expenses are written to a JSON file on the computer that runs Python:

`~/.local/share/budget-animal/expenses.json`

Set `XDG_DATA_HOME` to move that directory, or point `BUDGET_ANIMAL_STORE` at an exact file:

```bash
BUDGET_ANIMAL_STORE=/tmp/expenses.json flet run
```

A phone preview still runs Python on the computer, so the file stays on the computer. Nothing is sent to a server. The storage calls go through `ExpenseRepository` in `budget_animal/repository.py`, which a later Supabase implementation can replace without rewriting the screens.

## Layout

```
budget-animal/
  main.py                      # flet run
  budget_animal/
    app.py                     # log and history screens
    theme.py                   # dark neon colors
    models.py                  # euros as cents, categories
    ledger.py                  # log, total, undo
    repository.py              # storage port and JSON file
    display.py                 # day grouping and labels
    paths.py                   # where the file lives
  tests/
```

Categories are drinks, entry/tickets, taxi/transport, food, and other. Chip amounts are €5, €10, €15, €20, €30, and €50. The screen is English for now.
