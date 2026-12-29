# Distribution guide

These commands run from `budget-animal/` after `pip install -r requirements.txt`.

## Rebuild icons from a master logo

```bash
python scripts/build_icons.py --solid path/to/tile.jpg --logo path/to/logo.png --out assets
python scripts/build_windows_icon.py assets/icon.png --out assets/budget_animal.ico
```

This writes the store icon, Play 512 icon, adaptive foreground, favicon, splash, feature graphic, in-app logo, spinner PNG, and PWA icons. The Windows script writes the multi-size `.ico` used by the Taskbar shortcut.

## Build commands

| Target | Command |
| --- | --- |
| App Store package | `flet build ipa` |
| Play App Bundle | `flet build aab` |
| Android APK | `flet build apk` |
| Web / PWA | `flet build web` |
| Windows | `flet build windows` |
| macOS | `flet build macos` |
| Linux | `flet build linux` |

Beta testers can use the static web build or a side-loaded APK. The exact free-host steps are in [`BETA.md`](BETA.md). Tester instructions are in [`../../TESTING.md`](../../TESTING.md).

## Host the privacy policy and support pages

The store listings need public URLs. Publish these files as static pages:

- `docs/PRIVACY_POLICY.md`
- `docs/TERMS_OF_USE.md`
- `docs/SUPPORT.md`

GitHub Pages: commit the rendered HTML or Markdown to a `gh-pages` branch and point the store listing at those URLs.

Netlify: create a site whose publish directory contains the same three documents, then paste the HTTPS URLs into App Store Connect and Play Console.

Settings in the app already shows the same documents offline. Hosting them is for the store forms, not for the app to keep working.
