# Google Play Console submission guide (2026)

## Data safety

- Data collected: **No**
- Data shared: **No**
- Encryption: optional encryption at rest on the device
- Account required: **No**
- Data deletion: Settings → Delete all data, then type `DELETE` or `ΔΙΑΓΡΑΦΗ`

## Content rating and audience

- IARC: **18+** because optional counts can record alcohol or tobacco for budget awareness
- Target audience: **18+ only**
- Designed for children: **No**
- Ads: **No**

## Closed testing

Personal Play Console accounts must run a closed test with **12 opted-in testers for 14 continuous days** before production access.

## Release signing and Android 15

1. Create an upload keystore and keep it out of git.
2. Set `[tool.flet.android.signing]` key alias and store path. Passwords stay in the environment, never in `pyproject.toml`.
3. From `budget-animal/`, run `flet build aab`.
4. Target SDK is **35** (Android 15). The UI uses Safe Area padding for edge-to-edge layouts.
5. Upload the AAB to Play Console, complete Data safety, content rating, and the store listing with `assets/icon_play_512.png` and `assets/play_feature_graphic.png`.

## Store listing assets

- Hi-res icon: `assets/icon_play_512.png` (512×512)
- Adaptive foreground: `assets/icon_adaptive_foreground.png` (artwork inside the inner 66% safe zone)
- Feature graphic: `assets/play_feature_graphic.png` (1024×500, no money amounts)
