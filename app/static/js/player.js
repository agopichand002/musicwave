class MusicWavePlayer {
  constructor(audioEl, songs, callbacks = {}) {
    this.audio = audioEl;
    this.songs = songs;
    this.currentIndex = 0;
    this.isPlaying = false;
    this.isShuffle = false;
    this.repeatMode = 'off'; // 'off' | 'all' | 'one'
    this.onTrackChange = callbacks.onTrackChange || (() => {});
    this.onStateChange = callbacks.onStateChange || (() => {});

    const savedVol = parseFloat(localStorage.getItem('mw_volume'));
    this.audio.volume = Number.isFinite(savedVol) ? savedVol : 0.8;

    this.bindAudioEvents();
  }

  bindAudioEvents() {
    this.audio.addEventListener('timeupdate', () => {
      this.onStateChange({
        currentTime: this.audio.currentTime,
        duration: this.audio.duration || 0,
        isPlaying: this.isPlaying
      });
    });

    this.audio.addEventListener('loadedmetadata', () => {
      this.onStateChange({
        currentTime: this.audio.currentTime,
        duration: this.audio.duration || 0,
        isPlaying: this.isPlaying
      });
    });

    this.audio.addEventListener('ended', () => {
      if (this.repeatMode === 'one') {
        this.audio.currentTime = 0;
        this.audio.play();
      } else {
        this.next(true);
      }
    });
  }

  loadTrack(index, autoPlay = false) {
    if (index < 0 || index >= this.songs.length) return;
    this.currentIndex = index;
    const song = this.songs[index];
    this.audio.src = song.src;
    this.onTrackChange(song, index);
    if (autoPlay) {
      this.audio.play().then(() => {
        this.isPlaying = true;
        this.onStateChange({ currentTime: 0, duration: this.audio.duration || 0, isPlaying: true });
      }).catch(() => {});
    }
  }

  togglePlay() {
    if (!this.audio.src) {
      this.loadTrack(this.currentIndex, true);
      return;
    }
    if (this.audio.paused) {
      this.audio.play().then(() => {
        this.isPlaying = true;
        this.onStateChange({ currentTime: this.audio.currentTime, duration: this.audio.duration || 0, isPlaying: true });
      }).catch(() => {});
    } else {
      this.audio.pause();
      this.isPlaying = false;
      this.onStateChange({ currentTime: this.audio.currentTime, duration: this.audio.duration || 0, isPlaying: false });
    }
  }

  next(fromEnded = false) {
    if (this.isShuffle) {
      const nextIdx = Math.floor(Math.random() * this.songs.length);
      this.loadTrack(nextIdx, true);
      return;
    }
    if (this.currentIndex < this.songs.length - 1) {
      this.loadTrack(this.currentIndex + 1, true);
    } else if (this.repeatMode === 'all' || !fromEnded) {
      this.loadTrack(0, true);
    } else {
      this.isPlaying = false;
      this.onStateChange({ currentTime: 0, duration: this.audio.duration || 0, isPlaying: false });
    }
  }

  prev() {
    if (this.audio.currentTime > 3) {
      this.audio.currentTime = 0;
      return;
    }
    const prevIdx = (this.currentIndex - 1 + this.songs.length) % this.songs.length;
    this.loadTrack(prevIdx, true);
  }

  toggleShuffle() {
    this.isShuffle = !this.isShuffle;
    return this.isShuffle;
  }

  toggleRepeat() {
    const modes = ['off', 'all', 'one'];
    this.repeatMode = modes[(modes.indexOf(this.repeatMode) + 1) % modes.length];
    return this.repeatMode;
  }

  setVolume(val) {
    this.audio.volume = val;
    this.audio.muted = val === 0;
    localStorage.setItem('mw_volume', String(val));
  }

  toggleMute() {
    this.audio.muted = !this.audio.muted;
    return this.audio.muted;
  }

  seek(percent) {
    if (!this.audio.duration) return;
    this.audio.currentTime = (percent / 100) * this.audio.duration;
  }

  static formatTime(sec) {
    if (!Number.isFinite(sec) || sec < 0) return '0:00';
    const m = Math.floor(sec / 60);
    const s = Math.floor(sec % 60);
    return `${m}:${s < 10 ? '0' : ''}${s}`;
  }
}
