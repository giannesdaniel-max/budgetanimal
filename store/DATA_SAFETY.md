# Play Console Data safety draft

This draft follows the Budget Animal code on `main` as of this kit: local JSON store, optional PIN, optional Fernet encryption, export/restore, local notifications on a built phone app, and a share card. It is a paste aid, not a legal opinion. Re-read it if later work adds a server, accounts, analytics, or cloud sync.

Google’s Data safety form treats **collection** as transmitting data off the device. Data that stays on the phone does not have to be declared as collected. The form still has to be completed, and a privacy policy URL is required.

Closed testing needs this form. Internal testing alone does not.

## Overview answers

| Question | Draft answer | Why |
| --- | --- | --- |
| Does your app collect or share any of the required user data types? | **No** | App Python code writes a local file. There is no account, analytics SDK, ads SDK, or crash reporter in `budget-animal/`. |
| Is all of the user data collected by your app encrypted in transit? | Not applicable if you answered No above. | The encryption-in-transit question is about data the app collects and sends off device. |
| Do you provide a way for users to request that their data is deleted? | **Yes** | Settings → Delete all data, then type `DELETE` or `ΔΙΑΓΡΑΦΗ`. This removes the store, backup, UI preferences, PIN hash, and encryption key. |
| Account creation | No accounts | There is no sign-in. |
| Independent security review | No | None has been done. |
| Families policy badge | No | Target audience is 18+. |

If Play Console still asks for data types after a No, stop and re-check the built AAB. Do not invent collected types.

## What the code actually stores on the device

These stay on the device unless the person exports or shares them:

- Euro amounts as integer cents, category names, optional notes, dates
- Night and month limits, optional per-category month limits, tonight’s plan
- Language and theme
- Optional counter tallies, only after a clear yes, plus the UTC consent time
- Optional PIN hash (PBKDF2-SHA256, 600,000 iterations)
- Optional Fernet key, in the OS keyring when a backend exists, otherwise a local key file
- A `.bak` copy of the last good store
- JSON/CSV exports and share-card PNGs when the person asks for them

On POSIX systems the store directory is mode `0700` and files are `0600`. Android app-private storage is the phone equivalent; this kit did not inspect a built APK’s filesystem.

Encryption at rest is **off by default**. Turning it on encrypts the store with Fernet. That is local encryption, not a Play “encrypted in transit” claim.

## Network, permissions, and SDKs

App Python files under `budget-animal/budget_animal/` do not import an HTTP client and do not open sockets. `flet run --web` is a developer preview: the browser talks to the computer that runs Python. That preview is not the Play build.

Flet’s Android packaging docs say the default manifest includes `android.permission.INTERNET=true` unless you turn it off. `budget-animal/pyproject.toml` currently leaves permissions at the template default. **Uncertain:** whether the first `flet build aab` output still declares INTERNET, POST_NOTIFICATIONS, or other plugin permissions. After the AAB exists, open Play Console’s App bundle explorer, or the merged manifest, and list every permission before you submit the form.

`flet-notifications` schedules a local noon reminder on a built Android or iOS app. Web and desktop skip that call. Local notifications are not data collection.

`cryptography`, `keyring`, and `pillow` are used on device. Pillow draws the share card. None of these packages is configured here as a telemetry SDK.

**Uncertain:** Flutter / Flet runtime behavior on a release Android build. This kit did not capture network traffic from an installed AAB. If a release build sends diagnostics, device IDs, or any user content off the phone, the Data safety answers above are wrong and must be updated.

## Sharing the person starts

| Action | What leaves the app | Data safety note |
| --- | --- | --- |
| Share card | A PNG with date, title, percentages, comment, optional counts. No euro amounts. | User-initiated share to another app. Google’s form says a transfer the user starts, and reasonably expects, is not “sharing” in the Data safety sense. The card still leaves Budget Animal. |
| Export JSON/CSV | A file the person can copy or send | Same user-initiated path. The export **does** contain amounts and notes. |
| Restore | Reads a JSON file the person picks | Local file read. |
| System backup | **Uncertain.** Android backup rules were not inspected in a built AAB. | If `allowBackup` is true, Android may copy app files to the user’s Google backup. Check the merged manifest. |

## Health and financial data

The log is personal spending. Optional counts can be drinks or cigarettes. GDPR notes in the privacy draft treat those counts as potentially health-related. Because the Play definition of collection is off-device transfer, the draft answer is still “no data collected,” **if** the AAB check confirms nothing is sent off device.

If you later add cloud sync, declare financial info, notes, and any health-related counts that leave the phone.

## Privacy policy URL

Play needs a public HTTPS page. The in-repo draft is `budget-animal/docs/PRIVACY_POLICY.md`. Settings already shows that text offline. Host the same policy before you submit the form. Do not point Play at a GitHub file URL that can disappear or require login.

The current privacy draft says there is no support mailbox and points to the GitHub issue tracker. Play still wants a contact email on the store listing.

## Uncertain items to check on the first AAB

1. Merged Android permissions, especially INTERNET and notifications.
2. Whether the release runtime makes any network call.
3. `android:allowBackup` and backup rules.
4. Where the encryption key lives on Android if the OS keyring backend is missing.
5. Whether a later PR that adds hosted web, Supabase, or crash logs has landed. If it has, this draft is out of date.
