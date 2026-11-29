"""Render the scripted arcade voices on Apple Silicon with the generate_stage_voices environment.

Use --announcer for the scripted roster and Top G name calls. To rebuild a character, pass its
manifest key and the public interview audio identified in recordings.parody.
The manifest stores the reference excerpt and the spoken text for each clip.
"""
import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from generate_stage_voices import AUDIO, MODEL, REVISION, TRANSCRIPT, encode, load_model, make_reference, mx, np, write

NAMES = {'potato': 'Potato!', 'tibo': 'Tee-bo!', 'dario-asmodeus': 'Dario Asmodeus!', 'jensen-hoard': 'Jensen Hung!'}


def master(take, output):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(take), '-af',
                    'highpass=f=70,silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.018,'
                    'areverse,silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.065,areverse,'
                    'loudnorm=I=-15:TP=-1.2:LRA=6', '-ar', '24000', '-ac', '1', '-b:a', '64k',
                    '-metadata', 'artist=Crash Bash Party', '-metadata', 'comment=AI-generated fictional arcade parody',
                    str(output)], check=True)


def render(model, batch, language, reference, transcript, temp, announcer=False, seed=53):
    mx.random.seed(seed)
    for result in model.batch_generate([text for _, text in batch], lang_code=language,
                                       ref_audio=str(reference), ref_text=transcript,
                                       max_tokens=100, temperature=.62):
        dest, _ = batch[result.sequence_idx]
        dest.parent.mkdir(parents=True, exist_ok=True)
        take = temp / 'take.wav'
        write(take, np.array(result.audio, dtype=np.float32), result.sample_rate)
        if announcer:
            encode(take, dest)
        else:
            master(take, dest)
        print(dest.name, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--announcer', action='store_true')
    parser.add_argument('--key', choices=['sam', 'potato', 'tibo', 'dario', 'jensen'])
    parser.add_argument('--source', type=Path)
    parser.add_argument('--only', nargs='+', help='Render the specified take basenames with a fresh seed')
    parser.add_argument('--seed', type=int, default=53)
    args = parser.parse_args()
    if not args.announcer and not (args.key and args.source):
        parser.error('Choose --announcer or supply --key and --source.')
    model = load_model(MODEL, revision=REVISION)
    with TemporaryDirectory() as path:
        temp = Path(path)
        reference = temp / 'reference.wav'
        if args.announcer:
            make_reference(reference)
            batch = [(AUDIO/'sfx/custom'/key/'name.mp3', text) for key, text in NAMES.items()]
            render(model, batch, 'english', reference, TRANSCRIPT, temp, True, seed=5)
            # This two-syllable read keeps Tibo's French pronunciation in the English announcer bank.
            render(model, [(AUDIO/'sfx/custom/tibo/name.mp3', 'Tee bow!')],
                   'english', reference, TRANSCRIPT, temp, True, seed=31)
            render(model, [(AUDIO/'sfx/custom/jensen-hoard/name.mp3', NAMES['jensen-hoard'])],
                   'english', reference, TRANSCRIPT, temp, True, seed=38)
            render(model, [(AUDIO/'sfx/custom/top-g/name.mp3', 'Top G!')],
                   'english', reference, TRANSCRIPT, temp, True, seed=15)
            return
        bank = json.loads((AUDIO/f'{args.key}-quotes.json').read_text())
        meta = bank['recordings']['parody']
        ref = meta['reference']
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', str(ref['start']), '-i', str(args.source),
                        '-t', str(ref['end'] - ref['start']), '-ar', '24000', '-ac', '1', str(reference)], check=True)
        takes = [take for take in bank['takes'] if take.get('synthetic') and
                 (not args.only or Path(take['file']).stem in args.only)]
        lines = [(AUDIO/take['file'], take['text']) for take in takes if 'seed' not in take]
        for start in range(0, len(lines), 5):
            render(model, lines[start:start+5], meta['language'], reference, ref['text'], temp, seed=args.seed + start)
        # Approved solo retakes use their original seed and batch size.
        for take in takes:
            if 'seed' in take:
                render(model, [(AUDIO/take['file'], take['text'])], take.get('language', meta['language']), reference,
                       ref['text'], temp, seed=take['seed'])


if __name__ == '__main__':
    main()
