import potato from '../../assets/audio/potato-quotes.json';
import tibo from '../../assets/audio/tibo-quotes.json';
import dario from '../../assets/audio/dario-quotes.json';
import jensen from '../../assets/audio/jensen-quotes.json';
import sam from '../../assets/audio/sam-quotes.json';
import tate from '../../assets/audio/tate-quotes.json';
import bijan from '../../assets/audio/bijan-quotes.json';
import elon from '../../assets/audio/elon-quotes.json';

export interface VoiceTake { file: string; cues: number[]; synthetic?: boolean }
export const characterTakes: Readonly<Record<string, VoiceTake[]>> = {
  'potato': potato.takes,
  'tibo': tibo.takes,
  'dario-asmodeus': dario.takes,
  'jensen-hoard': jensen.takes,
  'scam-altman': sam.takes,
  'top-g': tate.takes,
  'bijan-bowen': bijan.takes,
  'elon-musk': elon.takes,
};
