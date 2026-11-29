#!/usr/bin/env python3
"""Render the roster, arena and opening calls from the NTSC game announcer.

On Apple Silicon, use mlx-audio==0.6.6, mlx==0.32.4, NumPy and ffmpeg with
libmp3lame. Cache the Qwen3-TTS checkpoint and install the web dependencies
to read the stage registry.
"""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

os.environ["HF_HUB_OFFLINE"] = "1"

import mlx.core as mx
from mlx_audio.audio_io import write
from mlx_audio.tts.utils import load_model
import numpy as np


AUDIO = Path(__file__).resolve().parents[1] / "assets" / "audio"
MODEL = "mlx-community/Qwen3-TTS-12Hz-1.7B-Base-bf16"
REVISION = "a6eb4f68e4b056f1215157bb696209bc82a6db48"
MODEL_RATE = 24000
DISC_RATE = 12000
TRANSCRIPT = "Coco. Cortex. Tiny. Wins."


def decode(path, rate, filters=None):
    command = ["ffmpeg", "-v", "error", "-i", str(path)]
    if filters:
        command += ["-af", filters]
    command += ["-ar", str(rate), "-ac", "1", "-f", "f32le", "-"]
    return np.frombuffer(subprocess.check_output(command), dtype="<f4")


def make_reference(path):
    voices = json.loads((AUDIO / "voices.json").read_text())
    family = voices["families"]["c"]
    # The first ID in each 50-ID block is the announcer's character call.
    clips = [voices["ids"][family[block]][str(block * 50 + 1)] for block in (1, 2, 6)]
    clips.append("sfx/0278/14.mp3")
    segments = []
    for clip in clips:
        samples = decode(AUDIO / clip, MODEL_RATE)
        rms = np.sqrt(np.convolve(samples**2, np.ones(240) / 240, "same"))
        voiced = np.flatnonzero(rms > 0.011)
        segments.extend([
            samples[max(0, voiced[0] - 384):voiced[-1] + 384],
            np.zeros(1800, dtype=np.float32),
        ])
    write(path, np.concatenate(segments), MODEL_RATE)


def stages() -> list[dict[str, str]]:
    web = AUDIO.parents[1] / "web"
    return json.loads(subprocess.check_output([
        "node_modules/.bin/tsx", "--eval", """
            import { GAMES } from './shared/registry';
            console.log(JSON.stringify(GAMES.flatMap(game => game.variants?.length
              ? game.variants.map(v => ({ key: game.id + '_' + v.id, name: v.name }))
              : [{ key: game.id, name: game.name }])));
        """,
    ], cwd=web))


def spoken_name(name: str) -> str:
    pronunciations = {"N.BALLISM": "N. Ballism", "DANTE'S DASH": "Dante's Dash"}
    return pronunciations.get(name, name.title()) + "!"


def encode(take: Path, output: Path):
    samples = decode(take, DISC_RATE, (
        "highpass=f=72,equalizer=f=270:t=o:w=1.3:g=1.8,"
        "equalizer=f=2300:t=o:w=1.8:g=1.4,lowpass=f=5500,"
        "atempo=1.12,acompressor=threshold=0.28:ratio=2.5:attack=1:release=32:knee=2:detection=peak"
    ))
    envelope = np.sqrt(np.convolve(samples**2, np.ones(120) / 120, "same"))
    voiced = np.flatnonzero(envelope > 0.012)
    if not len(voiced):
        raise ValueError(f"No speech in {output.name}")
    samples = samples[max(0, voiced[0] - 120):voiced[-1] + 300].copy()
    samples[:60] *= np.linspace(0, 1, 60)
    samples[-120:] *= np.linspace(1, 0, 120)
    rms, peak = np.sqrt(np.mean(samples**2)), np.max(np.abs(samples))
    gain = min(10**(-13.2 / 20) / rms, 10**(-0.9 / 20) / peak)
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(DISC_RATE), "-ac", "1", "-i", "-",
        "-map_metadata", "-1", "-c:a", "libmp3lame", "-b:a", "40k", str(output),
    ], input=(samples * gain).astype("<f4").tobytes(), check=True)
    print(f"{output.name}: {len(samples) / DISC_RATE:.2f}s", flush=True)


def stage_calls(render):
    roster = stages()
    out = AUDIO / "sfx/custom/stages"

    def stage_batch(batch, **kwargs):
        render([(out / f"{key}.mp3" if key else None, line) for key, line in batch], **kwargs)

    for start in range(0, len(roster), 7):
        stage_batch([
            (stage["key"], spoken_name(stage["name"])) for stage in roster[start:start + 7]
        ], seed=5, max_tokens=60, temperature=0.65)

    # Keep the take order from the pronunciation pass. Batch position affects sampling.
    stage_batch([
        (None, "N, Ballism!"),
        (None, "En. Ball-ism!"),
        (None, "En Ball izm!"),
        (None, "Drain, Bash!"),
        ("crateToss_drain", "DRAIN BASH!"),
    ], seed=31, max_tokens=44, temperature=0.55)
    # Pick the clearest pronunciation from the two recorded batches.
    retakes = [
        (None, "Scam Altman!"), (None, "En ball ism!"), ("crateToss_jungle", "Jungle Bash!"),
        ("kegKaboom", "Keg Kaboom!"), ("pushOff_polar", "Polar Panic!"),
        ("pushOff_tilt", "Tilt Panic!"), ("tilePainter_agogo", "Pogo a go go!"),
    ]
    for seed, chosen in [(15, {"pushOff_tilt", "tilePainter_agogo"}),
                         (38, {"crateToss_jungle", "kegKaboom", "pushOff_polar"})]:
        stage_batch([(key if key in chosen else None, line) for key, line in retakes],
                    seed=seed, max_tokens=65, temperature=.60)
    stage_batch([(None, "N! Ballism!"), (None, "N. Ball ism!"), (None, "N! Ball ism!"),
                 (None, "Enn. Ballism!"), (None, "En! Ball-ism!"),
                 ("ballDefence_nballism", "N. Ballism!")],
                seed=32, max_tokens=65, temperature=.62)


def roster_calls(render):
    root = AUDIO / "sfx/custom"
    # Keep the original batch composition: Potato and Dario were approved in this batch.
    # The other slots are discarded; their final solo performances are below.
    render([(root / "potato/name.mp3", "Potato!"), (None, "Tee-bo!"),
            (root / "dario-asmodeus/name.mp3", "Dario Asmodeus!"), (None, "Jensen Hoard!")],
           seed=5, max_tokens=100, temperature=.62)
    for key, text, seed in [("tibo", "Tee bow!", 31), ("jensen-hoard", "Jensen Hung!", 38),
                            ("top-g", "Top G!", 15)]:
        render([(root / key / "name.mp3", text)], seed=seed, max_tokens=100, temperature=.62)
    for key, text in [("bijan-bowen", "Bee-zhahn Bowen!"), ("elon-musk", "Elon Musk!")]:
        render([(root / key / "name.mp3", text)], seed=5, max_tokens=60, temperature=.6)
    render([(None, "Scam. Altman!"), (None, "Scam Alt-man!"), (None, "Scam Alt Mann!"),
            (root / "scam-altman/name.mp3", "Scam Ault-man!"),
            (None, "Scam Allt Mann!"), (None, "Scam Alt Man!")],
           seed=32, max_tokens=65, temperature=.62)


def intro_calls(render):
    root = Path(__file__).resolve().parent / "intro"
    render([(root / "unsupervised.mp3", "Unsupervised Interactive Studios!"),
            (root / "overcommit.mp3", "Overcommit!"),
            (root / "artificial-belligerence.mp3", "Artificial Belligerence!")],
           seed=5, max_tokens=100, temperature=.62)


def generate(group="stages"):
    groups = {"stages": stage_calls, "names": roster_calls, "intro": intro_calls}
    with TemporaryDirectory() as temp:
        reference, take = (Path(temp) / name for name in ("reference.wav", "take.wav"))
        make_reference(reference)
        model = load_model(MODEL, revision=REVISION)

        def render(batch, seed, max_tokens, temperature):
            mx.random.seed(seed)
            for result in model.batch_generate(
                [phrase for _, phrase in batch], lang_code="english",
                ref_audio=str(reference), ref_text=TRANSCRIPT,
                max_tokens=max_tokens, temperature=temperature,
            ):
                dest, _ = batch[result.sequence_idx]
                if dest is not None:
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    write(take, np.array(result.audio, dtype=np.float32), result.sample_rate)
                    encode(take, dest)

        for build in (groups.values() if group == "all" else [groups[group]]):
            build(render)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--group", choices=["stages", "names", "intro", "all"], default="stages")
    generate(parser.parse_args().group)
