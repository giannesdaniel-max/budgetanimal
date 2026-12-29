# Budget Animal

Budget Animal is a spending log for nights out and everyday costs. Amounts are in euros. There is no account and no server. The screens are in English and Greek.

The app lives in [`budget-animal/`](budget-animal/). Setup, tests, and the data-file location are in [`budget-animal/README.md`](budget-animal/README.md).

## What it does

Home shows the month total, a comparison with the month before, optional limits, and a short way to log an expense. Drinks starts selected, so a chip price is one tap. Other categories take a category tap, then an amount. A note is optional.

Plans holds a night limit (night-out categories only) and a month limit (everything). Categories can be marked Night out or Daily. History can be searched and filtered. Settings holds language, light or dark appearance, PIN, encryption, export, restore, and delete-all.

Light is Peach & Pistachio. Dark is Grape Soda.

Last night recap can build a share card. The card shows percentages and a comment. It never shows euro amounts.

## Screenshots

Home, light:

![Home screen in the light Peach and Pistachio theme](budget-animal/docs/screenshots/home-light.png)

Home, dark:

![Home screen in the dark Grape Soda theme](budget-animal/docs/screenshots/home-dark.png)

History:

![History list with search and filters](budget-animal/docs/screenshots/history-light.png)

Share card (no amounts):

![Share card with category percentages and no euro amounts](budget-animal/docs/screenshots/share-card.png)

## Run it

Python 3.10 or newer. The app was tried on 3.12.

macOS or Linux:

```bash
cd budget-animal
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
flet run
```

Windows PowerShell:

```powershell
cd budget-animal
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
flet run
```

`flet run --web` opens the same app in a browser. The longer Windows notes, including a taskbar shortcut, are in the Budget Animal README.

## Privacy

The expense file stays on the computer or phone that runs the app. Nothing is uploaded. Optional PIN and optional encryption stay on that device too.

Share cards never show amounts, `€`, or `EUR`. The in-app recap still shows the night total, because that screen stays on the device.

## Repository layout

```
budget-animal/     the app, tests, screenshots, and docs
.github/           pytest + pip-audit workflow, and Dependabot
.gitignore         keeps local stores, keys, PIN files, cards, and .env files out of git
LICENSE            MIT
```

Local expense files, backups, cards, and secrets are gitignored. They should stay on the machine that ran the app.
