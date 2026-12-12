const CATEGORIES = [
  'All',
  'Classical',
  'Melody',
  'Romantic',
  'Folk',
  'Devotional',
  'Sad Songs',
  'Party Songs',
  'Pop',
  'Rock',
  'Hip-Hop',
  'Jazz',
  'Instrumental',
  'Lofi',
  'Old Classics',
  'Electronic',
  'Workout',
  'Chillout',
  'Wedding Songs',
  'Motivation Songs',
  'Trending Songs'
];

const LANGUAGES = ['All', 'Telugu', 'Hindi', 'Tamil', 'English', 'Malayalam', 'Kannada'];

let SONGS = [];
let FAVORITE_IDS = [];
let PLAYLISTS = [];
let RECENT_SONGS = [];
let CURRENT_USER = null;

let currentView = 'home';
let activeCategory = 'All';
let activeLanguage = 'All';
let searchQuery = '';
let isSearching = false;
let searchDebounceTimer = null;
let modalSongId = null;

const getSearchHistory = () => JSON.parse(localStorage.getItem('mw_search_history') || '[]');
const pushSearchHistory = (term) => {
  const clean = term.trim();
  if (!clean) return;
  const hist = [clean, ...getSearchHistory().filter(t => t.toLowerCase() !== clean.toLowerCase())].slice(0, 6);
  localStorage.setItem('mw_search_history', JSON.stringify(hist));
};

const csrfToken = () => document.querySelector('meta[name="csrf-token"]')?.content || '';

async function apiFetch(url, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (options.method && options.method !== 'GET' && !(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
    headers['X-CSRFToken'] = csrfToken();
  } else if (options.method && options.method !== 'GET') {
    headers['X-CSRFToken'] = csrfToken();
  }
  return fetch(url, { ...options, headers });
}

function showToast(msg) {
  const container = document.getElementById('toastContainer');
  const toast = document.createElement('div');
  toast.className = 'toast';
  toast.textContent = msg;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), 2600);
}

const audioEl = document.getElementById('audioElement');
let player = null;

async function initApp() {
  const [songsRes, authRes] = await Promise.all([
    apiFetch('/api/songs'),
    apiFetch('/api/auth/me')
  ]);
  const songsData = await songsRes.json();
  SONGS = songsData.songs || [];

  const authData = await authRes.json();
  CURRENT_USER = authData.authenticated ? authData.user : null;

  if (CURRENT_USER) {
    document.getElementById('userActions').innerHTML = `
      ${CURRENT_USER.is_admin ? '<a href="/admin" class="btn btn-glass">⚙ Admin</a>' : ''}
      <a href="/profile" class="btn btn-glass">👤 ${CURRENT_USER.name}</a>
    `;
    document.getElementById('sidebarAuthLink').textContent = '✅ Signed In';
    await refreshUserLibrary();
  }

  player = new MusicWavePlayer(audioEl, SONGS, {
    onTrackChange: async (song) => {
      document.getElementById('playerCover').src = song.cover;
      document.getElementById('playerTitle').textContent = song.title;
      document.getElementById('playerArtist').textContent = song.is_preview
        ? `${song.artist} • Full-length playback is not available for this track.`
        : `${song.artist} • ${song.source_provider || 'Local'}`;
      updatePlayerFavBtn(song.id);
      if (CURRENT_USER) {
        await apiFetch(`/api/songs/${song.id}/play`, { method: 'POST' });
        await refreshRecent();
        if (currentView === 'recent') renderView();
      }
    },
    onStateChange: ({ currentTime, duration, isPlaying }) => {
      document.getElementById('playPauseBtn').textContent = isPlaying ? '⏸' : '▶';
      document.getElementById('playerCover').classList.toggle('spinning', isPlaying);
      document.getElementById('eqBars')?.classList.toggle('playing', isPlaying);
      document.getElementById('currentTime').textContent = MusicWavePlayer.formatTime(currentTime);
      document.getElementById('totalDuration').textContent = MusicWavePlayer.formatTime(duration);
      const pct = duration ? (currentTime / duration) * 100 : 0;
      document.getElementById('progressBar').value = pct;
    }
  });

  if (SONGS.length) {
    player.loadTrack(0, false);
  }
  renderView();
}

async function refreshUserLibrary() {
  if (!CURRENT_USER) return;
  const [favRes, plRes, recRes] = await Promise.all([
    apiFetch('/api/favorites'),
    apiFetch('/api/playlists'),
    apiFetch('/api/songs/recent')
  ]);
  if (favRes.ok) FAVORITE_IDS = (await favRes.json()).song_ids || [];
  if (plRes.ok) PLAYLISTS = (await plRes.json()).playlists || [];
  if (recRes.ok) RECENT_SONGS = (await recRes.json()).songs || [];
}

async function refreshRecent() {
  if (!CURRENT_USER) return;
  const res = await apiFetch('/api/songs/recent');
  if (res.ok) RECENT_SONGS = (await res.json()).songs || [];
}

function updatePlayerFavBtn(songId) {
  const btn = document.getElementById('playerFavBtn');
  const liked = FAVORITE_IDS.includes(songId);
  btn.textContent = liked ? '♥' : '♡';
  btn.classList.toggle('liked', liked);
}

window.toggleFavorite = async (songId) => {
  if (!CURRENT_USER) {
    showToast('Please login to save favorites');
    return;
  }
  const res = await apiFetch(`/api/favorites/${songId}`, { method: 'POST' });
  if (res.ok) {
    const data = await res.json();
    showToast(data.message);
    await refreshUserLibrary();
    if (SONGS[player.currentIndex]) updatePlayerFavBtn(SONGS[player.currentIndex].id);
    renderView();
  }
};

window.playSongById = (songId) => {
  const idx = SONGS.findIndex(s => String(s.id) === String(songId));
  if (idx !== -1 && player) {
    player.loadTrack(idx, true);
  }
};

function createSongCardHTML(song) {
  const isFav = !String(song.id).startsWith('itunes_') && FAVORITE_IDS.includes(song.id);
  const favBtn = String(song.id).startsWith('itunes_')
    ? ''
    : `<button class="icon-btn ${isFav ? 'liked' : ''}" onclick="toggleFavorite(${song.id})" title="Favorite">${isFav ? '♥' : '♡'}</button>
       <button class="icon-btn" onclick="openPlaylistModal(${song.id})" title="Add to Playlist">＋</button>`;
  return `
    <article class="song-card">
      <div class="song-cover-wrap">
        <img src="${song.cover}" alt="${song.title}" loading="lazy" onerror="this.onerror=null;this.src='/static/images/default-cover.svg';" />
        <button class="play-overlay-btn" onclick="playSongById('${song.id}')" title="Play ${song.title}">▶</button>
      </div>
      <div class="song-info">
        <h3>${song.title}</h3>
        <p>${song.artist}</p>
      </div>
      <div class="song-meta">
        <span class="category-tag">${song.source_provider || 'Local'} • ${song.is_preview ? '30s Preview' : 'Full Track'}</span>
        <div class="card-actions">${favBtn}</div>
      </div>
    </article>
  `;
}

function renderView() {
  const container = document.getElementById('viewContainer');

  if (currentView === 'home') {
    const filtered = activeCategory === 'All' ? SONGS : SONGS.filter(s =>
      (s.category || '').toLowerCase().includes(activeCategory.toLowerCase()) ||
      (s.genre || '').toLowerCase().includes(activeCategory.toLowerCase())
    );
    container.innerHTML = `
      <div class="hero-banner">
        <div>
          <span class="hero-badge">Now Streaming</span>
          <h1>Feel Every Beat on MusicWave</h1>
          <p>Stream Telugu, Hindi, Tamil, English, Malayalam, and Kannada hits powered by Flask &amp; iTunes Music API.</p>
          <button class="btn btn-primary" onclick="playSongById('${SONGS[0]?.id || 1}')">▶ Play Featured Mix</button>
        </div>
      </div>
      <div class="category-pills">
        ${LANGUAGES.map(lang => `<button class="pill-btn ${lang === activeLanguage ? 'active' : ''}" onclick="setLanguage('${lang}')">🌐 ${lang}</button>`).join('')}
      </div>
      <div class="category-pills">
        ${CATEGORIES.map(cat => `<button class="pill-btn ${cat === activeCategory ? 'active' : ''}" onclick="setCategory('${cat}')">${cat}</button>`).join('')}
      </div>
      <div class="section-header">
        <h2>${activeCategory === 'All' ? 'Featured Tracks' : activeCategory}</h2>
      </div>
      ${isSearching ? '<div class="spinner"></div>' : `<div class="songs-grid">${filtered.map(createSongCardHTML).join('')}</div>`}
    `;
  } else if (currentView === 'explore') {
    const filtered = activeCategory === 'All' ? SONGS : SONGS.filter(s =>
      (s.category || '').toLowerCase().includes(activeCategory.toLowerCase()) ||
      (s.genre || '').toLowerCase().includes(activeCategory.toLowerCase())
    );
    container.innerHTML = `
      <div class="section-header"><h2>Explore All Categories</h2></div>
      <div class="category-pills">
        ${LANGUAGES.map(lang => `<button class="pill-btn ${lang === activeLanguage ? 'active' : ''}" onclick="setLanguage('${lang}')">🌐 ${lang}</button>`).join('')}
      </div>
      <div class="category-pills">
        ${CATEGORIES.map(cat => `<button class="pill-btn ${cat === activeCategory ? 'active' : ''}" onclick="setCategory('${cat}')">${cat}</button>`).join('')}
      </div>
      ${isSearching ? '<div class="spinner"></div>' : `<div class="songs-grid">${filtered.map(createSongCardHTML).join('')}</div>`}
    `;
  } else if (currentView === 'search') {
    const hist = getSearchHistory();
    const histHTML = hist.length
      ? `<div class="history-chips">${hist.map(h => `<button class="history-chip" onclick="applySearchHistory('${h.replace(/'/g, "\\'")}')">🕒 ${h}</button>`).join('')}</div>`
      : '';
    container.innerHTML = `
      <div class="section-header"><h2>Search Results ${searchQuery ? `for "${searchQuery}"` : ''}</h2></div>
      ${histHTML}
      ${isSearching ? '<div class="spinner"></div>' : (SONGS.length ? `<div class="songs-grid">${SONGS.map(createSongCardHTML).join('')}</div>` : `<div class="empty-state">No songs matched "${searchQuery}". Try another title, artist, album, or language.</div>`)}
    `;
  } else if (currentView === 'favorites') {
    if (!CURRENT_USER) {
      container.innerHTML = `<div class="empty-state">Please <a href="/login" style="color:var(--neon-green-bright);">login</a> to view your Favorites.</div>`;
      return;
    }
    const favSongs = SONGS.filter(s => FAVORITE_IDS.includes(s.id));
    container.innerHTML = `
      <div class="section-header"><h2>Your Favorites (${favSongs.length})</h2></div>
      ${favSongs.length ? `<div class="songs-grid">${favSongs.map(createSongCardHTML).join('')}</div>` : `<div class="empty-state">No favorite songs yet. Click ♡ on any track.</div>`}
    `;
  } else if (currentView === 'recent') {
    if (!CURRENT_USER) {
      container.innerHTML = `<div class="empty-state">Please <a href="/login" style="color:var(--neon-green-bright);">login</a> to track your Recently Played history.</div>`;
      return;
    }
    container.innerHTML = `
      <div class="section-header"><h2>Recently Played</h2></div>
      ${RECENT_SONGS.length ? `<div class="songs-grid">${RECENT_SONGS.map(createSongCardHTML).join('')}</div>` : `<div class="empty-state">Play any song to start building your listening history.</div>`}
    `;
  } else if (currentView === 'playlists') {
    if (!CURRENT_USER) {
      container.innerHTML = `<div class="empty-state">Please <a href="/login" style="color:var(--neon-green-bright);">login</a> to create and manage playlists.</div>`;
      return;
    }
    container.innerHTML = `
      <div class="section-header"><h2>Your Playlists</h2></div>
      <div class="playlist-create-bar">
        <input type="text" id="newPlaylistName" placeholder="Enter new playlist name..." />
        <button class="btn btn-primary" onclick="createPlaylistFromInput()">+ Create Playlist</button>
      </div>
      ${PLAYLISTS.length ? PLAYLISTS.map(pl => `
        <div class="playlist-card">
          <div class="playlist-header">
            <h3>🎶 ${pl.name} (${pl.songs.length} songs)</h3>
            <button class="btn btn-glass" onclick="deletePlaylist(${pl.id})">Delete</button>
          </div>
          ${(pl.song_details || []).length ? pl.song_details.map(s => `
            <div class="playlist-song-row">
              <span><strong>${s.title}</strong> — ${s.artist}</span>
              <div style="display:flex;gap:8px;">
                <button class="icon-btn" onclick="playSongById(${s.id})" title="Play">▶</button>
                <button class="icon-btn" onclick="removeSongFromPlaylist(${pl.id}, ${s.id})" title="Remove">✕</button>
              </div>
            </div>
          `).join('') : '<p style="color:var(--text-muted);font-size:0.88rem;">No songs in this playlist yet.</p>'}
        </div>
      `).join('') : '<div class="empty-state">No playlists yet. Create one above!</div>'}
    `;
  }
}

window.setCategory = async (cat) => {
  activeCategory = cat;
  if (cat !== 'All' || activeLanguage !== 'All') {
    await fetchSongsFromAPI(searchQuery, activeLanguage, cat);
  } else {
    renderView();
  }
};

window.setLanguage = async (lang) => {
  activeLanguage = lang;
  await fetchSongsFromAPI(searchQuery, lang, activeCategory);
};

window.applySearchHistory = (term) => {
  const input = document.getElementById('globalSearchInput');
  input.value = term;
  input.dispatchEvent(new Event('input'));
};

async function fetchSongsFromAPI(q = '', lang = 'All', cat = 'All') {
  isSearching = true;
  renderView();
  const params = new URLSearchParams();
  if (q.trim()) params.set('q', q.trim());
  if (lang && lang !== 'All') params.set('language', lang);
  if (cat && cat !== 'All' && !q.trim()) params.set('q', cat);

  try {
    const res = await apiFetch(`/api/songs?${params.toString()}`);
    const data = await res.json();
    SONGS = data.songs || [];
    if (player) player.songs = SONGS;
    if (data.api_error) showToast('Showing local library (API offline)');
  } catch {
    showToast('Network error while searching');
  } finally {
    isSearching = false;
    renderView();
  }
}

window.createPlaylistFromInput = async () => {
  const input = document.getElementById('newPlaylistName');
  const name = input.value.trim();
  if (!name) return showToast('Please enter a playlist name');
  const res = await apiFetch('/api/playlists', { method: 'POST', body: JSON.stringify({ name }) });
  if (res.ok) {
    showToast(`Created playlist "${name}"`);
    await refreshUserLibrary();
    renderView();
  }
};

window.deletePlaylist = async (plId) => {
  const res = await apiFetch(`/api/playlists/${plId}`, { method: 'DELETE' });
  if (res.ok) {
    showToast('Playlist deleted');
    await refreshUserLibrary();
    renderView();
  }
};

window.removeSongFromPlaylist = async (plId, songId) => {
  const res = await apiFetch(`/api/playlists/${plId}/songs/${songId}`, { method: 'DELETE' });
  if (res.ok) {
    await refreshUserLibrary();
    renderView();
  }
};

window.openPlaylistModal = (songId) => {
  if (!CURRENT_USER) {
    showToast('Please login to use playlists');
    return;
  }
  modalSongId = songId;
  const modal = document.getElementById('playlistModal');
  const list = document.getElementById('modalPlaylistList');
  list.innerHTML = PLAYLISTS.length
    ? PLAYLISTS.map(pl => `<button class="btn btn-glass" style="justify-content:space-between;" onclick="addSongToPlaylist(${pl.id})"><span>${pl.name}</span><span>${pl.songs.length} songs</span></button>`).join('')
    : '<p style="color:var(--text-muted);font-size:0.88rem;">No playlists yet. Create one below:</p>';
  modal.classList.add('open');
};

window.addSongToPlaylist = async (plId) => {
  const res = await apiFetch(`/api/playlists/${plId}/songs`, {
    method: 'POST',
    body: JSON.stringify({ song_id: modalSongId })
  });
  if (res.ok) {
    showToast('Added to playlist');
    await refreshUserLibrary();
    document.getElementById('playlistModal').classList.remove('open');
    if (currentView === 'playlists') renderView();
  }
};

document.querySelectorAll('.nav-btn[data-view]').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.nav-btn[data-view]').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    currentView = btn.dataset.view;
    document.getElementById('sidebar').classList.remove('open');
    renderView();
  });
});

document.getElementById('globalSearchInput').addEventListener('input', (e) => {
  searchQuery = e.target.value;
  document.getElementById('clearSearchBtn')?.classList.toggle('visible', searchQuery.length > 0);
  currentView = 'search';
  document.querySelectorAll('.nav-btn[data-view]').forEach(b => b.classList.toggle('active', b.dataset.view === 'search'));
  clearTimeout(searchDebounceTimer);
  searchDebounceTimer = setTimeout(() => {
    if (searchQuery.trim()) pushSearchHistory(searchQuery);
    fetchSongsFromAPI(searchQuery, activeLanguage, activeCategory);
  }, 300);
});

document.getElementById('clearSearchBtn')?.addEventListener('click', () => {
  const input = document.getElementById('globalSearchInput');
  input.value = '';
  searchQuery = '';
  document.getElementById('clearSearchBtn').classList.remove('visible');
  fetchSongsFromAPI('', activeLanguage, activeCategory);
});

document.getElementById('mobileMenuBtn').addEventListener('click', () => {
  document.getElementById('sidebar').classList.toggle('open');
});

document.getElementById('playPauseBtn').addEventListener('click', () => player && player.togglePlay());
document.getElementById('nextBtn').addEventListener('click', () => player && player.next());
document.getElementById('prevBtn').addEventListener('click', () => player && player.prev());
document.getElementById('shuffleBtn').addEventListener('click', (e) => {
  if (!player) return;
  const active = player.toggleShuffle();
  e.currentTarget.classList.toggle('active', active);
  showToast(active ? 'Shuffle On' : 'Shuffle Off');
});
document.getElementById('repeatBtn').addEventListener('click', (e) => {
  if (!player) return;
  const mode = player.toggleRepeat();
  e.currentTarget.classList.toggle('active', mode !== 'off');
  e.currentTarget.textContent = mode === 'one' ? '🔂' : '🔁';
  showToast(`Repeat: ${mode.toUpperCase()}`);
});
document.getElementById('progressBar').addEventListener('input', (e) => player && player.seek(parseFloat(e.target.value)));
document.getElementById('volumeBar').addEventListener('input', (e) => player && player.setVolume(parseFloat(e.target.value)));
document.getElementById('muteBtn').addEventListener('click', (e) => {
  if (!player) return;
  const muted = player.toggleMute();
  e.currentTarget.textContent = muted ? '🔇' : '🔊';
});
document.getElementById('playerFavBtn').addEventListener('click', () => {
  if (SONGS[player?.currentIndex]) toggleFavorite(SONGS[player.currentIndex].id);
});

document.getElementById('closeModalBtn').addEventListener('click', () => {
  document.getElementById('playlistModal').classList.remove('open');
});

document.getElementById('modalCreatePlaylistBtn').addEventListener('click', async () => {
  const input = document.getElementById('modalNewPlaylistInput');
  const name = input.value.trim();
  if (!name) return;
  const res = await apiFetch('/api/playlists', { method: 'POST', body: JSON.stringify({ name }) });
  if (res.ok) {
    const pl = (await res.json()).playlist;
    await apiFetch(`/api/playlists/${pl.id}/songs`, {
      method: 'POST',
      body: JSON.stringify({ song_id: modalSongId })
    });
    input.value = '';
    document.getElementById('playlistModal').classList.remove('open');
    showToast(`Created "${name}" & added song`);
    await refreshUserLibrary();
    if (currentView === 'playlists') renderView();
  }
});

initApp();
