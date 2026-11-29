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

Bijan Bowen joined the playable roster with his green “influencer status” sweater and lines from his demo commentary. [Character art and sources](../designs/bijan-bowen/README.md)

## The AI roster

| Fighter | Original slot | Arcade character |
| --- | --- | --- |
| Potato (Lauren Tan) | Crash | Swears her way through code review and squashes rivals into one commit. |
| Tibo (Thibault Sottiaux) | Tiny | Rations compute in English, with the occasional French outburst when a run goes sideways. |
| Dario Asmodeus (Dario Amodei) | Dingodile | A cardigan-clad treasurer who pockets the arena coins and calls it alignment. |
| Jensen Hung (Jensen Huang) | Rilla Roo | Celebrates with a lit Cuban cigar and an arm around each of his two dates. |

The victory group pairs an original blonde character with a stylized Alice Huang. Her face, dark hair and coral top follow the published [Reuters/CTI image carried by ABC News](https://www.abc.net.au/news/2026-11-14/how-nvidia-scandal-could-undermine-ai-boom-verrender/107382722).

See the [in-engine roster close-ups](../designs/party/playable-roster.jpg) and [Jensen’s Jungle Bash win](../designs/jensen-hoard/victory.mp4).

The [soundboard](../assets/audio/character-lines.html) plays each fighter’s cloned voice and labels sourced quotes and scripted parody. Each voice manifest identifies the speaker reference and retains timestamps for sourced quotes. The announcer has a separate voice.

For a replacement, put its stable ID, display name and portrait paths in the existing slot in `CHARACTERS` in `web/shared/look.ts`. Keep the slot’s gameplay `discId` and set `rigId` to the model’s animation donor. Map the retired ID in `sanitizeLook` so existing profiles and multiplayer selections load the replacement. Register the on-foot model and equipment variants under that same ID in `assets/catalog.json`. The Top G builder is the worked example for the ground rig, vehicle grips and podium actor. Register the voice manifest in `web/shared/characterVoices.ts` for in-game cues and multiplayer lead calls. Check the picker, HUD, all equipment families and podium before exposing the new slot.
