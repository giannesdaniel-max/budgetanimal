# Beta builds for outside testers

These steps use free tools only. They do not need a paid store account.

Work from `budget-animal/` after `pip install -r requirements.txt`.

## Fastest path for strangers: static web app

The web build runs in the browser. Python runs in the page. There is no app server to pay for.

```bash
cd budget-animal
pip install -r requirements.txt
flet build web --yes --route-url-strategy hash
flet serve
```

`flet serve` is only for a local preview. Testers need the files from `build/web` on a static host.

GitHub Actions already builds that folder on every push and pull request. Download the `budget-animal-web` artifact from the workflow run.

### Put the web build online

**GitHub Pages (free)**

1. Merge is not required for a first test. You can also host the artifact by hand.
2. In the GitHub repo: Settings → Pages → Source: GitHub Actions.
3. After that, a workflow on `main` can publish `build/web`. Until Pages is turned on, send testers a temporary host instead.
4. For a project site, rebuild with `--base-url /budgetanimal/` (use the repo name).

**Netlify Drop (free)**

1. Build locally or download the CI artifact.
2. Open https://app.netlify.com/drop
3. Drop the `build/web` folder.
4. Send testers the HTTPS link Netlify prints.

**Cloudflare Pages or any static host** also works. Upload the contents of `build/web`. Use hash routes, which this build already does.

The first load can take a while on a phone. That is the in-browser Python runtime, not a failed deploy.

## Android APK for side-loading

This needs a computer with disk space. Flet can install the JDK and Android SDK on first run.

```bash
cd budget-animal
pip install -r requirements.txt
flet build apk --yes
```

The APK lands under `build/apk/`. Send that file to testers. They must allow install from that source on the phone. This is not a Play Store listing.

A morning reminder only works in a built phone app, not in the browser preview.

## What the owner still has to do by hand

- Turn on GitHub Pages, or drop `build/web` on Netlify, and send testers the link.
- Send `TESTING.md` with that link.
- Keep the GitHub repo able to receive issues, or change `FEEDBACK_URL` in `budget_animal/feedback.py` if you later add a form.
- Build and share an APK if you want phone installs.
- Do not put real expense files in git.

## Privacy notes for the beta

The spending log stays on the tester's device or browser. Share cards never include money amounts. Usage counts stay off unless the tester turns them on in Settings, and those counts stay on the device.
