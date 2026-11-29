"""Cut Top G's cues from Tate's Reuniting the World and Learning the Fastest Way episodes."""
import argparse
import json
from pathlib import Path

from cut_voice_quotes import AUDIO, cut


if __name__ == '__main__':
    manifest = json.loads((AUDIO / 'tate-quotes.json').read_text())
    parser = argparse.ArgumentParser(description=__doc__)
    for key, episode in manifest['recordings'].items():
        parser.add_argument('--' + key, type=Path, required=True, help=episode['title'])
    sources = vars(parser.parse_args())
    for take in manifest['takes']:
        cut(sources[take['recording']], take)
