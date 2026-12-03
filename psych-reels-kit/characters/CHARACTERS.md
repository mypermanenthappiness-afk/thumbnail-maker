# The cast: Minesh (the man) and Meera (the woman)

The engine draws both as flat 2D cut-out puppets in code (`engine/src/people.js`, `LOOKS`), so every
reel works with no image generation at all. For a closer **likeness of Minesh's real face**, make pose
sprites from his photos with an image tool once, then cast them with `"sprite"` (see SKILL.md §5).

## Minesh (mp, the real person; the man in every reel)
Reference photos: `minesh/minesh-ref-*.jpg` (frames from mp's own talking-head clip, blue studio).
Look locked in code:
- Indian man, around 40, slim face, warm medium-brown skin, light stubble
- thick black hair swept back and up off the forehead, **grey at the temples**
- black camp-collar (open-collar) short-sleeve shirt, charcoal trousers, dark shoes
- silver rings on the right hand
Moods mp uses on camera: calm half-smile, thinking (hand on chin), surprised (hands up), serious.

## Meera (the woman)
Reference: `meera/meera-ref.jpg` (EP01 "Lust vs Love" character sheet; also in `gita-reels/characters/character-sheet-ep02.jpg`).
- Indian woman, about 20s, long black braid over the right shoulder, small black/red bindi, silver jhumka earrings
- mustard-yellow cotton kurta with white block print, light denim jacket, cream trousers, white sneakers

## Optional: likeness sprites (ChatGPT / Gemini / Flow / Higgsfield)
Attach the reference photo(s) and paste. Make one image per pose; keep the same chat so the face stays identical.

> Flat 2D vector cartoon character in a modern manhwa-style psychology-explainer look: clean thin dark
> outlines, flat colour fills with one soft shadow tone, simple expressive face. The man from the attached
> photos (same face shape, nose, eyes, hairline): Indian man around 40, thick black hair swept back with grey at
> the temples, light stubble, black open-collar short-sleeve shirt, charcoal trousers, dark shoes, silver ring.
> Full body, **[POSE]**, facing the viewer, feet visible, plain flat pure white background, no shadow on the
> background, no text. Vertical 2:3.

For Meera swap the middle sentence for: *"The woman from the attached image: Indian woman in her 20s, long black
braid over the right shoulder, small bindi, silver jhumka earrings, mustard-yellow kurta with white block print,
light denim jacket, cream trousers, white sneakers."*

Poses worth having (file names the engine docs use): `stand`, `smile`, `phone` (looking down at a phone),
`think` (hand on chin), `chest` (hand on heart), `sit-phone` (sitting on a bed edge with phone), `sit-head`
(sitting, head in hands), `walk-away` (from behind), `point`, `wave`.

Then: `python3 tools/cutout.py minesh-phone.png assets/minesh/phone.png --crop` and cast it:
`{ "who": "minesh", "sprite": "assets/minesh/phone.png", "x": 820, "y": 930, "h": 600 }`.
