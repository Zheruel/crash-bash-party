import type { MenuPad } from './menuPad';
import { sfx } from '../shell/sound';
import { VOICE_VOL } from '../shell/voice';
import film from './img/title-intro.mp4';
import poster from './img/title-intro.webp';

/** Play while the roster loads. Keep the dialog up until the menu can take focus. */
export async function titleIntro(host: HTMLElement, menuPad: MenuPad) {
  const screen = document.createElement('dialog');
  screen.className = 'splash';
  screen.id = 'splash';
  screen.setAttribute('aria-label', 'Crash Bash: Artificial Belligerence');
  const video = document.createElement('video');
  video.playsInline = true;
  video.disablePictureInPicture = true;
  video.poster = poster;
  video.setAttribute('aria-label', 'Crash Bash: Artificial Belligerence opening film');
  video.volume = sfx.effectVolume(VOICE_VOL);
  const muted = sfx.muted || video.volume === 0;
  video.muted = muted;

  const controls = document.createElement('div');
  controls.className = 'intro-controls';
  const action = document.createElement('button');
  action.className = 'mi';
  const skip = document.createElement('button');
  skip.className = 'mi';
  skip.textContent = 'Skip intro';
  controls.append(action, skip);
  screen.append(video, controls);
  host.append(screen);
  screen.showModal();

  let timer = 0;
  let poll = 0;
  let finished = false;
  let needsStart = true;
  await new Promise<void>(resolve => {
    const finish = () => { finished = true; resolve(); };
    const watchdog = () => {
      clearTimeout(timer);
      timer = window.setTimeout(finish, 8000);
    };
    const prompt = () => {
      clearTimeout(timer);
      needsStart = true;
      action.textContent = 'Play intro';
      action.hidden = false;
      action.focus({ preventScroll: true });
    };
    const play = async (gesture: boolean) => {
      needsStart = false;
      action.hidden = true;
      skip.focus({ preventScroll: true });
      watchdog();
      try {
        await video.play();
      } catch (error) {
        if (finished) return;
        if (!(error instanceof DOMException) || error.name !== 'NotAllowedError') { finish(); return; }
        if (gesture || video.muted) { prompt(); return; }
        video.muted = true;
        try { await video.play(); }
        catch { if (!finished) prompt(); return; }
      }
      if (finished) return;
      if (!gesture && !sfx.muted && (video.muted && !muted || sfx.vol.music > 0 && !navigator.userActivation?.hasBeenActive)) {
        action.textContent = 'Enable sound';
        action.hidden = false;
      }
      sfx.unlock();
      sfx.music('title', 'intro');
    };
    action.onclick = () => {
      sfx.unlock();
      video.muted = muted;
      if (needsStart) void play(true);
      else { action.hidden = true; skip.focus(); }
    };
    skip.onclick = () => { sfx.unlock(); finish(); };
    screen.oncancel = e => { e.preventDefault(); finish(); };
    screen.onclose = finish;
    video.onended = video.onerror = finish;
    let position = 0;
    video.ontimeupdate = () => {
      if (!needsStart && video.currentTime > position) {
        position = video.currentTime;
        watchdog();
      }
    };
    const pad = (now: number) => {
      menuPad.update(now, true);
      poll = requestAnimationFrame(pad);
    };
    poll = requestAnimationFrame(pad);
    video.preload = 'metadata';
    video.src = film;
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) prompt();
    else void play(false);
  });

  cancelAnimationFrame(poll);
  clearTimeout(timer);
  video.onended = video.onerror = video.ontimeupdate = null;
  video.pause();
  video.removeAttribute('src');
  video.load();
  controls.textContent = 'Loading';
  return () => { screen.close(); screen.remove(); };
}
