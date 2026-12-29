# Budget Animal content toolkit

This folder makes Instagram pictures and short phone clips for Budget Animal. It sits next to the app. It does not change the app.

You get:

- carousel pictures, 1080×1350
- story pictures, 1080×1920
- three phone clips for Reels: logging a drink, the noon reminder, the share card

Greek text uses the same Nunito files as the app.

## Windows setup

Python 3.10 or newer. 3.12 is fine.

Open PowerShell in the repository folder (the folder that contains `budget-animal` and `marketing`).

```powershell
cd marketing
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install chromium
```

If PowerShell refuses to run the activate script, allow it for this window only and try again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

`playwright install chromium` downloads a browser once. After that you do not need it again unless you recreate `.venv`.

## One command

With the virtual environment still active, still inside `marketing`:

```powershell
python generate.py
```

That reads `posts/sample.yaml` and writes pictures under `output/`.

Each post gets its own folder, for example:

```
marketing/output/01-kuriaki-ladadika/
  caption.txt
  carousel-01.png
  carousel-02.png
  story-01.png
  story-02.png
```

`caption.txt` is the Instagram caption. Copy it as-is, or edit it.

Ready-made pictures from this sample file are also in `examples/`, so you can look before you render.

## Make the Reel clips

Same window, same folder:

```powershell
python generate.py record
```

Clips land in `marketing/output/reels/`.

If `ffmpeg` is on PATH, you get `.mp4` files. CapCut likes those. If ffmpeg is missing, you get `.webm`. CapCut can still import WebM on most Windows installs. To get MP4, install ffmpeg and run the record command again.

One clip only:

```powershell
python generate.py record --mockup log-drink
python generate.py record --mockup reminder
python generate.py record --mockup recap-share
```

You can also open the HTML files in Chrome, set the window to a tall phone shape, and screen-record:

- `mockups/log-drink.html`
- `mockups/reminder.html`
- `mockups/recap-share.html`

## Your own posts

Copy `posts/sample.yaml`. Change the Greek text. Keep the same slide fields.

```powershell
python generate.py posts/my-posts.yaml
```

JSON works too, if you prefer that.

Each slide needs a `template`:

- `hook` — big first line
- `tip` — numbered note
- `night_recap` — looks like the share card. Percentages only. No euro amounts.
- `cta` — last slide, asks people to look at the profile

`theme` is `light` (Peach & Pistachio) or `dark` (Grape Soda). You can set it on the post or on one slide.

The night recap slide will stop if it finds a money amount. That matches the app card.

## macOS or Linux

```bash
cd marketing
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
python generate.py
```

## What this folder does not do

It does not post to Instagram. It does not open CapCut. It writes files on this computer. You drop them into CapCut or Instagram yourself.
