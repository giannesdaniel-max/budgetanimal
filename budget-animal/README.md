# Budget Animal

Budget Animal is a spending log for nights out, plus the ordinary stuff that still hits the same month. It only uses euros. I wanted something I could tap on a phone without opening a spreadsheet, so drinks starts selected and a chip price is one tap. Anything else is two taps: category, then amount. A note is optional. Leaving it blank does not block the save.

There are two looks: light is Peach & Pistachio, dark is Grape Soda. You can set a night limit and a month limit, and each category is either a night out or daily spending.

## Setup

Python 3.10 or newer. 3.12 is the version this was tried on.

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

Phone preview, through the Flet app. The phone and the computer need to be on the same Wi-Fi.

Install the Flet app from the App Store or Google Play, then:

```bash
flet run --ios
```

or:

```bash
flet run --android
```

A QR code is printed in the terminal. On iPhone, scan it with the Camera app. On Android, scan it with the Camera app or a QR scanner. Open the link in the Flet app. The screen updates when you save a file in this project.

The phone preview still runs Python on the computer. The expense file stays on the computer.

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

The shortcut already points at `assets\budget_animal.ico`, so a pull that replaces that file is enough for the next launch. Restart Budget Animal so the window icon reloads. Run the installer again if the folder moved, or if Windows still shows a cached Taskbar icon. The virtual environment has to exist first, because the shortcut starts `pythonw.exe` from `.venv`.

## Tests

From `budget-animal/`, with the virtual environment active:

```bash
pytest
```

On Windows PowerShell, from `budget-animal/` with the virtual environment active:

```powershell
pytest
```

To try CSV import on Windows:

1. Run `flet run`.
2. Open Settings → Export expenses CSV. The file lands in the `exports` folder next to the store, usually under your user profile in `.local\share\budget-animal\exports`.
3. Make a small bank-style file, for example `statement.csv`, with columns `Date;Description;Amount` and a decimal comma such as `13/12/2026;Lidl Athens;12,50`.
4. Open Settings → Import CSV, choose that file, check the guessed columns, preview, then import.
5. Confirm the Lidl row is Daily / Food and does not appear in last-night recap. Mark a row as night only if you want it on the night total.

## Where the money is saved

Expenses go to a JSON file on the computer that runs Python:

`~/.local/share/budget-animal/expenses.json`

Set `XDG_DATA_HOME` to move that directory, or point `BUDGET_ANIMAL_STORE` at an exact file:

```bash
BUDGET_ANIMAL_STORE=/tmp/expenses.json flet run
```

Nothing is sent to a server. Storage goes through `BudgetRepository` in `budget_animal/repository.py`. A later Supabase implementation could replace that class without rewriting the screens. That is a possible next step. It is not in the app today.

Opening an older file rewrites it as version 4. Writes are atomic, keep a `.bak` copy, and recover if the main JSON is damaged. Optional Fernet encryption and an optional PIN live beside the store. A version 1 round is placed on the night that contains its timestamp, using 06:00 only for that migration (02:15 still belongs to the previous evening). New rounds use the date chip. There is no night-end hour on new entries. Built-in nightlife categories (drinks, entry, taxi, and names like shots or club) become Night out. Food, other, and anything else become Daily. You can change the type later.

On POSIX systems the store directory is mode `0700` and the files are `0600`. Windows ignores those modes.

## Layout

```
budget-animal/
  main.py                      # flet run
  assets/
    icon.png                   # 1024 store icon on the dark tile
    logo.png                   # transparent in-app emblem
    logo_spinner.png           # 128px emblem for the loading spinner
    budget_animal.ico          # Windows shortcut icon, converted from icon.png
    icons/                     # PWA / web launcher icons and loading image
    index.html                 # web splash with the spinning logo
    fonts/                     # Nunito
  scripts/
    install_shortcut.ps1       # Start Menu shortcut for the Windows taskbar
    build_icons.py             # store, PWA, and in-app icons from the logo sources
    build_windows_icon.py      # .ico for the shortcut
  budget_animal/
    app.py                     # screens
    spinner.py                 # spinning logo loading indicator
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
    export.py                  # JSON/CSV export
    csv_import.py              # bank-statement CSV import
    csv_rules.py               # keyword rules for imported descriptions
    csv_screens.py             # import and CSV export screens
    money.py                   # rounding, splits, and currency display
    restore.py                 # validated JSON backup restore
    history.py                 # history filters, totals, pagination
    months.py                  # month browsing helpers
    privacy.py                 # consent helpers, export, restore, and erasure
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
    TERMS_OF_USE.md
    SUPPORT.md
    DATA_PROCESSING_RECORD.md
    DISTRIBUTION_GUIDE.md
    APP_STORE_CHECKLIST.md
    PLAY_STORE_CHECKLIST.md
  tests/
```

Chip amounts are €5, €8, €10, €15, €20, plus any whole-euro amounts you used recently. The screens follow English or Ελληνικά. Nunito is bundled in `assets/fonts`.

## Screens

The bottom bar has Home, Plans, Categories, History, and Settings.

Home is the month you are looking at: Prev and Next move between months, the total of every category, a comparison with the month before, the month limit (OK color, warning from 80%, over color when it is passed), a breakdown, and category caps when a category has its own monthly limit. Recurring expenses such as rent can be logged with one tap. The tiles log a round. A date chip sits on the entry. Before noon, a night-out category defaults to last night. From noon, it defaults to tonight. A daily category defaults to today. One tap flips that pair. Other date picks a calendar day. Next to the amount field, ÷2, ÷3, and ÷4 split a bill. Logging stays one or two taps.

Every expense counts toward the month. Only Night out expenses count toward a night, the night limit, the last-night recap, and the share card. A supermarket run never shows up there.

Home also shows month pace against a straight line through the month limit, and a daily allowance for the days left.

Plans: the night limit is night-out only. The month limit is everything. Tonight's plan replaces the night limit for that night.

Categories: each one is Night out or Daily, chosen when you create or edit it. Deleting a category that already has rounds archives it. History still shows archived categories.

History has live search, night/daily chips, a month filter, a total for the current filter, Load more when the list is long, and a five-second undo after a save or a delete. Typing in search keeps the cursor in the search box.

Settings: language, appearance (Light or Dark), limits, PIN lock, encryption at rest, notifications, counters consent with a UTC timestamp, JSON/CSV export (the confirmation names the folder), expenses CSV export, bank-statement CSV import, JSON backup restore, recurring expenses, typed delete-all, the privacy policy, terms, support, and the app version. Restore refuses a damaged file and leaves the current log alone. CSV export uses UTF-8 with a BOM so Greek text opens in Windows Excel. Import reads comma, semicolon, tab, or pipe files, including decimal commas, maps date / description / amount / optional category, previews rows, skips duplicates, and can assign a category from a description keyword. Imported daily rows never count as night spending unless you mark that row. The appearance choice is saved next to the language choice and survives restart. Delete-all also removes that preferences file and the import rules.

## Counters

Counters are off until you turn them on. The consent screen says a count can be health-related, that it stays on this device, and that you can turn it off and delete it. Turning off asks whether to delete the tallies. A counter is a tally you named. One tap adds one for the night on the date chip. There are no streaks and no rewards.

## Last night

Home has Last night recap. It shows night-out spending as percentages, the night limit, counters if they are on, and one comment. The English and Greek lines talk about the budget. They do not suggest drinking or smoking more.

Share card builds a 1080×1920 PNG in the current light or dark palette: date, a title from the category mix, percentages, the comment, and the app name. Amounts are never on the card. Counters appear on it only if you tick Include counters at share time.

On a built iOS or Android app, Share opens the system share sheet. On web and desktop, the app saves `cards/<date>.png` beside the JSON store and shows that path.

## Morning reminder

When a night gets its first night-out expense, or when the chip says Tonight, a built phone app schedules a local notification for noon the next day. Tapping it opens entry with Last night selected when the payload `budget-animal:last-night` is delivered. This needs a built APK or IPA. `flet run`, `flet run --web`, and desktop do not schedule it. The call is skipped and the rest of the app still works. To try it, `flet build apk` or `flet build ipa`, install that build, log a night-out round, and wait until noon the next day. Android may deliver the inexact alarm a few minutes late.

## Docs and checks

Privacy, terms, and support are in `docs/`. Settings can open the same files offline.

GitHub Actions runs `pytest` and `pip-audit` for `budget-animal/`. Dependabot watches that requirements file.
