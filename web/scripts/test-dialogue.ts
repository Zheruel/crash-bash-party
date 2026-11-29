// Regression checks for long spoken reactions overlapping short disc cue slots.
import assert from 'node:assert/strict';
import { DialogueMix, Speech, speechType } from '../client/shell/dialogueMix';

const gainNode = () => ({
  gain: { value: 1, cancelScheduledValues() {}, setTargetAtTime() {} },
  connect() {},
});
const clock = { currentTime: 4, createGain: gainNode };
const mix = new DialogueMix(clock as unknown as AudioContext, gainNode() as unknown as AudioNode);

const cuts: number[] = [];
function line(priority: Speech, start: number, end: number) {
  return mix.reserve({ priority, start, end, cut: at => cuts.push(at) });
}
assert(line(Speech.Movement, 4, 5));
assert(line(Speech.Hit, 4.1, 5.8));
assert.deepEqual(cuts, [4.1]);
assert.equal(line(Speech.Hit, 4.4, 5.4), undefined);
assert(line(Speech.Lead, 4.6, 6.6));
assert.equal(line(Speech.Movement, 4.7, 5.5), undefined);
assert(line(Speech.Announcer, 5, 6.213));
assert.deepEqual(cuts, [4.1, 4.6, 5]);
// The 31-tick reaction slot precedes the end of the recorded “Wins”.
const reaction = mix.afterAnnouncer(5 + 31 / 30);
assert(Math.abs(reaction - 6.238) < 1e-9);
assert(line(Speech.Result, reaction, reaction + 3));
mix.clear();

// Four countdown sounds may all be reserved during the rules card.
for (let start = 10; start < 14; start++) assert(line(Speech.Announcer, start, start + .6));
assert.equal(line(Speech.Hit, 10.3, 11.2), undefined);
assert.equal(speechType('sfx/0277/10.mp3'), Speech.Announcer);
assert.equal(speechType('sfx/0277/5.mp3'), undefined); // time-up horn
console.log('PASS dialogue priorities, winner tail and scheduled countdown');
