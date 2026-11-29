# Crash Bash: Artificial Belligerence

The board bought one last GPU. Four players would like to expense it.

## Opening

The [NTSC reference](https://www.youtube.com/watch?v=y3A5X6hlw8c) runs for 40 seconds including its menu hold. The port hands off to the live menu at 24.2 seconds. The reel starts while the roster loads. If audible autoplay is blocked, it starts muted and offers an Enable sound button. Players who prefer reduced motion can choose Play intro or Skip intro.

| Starts | Original beat | Parody beat |
| --- | --- | --- |
| 0.0 s | White presenter credit on black | The Last Remaining Angel Investor Regretfully Presents |
| 3.6 s | Universal studio card | Unsupervised Interactive Studios. Every fighter passed the crate-opening safety benchmark. |
| 8.5 s | Flying Eurocom letters and partner credit | Overcommit, in association with Three GPUs in a Trench Coat |
| 12.5 s | Crash Bash logo and shout | The disc logo and shout, followed by the Artificial Belligerence subtitle |
| 17.7 s | Loading vortex | Training, Overfitting, Shipping Anyway |
| 24.2 s | Menu | Live character and party selection |

Run `uv run --with pillow --with numpy --with fonttools --with brotli python tools/build_parody_intro.py` from the repository root to rebuild the movie, menu logo and reduced-motion still. The editable credits and cuts live in that script. The isolated NTSC title reveal and custom announcer takes live in `tools/intro/`. The tunnel background is rendered from disc model 0311, part 1. The developer sting, subtitle and loading captions use the game’s menu glyphs. Music is mixed during play so the music and effects settings work independently.

Bijan Bowen joined the playable roster with his green “influencer status” sweater and recorded demo commentary. [Character art and sources](../designs/bijan-bowen/README.md)

## Next fighters

These are casting pitches. Each gimmick is fictional and can start as a victory pose or prop without changing competitive stats.

| Fighter | Parody prop | Victory pose |
| --- | --- | --- |
| Elon Musk | A launch button marked AGAIN | Slaps the button, ducks, peeks up |
| Dario Amodei | A padded mallet with a safety card tied to the handle | Reads the card after swinging |

For a replacement, put its stable ID, display name and portrait paths in the existing slot in `CHARACTERS` in `web/shared/look.ts`. Keep the slot’s gameplay `discId` and set `rigId` to the model’s animation donor. Map the retired ID in `sanitizeLook` so existing profiles and multiplayer selections load the replacement. Register the on-foot model and equipment variants under that same ID in `assets/catalog.json`. The Top G builder is the worked example for the ground rig, vehicle grips and podium actor. Add character-specific voice cues in `web/client/shell/voice.ts` if needed. Check the picker, HUD, all equipment families and podium before exposing the new slot.
