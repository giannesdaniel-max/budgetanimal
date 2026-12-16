# Budget Animal

A nightlife spending log for people who would rather be on the dance floor than in a spreadsheet. Euro only. The app has a dark neon theme, quick expense entry, night and month limits, categories you can edit, and a night that runs until a time you choose (default 06:00, so a 02:00 drink still counts toward the previous evening).

Drinks stays selected, so a round at a chip price is one tap. Anything else is two: pick a category, then an amount. A note is optional and never blocks the save.

## Setup

Python 3.10 or newer. 3.12 is what this was tried on.

macOS or Linux:

```bash
cd budget-animal
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows PowerShell:

```powershell
cd budget-animal
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell refuses to run the activate script, allow it for this window only and try again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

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

A phone preview still runs Python on the computer, so the file stays on the computer. Nothing is sent to a server. The storage calls go through `BudgetRepository` in `budget_animal/repository.py`, which a later Supabase implementation can replace without rewriting the screens.

Opening an older file (version 1, from step 1) rewrites it as version 2. The original five categories are kept, and each round is placed on the night that contains its timestamp, using a 06:00 end.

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
    limits.py                  # 80% and over
    display.py                 # night headings
    paths.py                   # where the file lives
  tests/
```

Chip amounts are €5, €10, €15, €20, €30, and €50. The screen is English for now.

The bottom bar has Home, Plans, Categories, History, and Settings. Home is this month: the total, the month limit (green, orange from 80%, red when it is passed), a breakdown by category, and the tiles you tap to log a round. Plans holds the night limit, the month limit, and tonight's plan. Categories is where you rename, recolor, reorder, and archive them. Settings keeps the hour a night ends. Deleting a category that already has rounds archives it. History can edit a round and move it to another night, including a past one.
