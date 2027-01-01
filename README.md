# Budget Animal

This repository holds Budget Animal, a small spending log in `budget-animal/`.

Budget Animal is a local euro log for nights out and everyday spending. The default app has no account and no server. Optional cloud sync stays off unless it is configured. The screens are in English and Greek. Setup, tests, and where the data file lives are written up in [`budget-animal/README.md`](budget-animal/README.md). Launch notes are in [`budget-animal/docs/LAUNCH.md`](budget-animal/docs/LAUNCH.md).

## What is in here

```
budget-animal/     the app, tests, and docs
site/              static landing page, waitlist form, privacy policy, and terms
marketing/         local Instagram pictures and Reel mockups
.github/           pytest + pip-audit workflow, Pages deploy, and Dependabot for the requirements file
.gitignore         keeps local stores, keys, PIN files, cards, and .env files out of git
LICENSE            MIT
```

## Quick start

Python 3.10 or newer. The app was tried on 3.12.

```bash
cd budget-animal
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
flet run
```

On Windows PowerShell, use `py -3.12 -m venv .venv` and `.venv\Scripts\Activate.ps1` instead of the Unix activate line. The Budget Animal README has the full Windows steps, including the taskbar shortcut.

## Notes for anyone reading the code

The local JSON store, the night-versus-daily split, and the privacy bits are the parts worth opening first: optional PIN, optional encryption, export, restore, and typed delete-all. Those live under `budget-animal/budget_animal/`. The privacy policy and the short GDPR processing record are in `budget-animal/docs/`. The public landing page, waitlist, and store privacy URL are in `site/`. Setup for GitHub Pages and Formspree is in [`site/SETUP.md`](site/SETUP.md).

Local expense files, backups, cards, and secrets are gitignored. They should stay on the machine that ran the app.

Instagram slides and Reel mockups are made from [`marketing/`](marketing/README.md). That folder is separate from the app.
