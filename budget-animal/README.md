# Budget Animal

A nightlife spending log for people who would rather be on the dance floor than in a spreadsheet. Euro only. The app has light (Peach & Pistachio) and dark (Grape Soda) themes, quick expense entry, night and month limits, and categories you can mark as a night out or as daily spending.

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

## Pin to Windows Taskbar

From the repository root (the folder that contains `budget-animal`), in Windows PowerShell:

```powershell
cd budget-animal
powershell -ExecutionPolicy Bypass -File .\scripts\install_shortcut.ps1
```

The installer writes a Start Menu shortcut named Budget Animal. It launches `.venv\Scripts\pythonw.exe` on `main.py`, so no console window appears. Then open Start, search `Budget Animal`, right-click the result, and choose **Pin to taskbar**.

Add `-Desktop` if you also want a Desktop shortcut. The installer script is ASCII so Windows PowerShell 5.1 can parse it.

Later updates, from the repository root:

```powershell
git pull
```

Run the installer again after a pull if the shortcut should pick up a moved folder or a refreshed icon.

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

Opening an older file rewrites it as version 4. Writes are atomic, keep a `.bak` copy, and recover if the main JSON is damaged. Optional Fernet encryption and an optional PIN live beside the store. A version 1 round is placed on the night that contains its timestamp, using 06:00 only for that migration (02:15 still belongs to the previous evening). New rounds use the date chip instead of an end hour. Built-in nightlife categories (drinks, entry, taxi, and names like shots or club) become Night out. Food, other, and anything else become Daily. You can change the type later.

## Layout

```
budget-animal/
  main.py                      # flet run
  assets/
    icon.png                   # existing master icon
    budget_animal.ico          # Windows shortcut icon, converted from icon.png
  scripts/
    install_shortcut.ps1       # Start Menu shortcut for the Windows taskbar
  budget_animal/
    app.py                     # screens
    windows_launch.py          # Windows taskbar identity for the shortcut
    theme.py                   # light and dark palettes
    prefs.py                   # language and theme choice
    models.py                  # euros as cents, categories, counters
    kinds.py                   # night versus daily, date chip
    ledger.py                  # log, limits, counters
    repository.py              # storage port and JSON file
    storage.py                 # atomic writes and POSIX modes
    crypto.py                  # optional Fernet encryption
    pin.py                     # optional PIN lock
    pacing.py                  # month pace and daily allowance
    export.py                  # GDPR JSON/CSV export
    privacy.py                 # consent helpers and erasure
    i18n.py                    # English and Greek screens
    limits.py                  # 80% and over
    recap.py                   # last-night recap
    comments.py                # English and Greek lines
    card.py                    # 9:16 share card
    reminders.py               # noon-after reminder
    display.py                 # night headings
    paths.py                   # where the file lives
  docs/
    PRIVACY_POLICY.md
    DATA_PROCESSING_RECORD.md
  tests/
```

Chip amounts are €5, €8, €10, €15, €20, plus the last amounts you used. The screens follow English or Ελληνικά. Nunito is bundled in `assets/fonts`.

The bottom bar has Home, Plans, Categories, History, and Settings. Home is this month: the total of every category, the month limit (green, orange from 80%, red when it is passed), a breakdown, and the tiles you tap to log a round. A date chip sits on the entry. Before noon, a night-out category defaults to last night. From noon, it defaults to tonight. A daily category defaults to today. One tap flips that pair. Other date picks a calendar day. Logging stays one or two taps.

Every expense counts toward the month. Only Night out expenses count toward a night, the night limit, the last-night recap, and the share card. A supermarket run never shows up there.

Plans: the night limit is night-out only. The month limit is everything. Tonight's plan replaces the night limit for that night.

Categories: each one is Night out (moon) or Daily (sun), chosen when you create or edit it. Deleting a category that already has rounds archives it.

Settings: language, appearance (Light or Dark), limits, PIN lock, encryption at rest, notifications, counters consent with a UTC timestamp, JSON/CSV export, typed delete-all, the privacy policy, and the app version. The appearance choice is saved next to the language choice and survives restart. There is no night-end hour.

Home shows month pace against a linear day-of-month budget and a daily allowance for the days left. History has live search, night/daily chips, and a five-second undo. Categories show each share of the month and an optional category limit.

## Counters

Counters are off until you turn them on. The consent screen says a count can be health-related, that it stays on this device, and that you can turn it off and delete it. Turning off asks whether to delete the tallies. A counter is a tally you named (beer, cigarette, whatever). One tap adds one for the night on the date chip. There are no streaks and no rewards.

## Last night

Home has Last night recap. It shows night-out spending as percentages, the night limit, counters if they are on, and one rotating comment. The English and Greek lines roast the shape of the night. They do not suggest drinking or smoking more.

Share card builds a 1080×1920 PNG in the current light or dark palette: date, a title from the category mix, percentages, the comment, and the app name. Amounts are never on the card. Counters appear on it only if you tick Include counters at share time.

On a built iOS or Android app, Share opens the system share sheet (`ft.Share.share_files` with the PNG path). On web and desktop, path sharing is not available: the browser's share gesture is gone by the time Python runs, and the file lives next to the data file. The app saves `cards/<date>.png` beside the JSON store and shows that path. A web download of the bytes is not relied on.

## Morning reminder

When a night gets its first night-out expense, or when the chip says Tonight, a built phone app schedules a local notification for noon the next day (`flet-notifications`). Tapping it opens entry with Last night selected when the payload `budget-animal:last-night` is delivered. This needs a built APK or IPA. `flet run`, `flet run --web`, and desktop do not schedule it; the call is skipped and the rest of the app still works. To try it, `flet build apk` or `flet build ipa`, install that build, log a night-out round, and wait until noon the next day (Android may deliver the inexact alarm a few minutes late).

## Checks

GitHub Actions runs `pytest` and `pip-audit` for `budget-animal/`. Dependabot watches that requirements file.
