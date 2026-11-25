# Design — Colorful Pencil Sketch

The look-and-feel for every illustration in this project. This file is the
single source of truth for style; the `STYLE_PREAMBLE` block below is extracted
verbatim into `palette.json` and prepended to **every** prompt so the whole
book reads as one hand. Edit this file (or the project's copy of it) to restyle
the entire set — then re-validate.

## Medium

Detailed **colored-pencil illustration** on lightly toothed cream paper:
layered hand-drawn strokes, visible cross-hatching and directional shading,
soft pencil grain, gently blended gradients, occasional white-pencil
highlights. Lines are confident but slightly imperfect — a children's-book
artisan hand, never vector-flat, never photographic, never 3D-rendered.

## Palette philosophy

Warm, saturated, friendly. Colour is **meaningful and consistent**: every
recurring object, character, or place is assigned a fixed colour in
`palette.json` and keeps that colour in every chapter (the same river stays
teal-green from page one to the end). New recurring elements are registered the
first time they appear and reused exactly thereafter. Backgrounds stay softer
and lower-contrast than foreground subjects so the eye lands on the subject.

## Light & composition

Soft, even daylight with gentle warm shadows — no harsh contrast. Generous
breathing room; one clear focal subject per illustration; a calm horizon.
Sequential illustrations in a chapter share lighting, time of day, and palette
so the pair reads as consecutive moments, not unrelated pictures.

**Animation-ready framing.** These stills are also the first frames for
an image-to-video model, so compose every scene so it moves cleanly:
keep **one clear hero subject** with **distinct depth separation** between it and
a softer, uncluttered background (a subject pasted on a flat background warps
under motion); keep busy detail away from the frame edges; light faces **evenly**
(uneven light makes a face "transform" mid-clip); and prefer **front or
three-quarter** framing over extreme angles. Even, consistent palette + lighting
across a chapter is what lets the animated clips read as one continuous shot.

## Texture & finish

Paper tooth visible in flat areas, hatching denser in shadow, lighter in light.
Edges hand-drawn, not cut. No text, no captions, no watermarks, no borders or
frames inside the image.

<!-- STYLE_PREAMBLE -->
Detailed colorful pencil-sketch illustration, hand-drawn colored pencil on lightly toothed cream paper: layered strokes, visible cross-hatching and directional shading, soft pencil grain, gently blended gradients, warm saturated friendly palette, soft even daylight with gentle warm shadows, one clear focal subject with clear depth separation from a softer uncluttered background, three-quarter framing, children's-book artisan hand — not vector-flat, not photographic, not 3D. No text, captions, watermarks, or frames.
<!-- /STYLE_PREAMBLE -->
