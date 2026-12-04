# Character + room library (made 2026-12-03, vidIQ, 32 images)

Reusable art for every reel: **compose these in code, no new images (no credits) needed.**
Paths below are relative to `psych-reels-kit/`; from a project use `../../library/...`.

## Minesh (transparent PNG sprites, feet at the bottom edge)
`minesh/stand` `pockets` `phone` `think` `chest` (hand on heart) `stressed` (hands on head) `surprised`
`point` (at the viewer) `reach` (reaching forward, facing right) `walk-away` (from behind)
`sit-phone` `sit-head` (head in hands) — the two seated ones include a wooden stool.

## Meera (transparent PNG sprites)
`meera/stand` `phone` `shy` (hair behind ear) `think` `chest` `sad` (arms around herself) `laugh` `wave`
`look-back` (walking left, glancing back) `walk-away` (from behind) `sit-phone` `sit-sad` (hugging knees) — seated ones include a stool.

## Rooms (16:9 JPG plates, empty)
`rooms/bedroom` `living-room` (window seat, rain) `cafe` (rainy night) `street` (wet night street) `rooftop` (moon)
`doorway` (dark room, glowing open door: the way out) `void` (purple mist + floor glow: concept/inner mind) `dawn` (path to sunrise: endings)

## Use in a shot
```json
{ "line": 0, "plate": "../../library/rooms/bedroom.jpg", "cam": {"from":1.0,"to":1.08,"focus":[1100,620]},
  "cast": [ {"who":"minesh","sprite":"../../library/minesh/sit-head.png","x":1050,"y":1010,"h":640} ] }
```
`x`,`y` = where the feet stand in the 1920x1080 scene, `h` = height in px (600-760 for full body; seated ~650).
`who` names the anchor for effects (`minesh.head|chest|hand|top`). `flip: true` mirrors a sprite (e.g. reach facing left).
Floor lines: bedroom/living-room/rooftop/cafe y≈1000-1040, void y≈980, doorway y≈1000 (walk-away with `move`/`moveY`/`shrink`).
Worked example: `projects/library-test/project.json`.

Need a pose or place that isn't here? Generate just that one (prompt template in `characters/CHARACTERS.md`,
`background: "transparent"` for a character) and add it here with the same naming.
