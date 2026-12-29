# Launch notes

This is the current state of Budget Animal before a public web or store release. It is a working list, not a marketing page.

## Already in the app

- Local JSON store with atomic writes, a `.bak` copy, and recovery from a damaged file
- Optional PIN and optional Fernet encryption
- Export, restore, counters consent, and typed delete-all
- Privacy policy, terms, and support text inside Settings
- Share cards that refuse money amounts
- Tests for amounts, limits, and store migrations

## What this launch pass changed

- A hosted `flet run --web` session no longer shares one `expenses.json` across browsers. Each browser keeps a device id and gets its own directory under the data root.
- Restore refuses files larger than 2 MB and backups with too many rows. On web, restore only accepts a picked file, not a typed server path.
- Delete-all also removes exports, share cards, the crash log, and the cloud session file.
- Record ids, PIN iteration counts, counter totals, and store file size are bounded.
- Uncaught errors write a local crash log with amounts, PINs, and similar values stripped. Nothing is sent to a crash service.
- Optional Supabase sync is behind `BUDGET_ANIMAL_CLOUD`. It stays off unless that flag and the project URL plus publishable/anon key are set. The SQL in `docs/supabase/schema.sql` turns on row level security so a signed-in user can only read and write their own row.

## Still needed before real users

- Host the privacy policy, terms, and support pages at public HTTPS URLs. Markdown and simple HTML copies are in `docs/`.
- If the web app is hosted, the Python process stores each browser's file on the server until that person signs in to cloud sync. Say that in the hosted privacy notice.
- Create or restore a Supabase project, run the schema SQL, turn on email auth, and set the environment variables. Do not put keys in git.
- Decide how the Flet web app is hosted (HTTPS, process manager, backups of the server disk).
- Android and iOS still need signing keys, store listings, and a closed Play test if the Play account requires one.
- CI currently fails `pip-audit` because of a known finding on `pillow==13.0.0`. Leave that pin until Pillow 13.1.0 or newer exists.
- Encryption that falls back to a key file beside the store is weaker than the OS keyring. Prefer the keyring on desktop.
- Cloud sync is last-write-wins for the whole document. Two devices editing at once can overwrite each other.

## Owner setup for optional cloud sync

1. Create a Supabase project, or restore the paused one, in an EU region if the users are in the EU.
2. Open the SQL editor and run `docs/supabase/schema.sql`.
3. In Authentication, keep email sign-in on. Decide whether new accounts must confirm email.
4. Copy the project URL and the publishable key (or the legacy anon key). Never copy the service-role key into the app.
5. Set these on the machine that runs the app:

```bash
BUDGET_ANIMAL_CLOUD=1
SUPABASE_URL=https://YOUR-PROJECT.supabase.co
SUPABASE_ANON_KEY=your-publishable-or-anon-key
```

6. Restart Budget Animal. Settings shows Cloud sync only when the flag is on.

## Test on Windows after git pull

From the repository root, in PowerShell:

```powershell
cd budget-animal
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest
flet run
```

Then check:

- Log an expense, close the app, open it again, and confirm the amount is still there.
- Settings → Export my data, then Restore from backup.
- Settings → Delete all data, type `DELETE`, and confirm the log is empty.
- Optional: `flet run --web`, open two browser profiles or a private window, log different expenses, and confirm they do not mix.
- Share a last-night card and confirm it has percentages and no euro amounts.

Cloud sync is optional. Leave `BUDGET_ANIMAL_CLOUD` unset for the local Windows app.
