# Scam Altman

Scam Altman occupies Cortex’s slot. His win animation is a keynote nod followed by an open-handed reveal. The ground, podium and equipment rigs are built from the [head turnaround](head-turnaround.png) by [build_altman.py](../../tools/build_altman.py).

The [picker icon source](icon.png) was generated with the built-in image generator using this prompt.

> Generate one Crash Bash PS1 character-select head icon, a clearly recognizable affectionate satirical low-poly caricature of Sam Altman. Three-quarter near-frontal portrait, lean elongated face, big sticking-out ears, prominent straight nose, pale blue eyes, lifted brows, tousled curly medium brown hair and a knowing crooked half-smile. Navy crewneck just visible at neckline. Painterly faceted PS1 promotional art, warm directional key light, chunky polygonal planes on cheekbones, readable at 56x38. Center the entire head and ears with only minimal shoulders. Transparent background, no text, no border or symbols.

From the repository root, rebuild the picker and HUD crops with ImageMagick.

```sh
magick designs/scam-altman/icon.png -crop 764x1033+361+0 +repage -resize 176x176 -background none -gravity north -extent 256x256 -strip assets/portraits/scam-altman.png
magick designs/scam-altman/icon.png -crop 764x1033+361+0 +repage -resize '54x27!' -background none -gravity north -extent 64x32 +dither -colors 248 -strip assets/hud/scam-altman-ps1.png
```

The [voice manifest](../../assets/audio/sam-quotes.json) lists the source and timestamps for each interview quote. An interview-conditioned clone performs the dialogue. The announcer uses a separate game voice.
