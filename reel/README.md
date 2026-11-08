# Novi AI — 22 s TikTok reel (4K, 9:16)

**`novi-ai-reel-4k.mp4`**: 2160×3840, 30 fps, H.264 + AAC 320k, 22 s, loudness −14 LUFS.

Built on the current app design (novi-ai-scanner.vercel.app): warm off-white background, magenta `#d1157c`,
round scan logo, and the app's own bunny poses (`assets/*.webp`).

| Time | Scene |
|---|---|
| 0–2 s | Light orb bursts into the Novi AI logo · "What's really in your food?" |
| 2–4 s | Phone rises on the Home screen, tap **Scan now** |
| 4–7.5 s | Camera: Italian label comes into focus, scan beam, ingredients highlight, shutter |
| 7.5–11.5 s | Novi reads, translates (IT → EN) and checks 7 ingredients; 2 flagged |
| 11.5–14 s | Result: "Not right for you" (Nut allergy, Dairy-free), bunny: "Want a swap?" |
| 14–18.5 s | Tap **Find similar** → 3 alternatives near you |
| 18.5–22 s | End card: bunnies, logo, "Shop smarter, label by label", Try it free |

## Rebuild
```
node render.js frames 4                       # 660 JPEG frames at 4K into frames/
python3 audio.py                              # music + SFX → soundtrack.wav (needs numpy scipy pedalboard pyloudnorm soundfile)
ffmpeg -framerate 30 -i frames/%05d.jpg -i soundtrack.wav -c:v libx264 -preset slow -crf 18 \
  -maxrate 30M -bufsize 60M -pix_fmt yuv420p -c:a aac -b:a 320k -shortest -movflags +faststart novi-ai-reel-4k.mp4
```
`node render.js preview 3.5 9.8` writes single frames to `prev/` for checking.
All music and sound effects are synthesized in `audio.py`, so they are original and royalty-free.
