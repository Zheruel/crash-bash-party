"""Render the scripted arcade voices on Apple Silicon with the generate_stage_voices environment.

Use --announcer for the roster name calls. To rebuild a character, pass its
manifest key and the public interview audio identified in voiceReference or recordings.parody.
The manifest stores the reference excerpt, script and quotation provenance for each clip.
"""
import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from master_fighter_voices import master_pcm, pcm
from generate_stage_voices import AUDIO, MODEL, REVISION, generate, load_model, mx, np, write


def master(take, output, censor=None):
    filters = [
        'highpass=f=70',
        'silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.018',
        'areverse', 'silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.065', 'areverse',
    ]
    if censor:
        # Match the source broadcast edit. Times refer to the trimmed, unmastered line.
        start, end = censor
        fade = f'min(1,min((t-{start})/0.004,({end}-t)/0.004))'
        filters.append(f"aeval='if(between(t,{start},{end}),0.13*{fade}*sin(2*PI*1000*t),val(0))'")
    master_pcm(pcm(take, filters), output)


def render(model, batch, language, reference, transcript, temp, seed, selected=None):
    mx.random.seed(seed)
    lines = [take.get('spoken', take['text']) for take in batch]
    for result in model.batch_generate(lines, lang_code=language, ref_audio=str(reference), ref_text=transcript,
                                       max_tokens=100, temperature=.62):
        take = batch[result.sequence_idx]
        dest = AUDIO / take['file']
        if selected is not None and dest.stem not in selected:
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        wav = temp / 'take.wav'
        write(wav, np.array(result.audio, dtype=np.float32), result.sample_rate)
        master(wav, dest, take.get('censor'))
        print(dest.name, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--announcer', action='store_true')
    parser.add_argument('--key', choices=['sam', 'potato', 'tibo', 'dario', 'jensen', 'tate', 'bijan', 'elon'])
    parser.add_argument('--source', type=Path)
    parser.add_argument('--only', nargs='+', help='Render the specified take basenames')
    parser.add_argument('--seed', type=int, default=53)
    args = parser.parse_args()
    if not args.announcer and not (args.key and args.source):
        parser.error('Choose --announcer or supply --key and --source.')
    if args.announcer:
        generate("names")
        return
    model = load_model(MODEL, revision=REVISION)
    with TemporaryDirectory() as path:
        temp = Path(path)
        reference = temp / 'reference.wav'
        bank = json.loads((AUDIO/f'{args.key}-quotes.json').read_text())
        meta = bank.get('voiceReference') or bank['recordings']['parody']
        ref = meta['reference']
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', str(ref['start']), '-i', str(args.source),
                        '-t', str(ref['end'] - ref['start']), '-ar', '24000', '-ac', '1', str(reference)], check=True)
        takes = [take for take in bank['takes'] if take.get('synthetic')]
        selected = set(args.only) if args.only else {Path(take['file']).stem for take in takes}
        unknown = selected - {Path(take['file']).stem for take in takes}
        if unknown:
            parser.error('Unknown takes: ' + ', '.join(sorted(unknown)))
        # Quoted performances are a separate batch from scripted dialogue. A selective
        # rebuild keeps the original batch neighbours and seeds for repeatable timing.
        quotes = [take for take in takes if 'start' in take]
        scripts = [take for take in takes if 'start' not in take and 'seed' not in take]
        solo = [take for take in takes if 'seed' in take and Path(take['file']).stem in selected]
        regular = selected - {Path(take['file']).stem for take in solo}
        for group in (quotes, scripts):
            for start in range(0, len(group), 5):
                batch = group[start:start+5]
                if regular.intersection(Path(take['file']).stem for take in batch):
                    render(model, batch, meta['language'], reference, ref['text'], temp, args.seed + start, regular)
        for take in solo:
            render(model, [take], take.get('language', meta['language']), reference,
                   ref['text'], temp, take['seed'])



if __name__ == '__main__':
    main()
