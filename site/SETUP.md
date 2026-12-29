# Landing site setup

The public site lives in `site/`. GitHub Pages can host it for free. The waitlist uses Formspree’s free tier. No secret keys go in this repository.

Expected URL after Pages is on:

`https://giannesdaniel-max.github.io/budgetanimal/`

Privacy policy URL for Play Console:

`https://giannesdaniel-max.github.io/budgetanimal/privacy.html`

## 1. Enable GitHub Pages

Do this after the landing-site pull request is merged to `main`. The deploy workflow only publishes from `main`.

1. Open the repository on GitHub.
2. Go to **Settings → Pages**.
3. Under **Build and deployment**, set **Source** to **GitHub Actions**.
4. Open **Actions**. If the `landing-pages` workflow has not run, open it and choose **Run workflow** on `main`.
5. Wait until the deploy job is green. The Pages URL appears on the workflow run and on **Settings → Pages**.
6. Open the URL on a phone and on a desktop. Switch Ελληνικά / English, and Light / Dark.

If Pages is still off, the workflow fails with a permissions or “Pages not enabled” error. Turn Pages on, then run the workflow again.

## 2. Create the Formspree waitlist form

Formspree is the waitlist because it needs no server, no paid plan for a small list, and no secret in git. The form id is public, like a Formspree endpoint. Submissions go to the email on the Formspree account.

1. Create a free account at [https://formspree.io](https://formspree.io).
2. Create a new form. Name it something like `Budget Animal waitlist`.
3. Set the notification email to the inbox that should receive signups.
4. Copy the form id. It is the short code in the endpoint `https://formspree.io/f/xxxxxxxx`.
5. In this repository, edit `site/js/config.js`. Set `formspreeId` to that code only, not the full URL.
6. Commit that one-line change on a branch, open a pull request, and merge it. Do not put a Formspree password or API key in the repo.
7. After Pages redeploys, submit a test email from the live site. Confirm Formspree’s confirmation mail if it asks, then check that the signup arrived.

Until `formspreeId` is filled in, the live form stays visible and tells the visitor that the waitlist is not connected yet.

The form collects only:

- email
- optional AUTH student answer
- consent

A hidden honeypot field is there for bots. It is not stored as a waitlist answer.

## 3. Store listing

When Play Console asks for a privacy policy URL, paste:

`https://giannesdaniel-max.github.io/budgetanimal/privacy.html`

Keep this page public. Do not put the site behind a password if the store listing points at it.
