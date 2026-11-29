"""Cut the game cues from a local copy of interview EFTA01600824 (FFmpeg and NumPy)."""
import argparse
import json
from pathlib import Path

from cut_voice_quotes import AUDIO, cut


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('interview', type=Path)
    args = parser.parse_args()
    for take in json.loads((AUDIO / 'stein-quotes.json').read_text())['takes']:
        cut(args.interview, take)
