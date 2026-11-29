"""Build a standalone listening page from the MP3s, voice banks and pitch table used by the game."""
import base64
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
AUDIO = ROOT / 'assets/audio'
voices = json.loads((AUDIO/'voices.json').read_text())
banks = json.loads((AUDIO/'index.json').read_text())['sfx']['banks']
pitch = json.loads((AUDIO/'pitch.json').read_text())
media = {}


def audio(file, label, rate=1):
    if file not in media:
        data = (AUDIO/file).read_bytes()
        # Decode to measure audible duration, excluding MP3 encoder padding.
        raw = subprocess.check_output(['ffmpeg', '-loglevel', 'error', '-i', str(AUDIO/file),
                                       '-ac', '1', '-ar', '12000', '-f', 's16le', '-'])
        media[file] = dict(url='data:audio/mpeg;base64,' + base64.b64encode(data).decode(), seconds=len(raw)/24000)
    return dict(file=file, label=label, rate=rate)


def bank(family, cue, block=0):
    number = voices['families'][family][block]
    key = str(block*50+cue)
    file = voices['ids'][number].get(key)
    return audio(file, f'Disc bank {number} · cue {key}', pitch.get(number, {}).get(key, 1)) if file else None


def scenarios(manifest, name, announcer):
    quotes = json.loads((AUDIO / manifest).read_text())
    takes = {}
    for take in quotes['takes']:
        takes.setdefault(take['cue'], []).append(take)
    rows = []

    def cut(cue, index=0):
        take = takes[cue][index]
        recording = quotes['recordings'][take['recording']] if 'recording' in take else quotes
        return dict(**audio(take['file'], take['text']), source=recording['source'],
                    start=take['start'], end=take['end'])


    def row(group, name, custom, crash):
        rows.append(dict(group=group, name=name, custom=custom, crash=crash))


    def versus(group, name, cue, family='c', crash_cue=None):
        row(group, name, cut(cue), bank(family, crash_cue if crash_cue is not None else cue))


    for i in range(len(takes[2])):
        row('On foot', f'Taunt · take {i+1}', cut(2,i), bank('c',2))
        row('Crate Crush', f'Taunt · take {i+1}', cut(2,i), None)
        row('Roster & results', f'Character select · take {i+1}', cut(2,i),
            audio(banks['0273']['samples'][12]['file'], 'Title-screen confirm', pitch.get('0273', {}).get('910', 1)))
    row('Roster & results', 'Announcer name call', audio(announcer, f'{name} · announcer'), bank('c', 1))
    versus('Roster & results', 'Round victory', 7)
    row('Roster & results', 'Defeat or draw', None, None)
    for cue in range(3,7):
        versus('On foot', f'Hit · take {cue-2}', cue)
        versus('Tank Wars', f'Pilot hit · take {cue-2}', cue, 'tank')
    for cue, name in [(12,'Jump'),(13,'Land'),(14,'Crate Crush spin'),(15,'Pick up a crate'),(16,'Throw a crate')]:
        versus('On foot', name, cue, crash_cue=13 if cue==14 else cue)
    versus('Ring Ding', 'Spin attack', 14)
    versus('Pogo', 'Fire pickup', 16, 'a2')
    for cue, name in [(22,'Start dash'),(23,'Short call'),(24,'Mounted dash'),(26,'On-foot dash'),
                      (25,'Victory · first beat'),(26,'Victory · second beat')]:
        versus('Polar Push', name, cue, 'b', 24 if name=='Victory · second beat' else cue)
    row('Polar Push','Victory · third beat',cut(27),None)
    row('Splash Dash','Turbo',cut(24),audio('sfx/0173/18.mp3','Splash turbo',pitch.get('0173', {}).get(str(0x67d),1)))
    for cue in range(3,7):
        row('Splash Dash',f'Pilot hit · take {cue-2}',cut(cue),audio('sfx/0173/28.mp3','Splash hit',pitch.get('0173', {}).get(str(0x687),1)))
    for family,cue,name in [('c',10,'Left step'),('c',11,'Right step'),('c',17,'Hit landing'),
                            ('b',20,'Polar step A'),('b',21,'Polar step B')]:
        row('Foley',name,bank(family,cue,2),bank(family,cue))

    sources = [dict(title=recording['title'], url=recording['page']) for recording in quotes.get('recordings', {}).values()]
    if not sources:
        sources.append(dict(title='Epstein interview transcript', url=quotes['transcript']))
    return dict(rows=rows, sources=sources)


portraits={}
for char,path in [('stein','portraits/big-stein.png'),('tate','portraits/top-g.png'),('crash','textures/0130/tex107.png')]:
    data=subprocess.check_output(['magick',str(ROOT/'assets'/path),*(['-crop','56x38+0+0','+repage'] if char=='crash' else []),'-thumbnail','128x128>','-strip','png:-'])
    portraits[char]='data:image/png;base64,'+base64.b64encode(data).decode()
characters = {
    'tate': scenarios('tate-quotes.json', 'Top G', 'sfx/custom/top-g/name.mp3'),
    'stein': scenarios('stein-quotes.json', 'Big Stein', 'sfx/custom/big-stein.mp3'),
}
payload=dict(characters=characters,media=media,portraits=portraits)
template=Path(__file__).with_name('voice_review.html').read_text()
(AUDIO/'voice-review.html').write_text(template.replace('/* REVIEW_DATA */',json.dumps(payload,ensure_ascii=False,separators=(',',':'))))
