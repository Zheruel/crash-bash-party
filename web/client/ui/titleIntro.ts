import type { MenuPad } from './menuPad';
import { sfx } from '../shell/sound';
import { VOICE_VOL } from '../shell/voice';
import film from './img/title-intro.mp4';
import poster from './img/title-intro.webp';

/** Warm the party title sequence while the roster loads. The menu takes over after the last frame. */
export function titleIntro(host: HTMLElement, menuPad: MenuPad) {
  const screen = document.createElement('dialog');
  screen.className = 'splash';
  screen.id = 'splash';
  screen.setAttribute('aria-label', 'Crash Bash: Artificial Belligerence');
  const presenter = document.createElement('span');
  presenter.className = 'intro-presenter';
  presenter.textContent = 'The Last Remaining Angel Investor';
  const art = document.createElement('img');
  art.src = poster;
  art.alt = '';
  const video = document.createElement('video');
  video.preload = 'auto';
  video.playsInline = true;
  video.disablePictureInPicture = true;
  video.setAttribute('aria-label', 'The Last Remaining Angel Investor presents Unsupervised Interactive Studios and Overcommit. The announcer calls “Crash Bash! Artificial Belligerence!” before the training vortex.');
  video.src = film;
  const status = document.createElement('span');
  status.className = 'intro-prompt gt or';
  status.setAttribute('role', 'status');
  status.textContent = 'Loading';
  const action = document.createElement('button');
  action.className = 'intro-prompt mi';
  action.type = 'button';
  action.hidden = true;
  screen.append(presenter, art, video, status, action);
  host.append(screen);
  screen.showModal();
  screen.oncancel = e => e.preventDefault();

  return async () => {
    video.volume = sfx.effectVolume(VOICE_VOL);
    video.muted = sfx.muted || video.volume === 0;
    status.remove();
    action.hidden = false;
    action.textContent = 'Skip intro';
    action.focus({ preventScroll: true });
    let timer = 0;
    let poll = 0;
    await new Promise<void>(finish => {
      let waiting = false;
      const watchForStall = () => {
        clearTimeout(timer);
        timer = window.setTimeout(finish, 8000);
      };
      const play = (gesture: boolean) => {
        waiting = false;
        action.textContent = 'Skip intro';
        watchForStall();
        void video.play().catch((error: DOMException) => {
          if (error.name !== 'NotAllowedError') { finish(); return; }
          if (gesture) {
            // Some browsers accept gamepad input without granting audible autoplay.
            video.muted = true;
            void video.play().catch(finish);
            return;
          }
          window.clearTimeout(timer);
          waiting = true;
          action.textContent = 'Press Start';
        });
      };
      video.onplaying = () => {
        clearTimeout(timer);
        screen.classList.add('playing');
        sfx.unlock();
        sfx.music('title', 'intro');
      };
      video.onwaiting = watchForStall;
      video.onended = video.onerror = () => finish();
      screen.onclose = () => finish();
      screen.oncancel = e => { e.preventDefault(); finish(); };
      action.onclick = () => {
        sfx.unlock();
        if (waiting) play(true);
        else finish();
      };
      const pad = (now: number) => {
        menuPad.update(now, true);
        poll = requestAnimationFrame(pad);
      };
      poll = requestAnimationFrame(pad);
      if (video.muted && !sfx.muted && sfx.vol.music > 0 && !navigator.userActivation?.hasBeenActive) {
        waiting = true;
        action.textContent = 'Press Start';
      } else play(false);
    });
    cancelAnimationFrame(poll);
    clearTimeout(timer);
    video.onplaying = video.onwaiting = video.onended = video.onerror = null;
    video.pause();
    screen.close();
    screen.remove();
    video.removeAttribute('src');
    video.load();
  };
}
