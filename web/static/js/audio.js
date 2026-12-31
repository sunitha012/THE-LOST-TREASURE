// Browser audio controller reusing existing /assets/audio/ WAV files.
// Automatically unlocks playback on the first touch/click (required on Android Chrome).

const SFX_FILES = {
  click: "/assets/audio/sfx/click.wav",
  clue: "/assets/audio/sfx/clue.wav",
  unlock: "/assets/audio/sfx/unlock.wav",
  error: "/assets/audio/sfx/error.wav",
  skip: "/assets/audio/sfx/skip.wav",
  complete: "/assets/audio/sfx/complete.wav",
};

class GameAudio {
  constructor() {
    this.musicVolume = 0.55;
    this.sfxVolume = 0.75;
    this.muted = false;
    this.unlocked = false;
    this.music = new Audio("/assets/audio/music/mystery_ambient.wav");
    this.music.loop = true;
    this.sfxPool = {};
    for (const [key, src] of Object.entries(SFX_FILES)) {
      const a = new Audio(src);
      a.preload = "auto";
      this.sfxPool[key] = a;
    }
    this.applyVolumes();
  }

  configure({ music_volume, sfx_volume, muted }) {
    if (typeof music_volume === "number") this.musicVolume = music_volume;
    if (typeof sfx_volume === "number") this.sfxVolume = sfx_volume;
    if (typeof muted === "boolean") this.muted = muted;
    this.applyVolumes();
  }

  applyVolumes() {
    this.music.volume = this.muted ? 0 : Math.max(0, Math.min(1, this.musicVolume));
    for (const s of Object.values(this.sfxPool)) {
      s.volume = this.muted ? 0 : Math.max(0, Math.min(1, this.sfxVolume));
    }
  }

  unlock() {
    if (this.unlocked) return;
    this.unlocked = true;
    if (!this.muted) {
      this.music.play().catch(() => {});
    }
  }

  playMusic() {
    if (!this.unlocked || this.muted) return;
    if (this.music.paused) {
      this.music.play().catch(() => {});
    }
  }

  stopMusic() {
    this.music.pause();
  }

  playSfx(name) {
    if (!this.unlocked || this.muted) return;
    const base = this.sfxPool[name];
    if (!base) return;
    try {
      const clone = base.cloneNode();
      clone.volume = Math.max(0, Math.min(1, this.sfxVolume));
      clone.play().catch(() => {});
    } catch {
      // Ignore autoplay rejections gracefully.
    }
  }
}

export const audio = new GameAudio();
