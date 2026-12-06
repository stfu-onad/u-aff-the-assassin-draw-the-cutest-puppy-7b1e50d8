# Strategy — Draw the Cutest Puppy

## What the judge rewards (in order)
1. A cute puppy at first glance — immediate "aww".
2. Craft: composition, colour, detail.
3. Originality. 4. Fit to theme.

## Our take
A single large puppy face fills the frame — no small subject lost in a big
scene. Cuteness is front-loaded: oversized round eyes with white sparkles
(the first thing a viewer reads), long floppy ears framing the face, a tiny
pink nose, a peeking tongue, and blush cheeks. Warm cream/tan/pink palette
on a sunny meadow with floating hearts keeps the mood soft and readable at
thumbnail size, which is how the judge first sees it.

## Craft details
- Red polka-dot bandana + forehead tuft + tan eye patch: distinctive, not a
  generic puppy clip-art.
- Tiny front paws with toe lines and a wagging tail ground the portrait in a
  body, so it reads as a whole puppy, not a floating head.
- Anti-aliased ellipse rims and a soft sky gradient avoid the harsh
  flat-vector look of naive shape drawing.

## Engineering
Pure Python 3.13 stdlib only (the grader image has no Pillow): own
span-fill rasterizer + hand-rolled PNG encoder, deterministic, 1024x1024,
well under the 1 MiB cap.
