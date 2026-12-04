# The cast: Minesh (the man) and Meera (the woman)

**Locked on 2026-12-03 (approved by mp).** Every reel uses these two painted character sheets as the reference
images, so the faces stay the same from shot to shot and reel to reel.

| | Master sheet (always attach) | Approved scenes |
|---|---|---|
| **Minesh** | `minesh/painted/sheet.jpg` | `minesh/painted/fire.jpg` (fire coiling around him), `minesh/painted/chase.jpg` (chasing temptations) |
| **Meera** | `meera/painted/sheet.jpg` | `meera/painted/window-phone.jpg` (rainy window, reading a message) |

Source photos: `minesh/minesh-ref-*.jpg` (frames of mp's own talking-head clip) and `meera/meera-ref.jpg`
(the EP01 character sheet). Use them as extra references if a face drifts.

## Minesh (mp, the real person; the man in every reel)
- Indian man, around 40, slim face, high cheekbones, smile lines, warm medium-brown skin, clean-shaven or light stubble
- thick hair swept back and up off the forehead, **all black: no grey** (mp tried grey temples and rejected them)
- black open-collar (camp-collar) short-sleeve shirt, charcoal trousers, black loafers, a wristwatch
- the face is mp's real face: it must stay identical to the sheet in every image

## Meera (the woman)
- Indian woman, early-mid 20s, soft oval face, large dark brown eyes, thick dark eyebrows, small black bindi, warm brown skin
- long black braid over the right shoulder with loose wisps, silver jhumka earrings
- mustard-yellow cotton kurta with white block print, light denim jacket (sleeves rolled), cream trousers,
  white sneakers, cream canvas tote
- kind and dignified, fully clothed; never mocked or sexualised

## Style line (end every prompt with it)
> Warm painterly 2D animation, semi-realistic human proportions, soft brush texture, gentle film grain,
> cinematic lighting, moonlit indigo blues with saffron-gold accents, no text. [16:9 | Vertical 9:16].

## Scene prompt template
> Minesh, the same man as the reference character sheet (keep his face identical: face shape, cheekbones,
> nose, eyes, eyebrows, smile lines, slim face, warm medium-brown skin, thick all-black swept-back hair),
> wearing a black open-collar short-sleeve shirt and charcoal trousers, **[ACTION + PLACE]**. His expression is
> **[EXPRESSION, spelled out: e.g. torn, brows drawn together, jaw tight, no smile]**. [Style line]

Spell the expression out and add "no smile" when it should not be happy: the model smiles by default (v1 of the
fire and chase scenes came out smiling). For Meera swap in her description; for both in one shot attach both sheets
and name them "the man from the first sheet" / "the woman from the second sheet".

## How to generate (worked on 2026-12-03)
1. vidIQ (`vidiq_image_generate`, ≤22 credits an image, model chosen automatically): upload the sheet once with
   `vidiq_upload_image` (get the upload URL, `curl -X PUT --data-binary @sheet.jpg <url>`, call again with the
   transferId) and pass the returned imageId in `referenceImages`. Up to 8 shots per call, all with the same refs.
   An earlier result's imageUrl also works as a reference.
2. Cloud sessions: the upload hosts `mcp.vidiq.com` and `upload.higgsfield.ai` must be allowed in the
   environment's network settings (they now are in mp's Default environment).
3. ChatGPT / Gemini / Higgsfield by hand: attach the sheet, paste the template.
4. Save results to `projects/<name>/assets/` and reference them as `"plate"` (16:9) or in a 9:16 Ken Burns edit.

## Old flat puppets (free mode)
`engine/src/people.js` still draws both as code cartoons (`"who": "minesh"|"meera"`) for a no-credit draft.
mp found them too cartoonish, so use them only when he asks for a free version.
