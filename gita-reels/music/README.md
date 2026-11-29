# Gita reels: music library

Mix under a voice at about **−28 to −30 LUFS** (voice at −16). In `build.py` that's `volume≈0.16` on the bed.

| File | Use for | Feel | Length | Source / license |
|---|---|---|---|---|
| `gita-bansuri-89s.mp3` | **Default for Gita-message reels** (animated stories, explainers like EP01/EP02) | bansuri + low cello pad, 70 BPM, devotional and cinematic | 89 s (loop with `-stream_loop -1`) | ElevenLabs Music, generated at mp's request (same batch as the Tao and Buddhism tracks). Commercial use OK on a paid ElevenLabs plan |
| `talking-head-tanpura-sunrise-118s.mp3` | Talking head + Gita verse, calm/reflective topics (peace, grief, letting go, the witness) | tanpura drone in D, sparse sitar, soft handpan, temple-bell shimmer, 70 BPM. Steady, stays low under speech | 118 s | vidIQ music generator (`vidiq_generate_music`, 29 Nov 2026). Original, royalty-free |
| `talking-head-lofi-dharma-115s.mp3` | Talking head + Gita/psychology, practical topics with a bit of drive (habits, focus, discipline, "3 ways to…") | felt piano, warm pad, soft tabla + lo-fi beat, brief bansuri phrases, 82 BPM | 115 s | vidIQ music generator (`vidiq_generate_music`, 29 Nov 2026). Original, royalty-free |

**Notes**
- `talking-head-lofi-dharma` has a breakdown at about 0:48: the beat drops out for a softer section, then returns at about 1:09. Start the bed after it (`-ss 70`) if you want steady energy, or line the breakdown up with your Gita-verse moment.
- `previews/` has 30 s demos of each track under the EP02 narration at reel mix levels.
- Prompts used for the two vidIQ tracks:
  - *Tanpura Sunrise:* calm Indian devotional ambient, warm tanpura drone in D, very sparse soft sitar plucks, gentle low handpan, faint string pad, temple-bell shimmer, sunrise on a riverbank, 70 BPM, steady, low/mid-low frequencies.
  - *Lo-fi Dharma:* modern lo-fi Indian fusion, soft felt piano, warm analog pad, muted tabla with soft lo-fi kick and brushed snare, short distant bansuri phrases, focused and uplifting, 82 BPM, spacious for a voice.
