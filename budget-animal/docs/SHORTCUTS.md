# Shortcuts and widgets

Logging a drink on a night out should take as few taps as possible. This note records what Budget Animal actually ships, what Flet can do later, and what the framework does not support.

## Implemented

**Repeat last drink, inside the app.** Home has a Repeat last drink button. It copies the previous drink: same category, amount, and note. The new entry uses the current time. If the date chip is already on a night or day of the same kind, that date is kept. Night and month limits still apply, and the usual near or over warning still appears. Undo on the confirmation removes only the new entry. If there is no previous drink, the button stays visible and says to log a drink first. Taxi, entry, and food are not treated as drinks. A category named Beer, or a Greek name such as Μπύρα, does count.

**Deep links on a built phone app.** `pyproject.toml` registers the `budgetanimal` scheme with host `app`. After `flet build apk`, `flet build aab`, or `flet build ipa`:

- `budgetanimal://app/log` opens Home with a drink category selected.
- `budgetanimal://app/repeat` opens the app and logs the previous drink, with the same undo as the in-app button.
- `budgetanimal://app/recap` opens last night's recap.

If a PIN is on, the lock screen still comes first. Desktop and browser launches ignore the scheme. The Python app still reads `?action=log` and `?action=repeat` when those values are already on the page route.

**Installed web app shortcuts.** `assets/manifest.json` lists Log a drink and Repeat last drink. Browsers that support manifest shortcuts can show them when the web app is installed. Many desktop browsers ignore that list. A `flet build web` output may rewrite the manifest, so check the built `manifest.json` if those shortcuts are missing after a static build.

Existing expense files are unchanged. Repeating a drink writes a normal expense through the same store.

## Feasible, not shipped

**Android static shortcuts** (long-press the app icon) need `res/xml/shortcuts.xml` and a `android.app.shortcuts` meta-data entry on the launcher activity. Flet 1.1 can bundle `res/xml` through `[tool.flet.android].res_dir`, but `[tool.flet.android.activity]` only accepts intent filters. Application-level meta-data is not the place Android looks for shortcuts. Adding that by editing a generated Android project would sit outside the documented build and could break the next `flet build`. Deep links are the supported way to open a specific action.

**iPhone Home Screen quick actions** can be listed in Info.plist as `UIApplicationShortcutItems`. Flet can write those keys. iOS then delivers the chosen action to native app-delegate code. Flet does not document passing that action through to Python or `page.route`. Listing the items without handling them would show a shortcut that only opens the app. A Shortcuts-app item that opens `budgetanimal://app/repeat` is the practical iPhone route, once a packaged build is installed.

**Dynamic quick actions** through a community package such as `flet-quick-actions` would add a dependency and a mobile-only plugin. That was left out so desktop and current phone builds stay on the pinned Flet packages.

**A home-screen widget that only opens the app** could later wrap a deep link. It would still need native widget code. It is not the same as logging from the widget itself.

## Unsupported

**Home-screen widgets that show or log spending.** Flet has no Android App Widget or iOS WidgetKit support. Those widgets run in the launcher, not inside the Flutter window, and they cannot start the Python runtime. A 2026 Flet discussion proposes a future widget layer. It is not in Flet 1.1.4, which this app pins.

**Logging from a widget without opening the app.** Even a native widget could not safely write the encrypted expense file without a shared store and a careful PIN story. That is outside this change.

**Desktop widgets or jump lists.** Windows already has a Start Menu shortcut installer for launching the desktop app. That is unrelated to phone home-screen widgets.

## Ελληνικά

Στην αρχική οθόνη υπάρχει το κουμπί Επανάληψη τελευταίου ποτού. Αντιγράφει κατηγορία, ποσό και σημείωση, με την τωρινή ώρα. Τα όρια νύχτας και μήνα μένουν όπως είναι. Η αναίρεση σβήνει μόνο τη νέα καταχώριση. Αν δεν υπάρχει προηγούμενο ποτό, το κουμπί λέει να καταχωρίσεις πρώτα ένα ποτό.

Σε εγκατεστημένη εφαρμογή κινητού, το `budgetanimal://app/log` ανοίγει την καταχώριση και το `budgetanimal://app/repeat` καταχωρίζει ξανά το προηγούμενο ποτό. Αν υπάρχει PIN, ζητείται πρώτα.

Τα widget αρχικής οθόνης δεν υποστηρίζονται από το Flet 1.1.4. Οι συντομεύσεις με παρατεταμένο πάτημα στο εικονίδιο δεν μπήκαν, γιατί το Flet δεν δηλώνει το απαιτούμενο meta-data στη δραστηριότητα εκκίνησης. Στο iPhone, μια συντόμευση που ανοίγει το deep link είναι ο δρόμος που δουλεύει χωρίς εγγενή κώδικα.
