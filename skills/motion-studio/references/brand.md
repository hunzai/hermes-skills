# Brand folders

A channel's intro, words, images and visual theme live in one brand folder that you own. The skill ships
no brand. `motion` finds the brand root in this order: `MOTION_BRAND_DIR` (set it from the skill config
`motion_studio.brand_dir`), `film.json` `"brand_dir"`, then `brand/` or `films/brand/` above the film folder.
Inside it, the folder named by `film.json` `"brand"` (set by `motion init --brand NAME`).

```
<brand root>/<name>/
  brand.json          REQUIRED  schema 1 (below)
  style.md            REQUIRED  the channel's look in words: scene authors read it
  description.txt     REQUIRED  the channel's keywords / description
  intro.mp4           REQUIRED  the finished opening (sting + 2 s notice) with an audio track (silence is fine); this exact name
  images/logo.png|jpg         REQUIRED
  images/banner.jpg|png       REQUIRED  channel art, 2560×1440
  images/watermark.png|jpg    REQUIRED  150×150
  fonts/*.woff2       optional  only for a theme font the skill does not bundle
  sources/            optional  anything the intro or images were made from (never read)
```

`brand.json`:

```json
{ "schema": 1, "studio": "YOUR STUDIO", "handle": "@your-handle", "by": "A FILM BY",
  "intro": "intro.mp4", "intro_style": "banner", "sting_s": 5.0, "notice_s": 2.0, "end_logo": true,
  "notice": { "pill": "BEFORE YOU WATCH", "lines": ["EDUCATION &", "ENTERTAINMENT", "ONLY"], "note": "NOT ADVICE · NO PROMISES · NO GUARANTEES" },
  "images": { "logo": "images/logo.png", "banner": "images/banner.jpg", "watermark": "images/watermark.png" },
  "theme": { "palette": { "paper": "#FFFFFF", "ink": "#2B2622", "red": "#C8553D", "green": "#5E8C61", "gold": "#E3A72F", "muted": "#8B8378" },
             "fonts": {}, "texture": "", "points": true } }
```

- `palette` keys: paper ink red green gold muted (+ blue leaf sky), `#hex`. `texture`: `""`, `"parchment"` or `"sketch"`.
  `points: false` hides the bottom point banner.
- `end_logo: true` closes on FOLLOW FOR MORE + handle + the plain logo (no people); `end_banner: true` shows the banner instead.
- `sting_audio`: a file in the brand folder laid under the sting when it is rebuilt (default: silence).

## Make a new brand

1. Create the folder with `brand.json`, `style.md`, `description.txt` and the three images.
2. Draw its intro: `$M intro build --brand <name>` (reveals the banner, stamps the watermark, adds the notice).
3. `$M brand --name <name>` must print `structure OK`. A channel with several style folders copies one
   `intro.mp4` into all of them, so every film of the channel opens the same way.

Never hard-code brand words or search for brand files in scene code; the theme reaches scenes through `k.C.*` and `k.shout/label/cap/text`.
