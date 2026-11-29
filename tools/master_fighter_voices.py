"""Master mono fighter dialogue to -16 LUFS with headroom for the game mix.

Run with no arguments to check every manifest. --apply remasters existing
outliers from the best available encoded asset. New TTS renders call
master_pcm() directly with uncompressed audio.
"""
import argparse
import json
import math
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


AUDIO = Path(__file__).resolve().parents[1] / 'assets/audio'
RATE = 24000
TARGET = -16.0
TOLERANCE = 0.85
MAX_TRUE_PEAK = -1.0
RAW = ['-f', 'f32le', '-ac', '1', '-ar', str(RATE)]


def pcm(path, filters=None):
    cmd = ['ffmpeg', '-v', 'error', '-i', str(path)]
    if filters:
        cmd.extend(['-af', ','.join(filters)])
    return subprocess.check_output([*cmd, *RAW, '-'])


def levels(samples):
    # Repeat the *decoded* utterance for enough 400 ms R128 gating blocks.
    # Padding a brief bark with silence understates how loud the speech is.
    size = len(samples) // 4
    if not size:
        raise ValueError('Empty dialogue clip')
    repeats = max(1, (2 * RATE + size - 1) // size)
    proc = subprocess.run(['ffmpeg', '-nostats', *RAW, '-i', '-', '-af',
                           'loudnorm=print_format=json', '-f', 'null', '-'],
                          input=samples * repeats, capture_output=True, check=True)
    log = proc.stderr.decode()
    report, _ = json.JSONDecoder().raw_decode(log[log.rindex('{'):])
    loudness, peak = float(report['input_i']), float(report['input_tp'])
    if not math.isfinite(loudness):
        raise ValueError('Dialogue has no measurable speech')
    return loudness, peak


def in_range(loudness, peak):
    return abs(TARGET - loudness) <= TOLERANCE and peak <= MAX_TRUE_PEAK


def master_pcm(samples, output):
    measured, _ = levels(samples)
    gain, ceiling = TARGET - measured, -2.2
    # Measure the actual encoded output. A limiter can reduce loudness, and
    # MP3 reconstruction can raise the true peak. Retry from the same PCM.
    with TemporaryDirectory(dir=output.parent) as d:
        temp = Path(d) / 'take.mp3'
        for _ in range(6):
            limit = 10 ** (ceiling / 20)
            filters = (f'volume={gain:.3f}dB,aresample=96000,'
                       f'alimiter=limit={limit:.5f}:attack=3:release=55:level=false:latency=true,'
                       f'aresample={RATE}')
            subprocess.run(['ffmpeg', '-y', '-v', 'error', *RAW, '-i', '-', '-af', filters,
                            '-c:a', 'libmp3lame', '-b:a', '96k', '-metadata', 'artist=Crash Bash Party',
                            '-metadata', 'comment=Synthesized arcade character voice', str(temp)],
                           input=samples, check=True)
            measured, peak = levels(pcm(temp))
            if in_range(measured, peak):
                temp.replace(output)
                return measured, peak
            gain += TARGET - measured
            if peak > MAX_TRUE_PEAK:
                ceiling -= peak - MAX_TRUE_PEAK + .2
    raise ValueError(f'{output}: {measured:.1f} LUFS, {peak:.1f} dBTP')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    outliers = []
    count = 0
    for path in sorted(AUDIO.glob('*-quotes.json')):
        for take in json.loads(path.read_text())['takes']:
            output = AUDIO / take['file']
            samples = pcm(output)
            loudness, peak = levels(samples)
            count += 1
            if not in_range(loudness, peak):
                if args.apply:
                    master_pcm(samples, output)
                else:
                    outliers.append(f'{output.name}: {loudness:.1f} LUFS, {peak:.1f} dBTP')
    if outliers:
        raise SystemExit('\n'.join(outliers))
    print(f'{count} clips within {TOLERANCE} LU of {TARGET} LUFS, true peaks <= {MAX_TRUE_PEAK} dBTP.')


if __name__ == '__main__':
    main()
