# Google Play closed-testing kit

This folder is the Play Console pack for Budget Animal. English is the default listing language. The audience is young adults who go out, anywhere the app is offered. Greek listing text is included as a second language. Greek screenshots are optional extras.

The app source is unchanged. Screenshots were rendered from the current web build (`flet run --web`) with sample data. Share-card images come from the same card renderer the app uses, and they contain no money amounts.

## What to paste first

1. Default store listing: [`listing/en.md`](listing/en.md)
2. Greek translation, if you add Greek in Play Console: [`listing/el.md`](listing/el.md)
3. Data safety answers: [`DATA_SAFETY.md`](DATA_SAFETY.md)
4. Content rating and target audience: [`CONTENT_RATING.md`](CONTENT_RATING.md)
5. Build, sign, closed track, testers: [`RELEASE_CHECKLIST.md`](RELEASE_CHECKLIST.md)

## Graphics

| File | Use |
| --- | --- |
| `graphics/feature_graphic_1024x500.png` | Default feature graphic, English |
| `graphics/feature_graphic_1024x500_el.png` | Optional Greek feature graphic |
| `screenshots/en/` | Default phone screenshots, English, light and dark |
| `screenshots/el/` | Optional Greek phone screenshots |
| `../budget-animal/assets/icon_play_512.png` | Hi-res Play icon already in the app |

Upload 2 to 8 phone screenshots. For Play promotion, use at least four images at 1080×1920. The recommended English set is listed in `listing/en.md`.

Share-card screenshots (`*-share-card-*.png`) show percentages, a title, and a comment. They do not show euro amounts, `€`, or `EUR`. English cards are the ones to upload. Greek share cards are omitted because the bundled Nunito files miss most Greek letters, so the card renderer draws empty boxes. Greek in-app screenshots still look correct because the web build can fall back to another font.

## Sample data in the screenshots

The demo month is December 2026. Last night is 28 December: drinks, entry, and a taxi. Everyday costs include food, a phone bill, and a transit pass. Night limit €50, month limit €300. Counters stay off.

## Rebuild the images

From the repository root, with the app virtual environment active:

```bash
python store/tools/seed_demo_store.py --store /tmp/ba-store-demo/expenses.json
# in another terminal, from budget-animal/:
# BUDGET_ANIMAL_STORE=/tmp/ba-store-demo/expenses.json flet run --web --port 8550 --host 127.0.0.1
python store/tools/render_store_assets.py --base-url http://127.0.0.1:8550
```

The capture script needs Playwright and a display that can draw color emoji. Headless Chromium on this project missed those glyphs.

## What this kit does not do

It does not create a Play Console account, upload an AAB, or invite testers. Those steps stay in Play Console and are listed in the checklist. A privacy policy still needs a public HTTPS URL before the Data safety form can be finished.
