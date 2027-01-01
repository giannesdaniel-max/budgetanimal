# Release checklist: first Play closed test

Plan: closed testing in February 2027, public launch in March 2027 if the test and review go through.

This checklist is for a **personal** Play Console account created after 13 November 2023. Those accounts must run a closed test with **at least 12 testers opted in continuously for 14 days** before they can apply for production access. Internal testers do not count. Open testing stays locked until production access is granted.

Do not merge this kit to `main` until you have reviewed it. Do not commit a keystore or passwords.

Official pages to keep open:

- [App testing requirements](https://support.google.com/googleplay/android-developer/answer/14151465)
- [Set up a closed test](https://support.google.com/googleplay/android-developer/answer/9845334)
- [Flet Android packaging](https://flet.dev/docs/publish/android/)

## 0. Before you build

- [ ] Play Console account exists, identity checks are done, and the one-time registration fee is paid.
- [ ] Decide the default listing language: **English**.
- [ ] Host the privacy policy, terms, and support text at public HTTPS URLs.
- [ ] Pick a contact email you read.
- [ ] Confirm `budget-animal/pyproject.toml` still has package id `com.budgetanimal.app`. The package id cannot change after the first upload.
- [ ] Read `store/DATA_SAFETY.md` and `store/CONTENT_RATING.md`. Recheck them against the AAB you actually build.

## 1. Machine setup

`flet build aab` can run on Windows, macOS, or Linux. The first run can install JDK 21 and the Android SDK if they are missing.

From the repository root:

```bash
cd budget-animal
python -m venv .venv
```

Windows PowerShell:

```powershell
cd budget-animal
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

macOS or Linux:

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

- [ ] `python -c "import flet; print(flet.__version__)"` prints a version. This repo pins Flet 1.1.4.
- [ ] `pytest` passes in `budget-animal/`.

## 2. Create an upload keystore

Create this once. Keep the file and passwords out of git, chat, and screenshots.

macOS or Linux:

```bash
keytool -genkey -v -keystore "$HOME/upload-keystore.jks" -keyalg RSA -keysize 2048 -validity 10000 -alias upload
```

Windows PowerShell:

```powershell
keytool -genkey -v -keystore "$env:USERPROFILE\upload-keystore.jks" -storetype JKS -keyalg RSA -keysize 2048 -validity 10000 -alias upload
```

`keytool` comes with the JDK. If the command is missing, use the Java `bin` folder from Android Studio or from the JDK Flet installed.

- [ ] Keystore is outside the repository.
- [ ] Passwords are stored in a password manager, not in `pyproject.toml`.
- [ ] You can restore the keystore if this computer dies. Play App Signing still needs the upload key for later updates.

Optional `pyproject.toml` paths, still with passwords only in the environment:

```toml
[tool.flet.android.signing]
key_alias = "upload"
key_store = "/absolute/path/to/upload-keystore.jks"
```

On Windows, use a path with a placeholder user folder, for example `C:\Users\<username>\upload-keystore.jks`, or pass the path on the command line.

## 3. Build the signed AAB

From `budget-animal/`, with the virtual environment active.

macOS or Linux:

```bash
export FLET_ANDROID_SIGNING_KEY_STORE="$HOME/upload-keystore.jks"
export FLET_ANDROID_SIGNING_KEY_ALIAS="upload"
export FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD="your-store-password"
export FLET_ANDROID_SIGNING_KEY_PASSWORD="your-key-password"
flet build aab
```

Windows PowerShell:

```powershell
$env:FLET_ANDROID_SIGNING_KEY_STORE = "$env:USERPROFILE\upload-keystore.jks"
$env:FLET_ANDROID_SIGNING_KEY_ALIAS = "upload"
$env:FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD = "your-store-password"
$env:FLET_ANDROID_SIGNING_KEY_PASSWORD = "your-key-password"
flet build aab
```

If the key password and store password are the same, Flet can reuse one of them. Passing both is clearer.

Equivalent flags:

```bash
flet build aab --android-signing-key-store /absolute/path/to/upload-keystore.jks --android-signing-key-alias upload --android-signing-key-store-password your-store-password --android-signing-key-password your-key-password
```

A debug-signed bundle cannot be uploaded to Play.

- [ ] Build finished without error.
- [ ] Find the `.aab` under the Flet build output folder. Typical location is `budget-animal/build/` — confirm on your machine.
- [ ] `target_sdk_version` in `pyproject.toml` is 35. Leave it unless Play’s current target requirement is higher when you build.
- [ ] After the build, list merged permissions and fill any gap in `DATA_SAFETY.md`.

Sideload check, optional but useful:

```bash
flet build apk
```

Install that APK on a phone, log a night-out round, and confirm the noon reminder the next day. The web preview cannot schedule that reminder.

## 4. Create the app and finish store setup

In Play Console:

1. Create app → Budget Animal → App → Free.
2. Accept the declarations Play asks for.
3. Dashboard: complete the setup tasks.

Store listing, default language English:

- [ ] App name, short description, full description from `store/listing/en.md`
- [ ] Hi-res icon `budget-animal/assets/icon_play_512.png`
- [ ] Feature graphic `store/graphics/feature_graphic_1024x500.png`
- [ ] Phone screenshots from `store/screenshots/en/` (recommended order is in the English listing file)
- [ ] Optional Greek translation from `store/listing/el.md`

App content:

- [ ] Privacy policy URL
- [ ] Ads: No
- [ ] App access: all features available without login
- [ ] Content rating questionnaire from `store/CONTENT_RATING.md`
- [ ] Target audience: 18 and over
- [ ] Data safety form from `store/DATA_SAFETY.md`
- [ ] News, COVID, government, financial features: answer from the real app. This is a personal spending log, not a bank, broker, or lender. If Play asks whether the app provides financial services, read the current question text. Do not claim banking features the app does not have.

## 5. Optional internal test

Internal testing is optional and faster. Use it to install the first AAB on your own phone.

- [ ] Test and release → Testing → Internal testing → Create new release
- [ ] Upload the AAB, add the English release notes, roll out
- [ ] Add your own Google account as an internal tester
- [ ] Install from the internal opt-in link and walk through onboarding, logging, recap, share, PIN, export, delete-all

A person who joins the internal test cannot join the closed test until they opt out of internal testing. Keep the 12 closed testers off the internal list.

## 6. Create the closed track and invite testers

Closed testing needs app setup finished.

1. Test and release → Testing → Closed testing.
2. Open the default closed track, or create a track named something like `closed-feb-2027`.
3. Create a new release, upload the signed AAB, paste the English release notes, save, review, and start rollout to closed testing.
4. Testers tab: choose **Email** or **Google Groups**.

Email list:

- Create a list, paste tester Gmail addresses, save.
- Play Console CSV upload wants one address per line and **no** UTF-8 BOM.

Google Group:

- Create a group at [groups.google.com](https://groups.google.com), for example `budget-animal-testers`.
- Add the group address in the form `budget-animal-testers@googlegroups.com`.
- Only group members can join.

Then:

- [ ] Add a feedback email or URL
- [ ] Copy the opt-in link
- [ ] Send testers the link, the 14-day rule, and a short test script

Tester note you can paste:

```
Budget Animal closed test.

1. Open this link on your Android phone, sign in with the Google account we invited, and tap Become a tester.
2. Install Budget Animal from Play.
3. Please stay opted in for at least 14 days in a row. Opting out resets the count.
4. Try: finish onboarding, log a night out, log a daily cost, set a limit, open History, open Last night recap, make a share card, switch language or theme.
5. Send bugs to [your feedback email]. Do not post other people's spending.

The share card has no money amounts. The rest of the app does show the amounts you type.
```

Recruit more than 12 people. Aim for 16 to 20 so a few dropouts do not break the rule. Testers need a Google account. Prefer people who actually go out and track spending.

## 7. The 12 testers / 14 days rule

Count only **closed-test opt-ins**.

- At least 12 testers must be opted in.
- Each of those 12 must stay opted in for 14 continuous days.
- If someone opts out and back in, their 14 days start again.
- On the day you apply for production, those 12 must still be opted in, and each must already have 14 continuous days.
- Internal testing does not satisfy the rule.
- Installing the app is not enough. The person has to accept the tester opt-in.

Keep a simple sheet: name or email, opt-in date, still opted in, notes. Check Play Console tester counts during the two weeks. If the opted-in count drops below 12, the clock is at risk.

During the 14 days:

- [ ] Testers actually open the app. Google can refuse production if engagement is too thin.
- [ ] Read testing feedback in Play Console.
- [ ] Ship closed-test updates if you fix crashes. A new closed release does not by itself reset testers who stay opted in. Confirm the current Play Console wording when you upload.
- [ ] Write down what testers used and what you changed. The production-access form asks for that.

## 8. Apply for production access

When 12 testers have 14 continuous opted-in days:

1. Play Console Dashboard → Apply for production.
2. About your closed test: recruitment, engagement, feedback summary.
3. About your app: audience is adults who go out and want a private spending log; first-year install range, pick an honest band.
4. About production readiness: what you changed after testing, and why the build is ready.

Review is often about a week, sometimes longer. Production access is not automatic.

## 9. After production access

- [ ] Keep the closed track running until the March listing is ready.
- [ ] Production release uses a new signed AAB with a higher version code. Bump `version` in `budget-animal/pyproject.toml` and `budget_animal/__init__.py` together.
- [ ] Update screenshots if the UI changed.
- [ ] Retake the content rating questionnaire if alcohol, tobacco, sharing, or audience answers changed.

## Do not

- Do not commit `upload-keystore.jks`, passwords, or `FLET_ANDROID_SIGNING_*` values.
- Do not put closed testers on the internal track if you need them for the 12-tester count.
- Do not start the 14-day clock until the closed release is available and people have actually opted in.
- Do not upload share-card screenshots that show euro amounts.
