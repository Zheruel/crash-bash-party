"""Rebuild a character's in-game voice clips using its quote manifest and source recordings."""
import argparse
import json
import subprocess
from pathlib import Path

import numpy as np

AUDIO = Path(__file__).resolve().parents[1] / 'assets/audio'
RATE = 12000


def cut(source, take):
    raw = subprocess.check_output([
        'ffmpeg', '-v', 'error', '-ss', str(take['start']), '-i', str(source),
        '-t', str(take['end'] - take['start']), '-vn', '-ac', '1', '-ar', str(RATE),
        '-af', 'highpass=f=72,lowpass=f=5500,acompressor=threshold=0.18:ratio=3',
        '-f', 'f32le', '-',
    ])
    samples = np.frombuffer(raw, dtype='<f4').copy()
    envelope = np.sqrt(np.convolve(samples**2, np.ones(120)/120, mode='same'))
    active = envelope > max(.003, envelope.max() * .055)
    indices = np.flatnonzero(active)
    if not len(indices):
        raise ValueError(f"Empty take at {take['start']}")
    rms = np.sqrt(np.mean(samples[active]**2))
    samples = samples[max(0, indices[0]-60):indices[-1]+151]
    samples *= min(10**(take['level']/20) / rms, .90 / np.max(np.abs(samples)))
    samples[:48] *= np.linspace(0, 1, 48)
    samples[-84:] *= np.linspace(1, 0, 84)
    path = AUDIO / take['file']
    path.parent.mkdir(exist_ok=True, parents=True)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(RATE),
                    '-ac', '1', '-i', '-', '-c:a', 'libmp3lame', '-b:a', '40k', str(path)],
                   input=samples.astype('<f4').tobytes(), check=True)


if __name__ == '__main__':
    options = argparse.ArgumentParser(add_help=False)
    options.add_argument('--manifest', type=Path, default=AUDIO / 'tate-quotes.json',
                         help='character quote manifest, such as assets/audio/bijan-quotes.json')
    args, _ = options.parse_known_args()
    manifest = json.loads(args.manifest.read_text())
    parser = argparse.ArgumentParser(parents=[options], description='Cut character cues from source recordings.')
    excerpts = [take for take in manifest['takes'] if not take.get('synthetic')]
    for key in dict.fromkeys(take['recording'] for take in excerpts):
        parser.add_argument('--' + key, type=Path, required=True, help=manifest['recordings'][key]['title'])
    sources = vars(parser.parse_args())
    if not excerpts:
        parser.exit(message='All takes are cloned. Use tools/generate_parody_voices.py with the voice reference.\n')
    for take in excerpts:
        cut(sources[take['recording']], take)
