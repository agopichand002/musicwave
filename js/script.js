const CATEGORIES = [
  'All',
  'Telugu Songs',
  'Hindi Songs',
  'English Songs',
  'Tamil Songs',
  'Trending Songs',
  'Romantic Songs',
  'Melody Songs',
  'Sad Songs',
  'Party Songs',
  'Old Songs'
];

const SONGS = [
  { id: 1, title: 'Neon Devara', artist: 'Anirudh & DSP', category: 'Telugu Songs', cover: 'images/telugu-vibes.svg', src: 'songs/telugu-vibes.wav' },
  { id: 2, title: 'Raat Bhar', artist: 'Arijit & Pritam', category: 'Hindi Songs', cover: 'images/hindi-romance.svg', src: 'songs/hindi-romance.wav' },
  { id: 3, title: 'Midnight Pulse', artist: 'The Weeknd Vibe', category: 'English Songs', cover: 'images/english-pop.svg', src: 'songs/english-pop.wav' },
  { id: 4, title: 'Chennai Storm', artist: 'AR Rahman Style', category: 'Tamil Songs', cover: 'images/tamil-beats.svg', src: 'songs/tamil-beats.wav' },
  { id: 5, title: 'Electric Horizon', artist: 'Dua & Calvin', category: 'Trending Songs', cover: 'images/trending-1.svg', src: 'songs/trending-1.wav' },
  { id: 6, title: 'Velvet Moon', artist: 'Shreya & Armaan', category: 'Romantic Songs', cover: 'images/romantic-1.svg', src: 'songs/romantic-1.wav' },
  { id: 7, title: 'Rainy Evening', artist: 'Sid Sriram', category: 'Melody Songs', cover: 'images/melody-1.svg', src: 'songs/melody-1.wav' },
  { id: 8, title: 'Echoes of You', artist: 'Darshan Raval', category: 'Sad Songs', cover: 'images/sad-1.svg', src: 'songs/sad-1.wav' },
  { id: 9, title: 'Bassline Drop', artist: 'DJ Snake Vibe', category: 'Party Songs', cover: 'images/party-1.svg', src: 'songs/party-1.wav' },
  { id: 10, title: 'Golden 90s', artist: 'Kishore & Lata', category: 'Old Songs', cover: 'images/old-1.svg', src: 'songs/old-1.wav' },
  { id: 11, title: 'Samajavaragamana', artist: 'Sid & Thaman', category: 'Telugu Songs', cover: 'images/telugu-2.svg', src: 'songs/telugu-2.wav' },
  { id: 12, title: 'Kesariya Nights', artist: 'Arijit Singh', category: 'Hindi Songs', cover: 'images/hindi-2.svg', src: 'songs/hindi-2.wav' }
];

// State
let currentView = 'home';
let activeCategory = 'All';
let searchQuery = '';
let modalSongId = null;

const getFavorites = () => JSON.parse(localStorage.getItem('mw_favorites') || '[]');
const saveFavorites = (arr) => localStorage.setItem('mw_favorites', JSON.stringify(arr));

const getPlaylists = () => JSON.parse(localStorage.getItem('mw_playlists') || '[]');
const savePlaylists = (arr) => localStorage.setItem('mw_playlists', JSON.stringify(arr));

const getRecent = () => JSON.parse(localStorage.getItem('mw_recent') || '[]');
const pushRecent = (songId) => {
  let recent = getRecent().filter(id => id !== songId);
  recent.unshift(songId);
  recent = recent.slice(0, 15);
  localStorage.setItem('mw_recent', JSON.stringify(recent));
};

function showToast(msg) {
  const container = document.getElementById('toastContainer');
  const toast = document.createElement('div');
  toast.className = 'toast';
  toast.textContent = msg;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), 2600);
}

// Initialize Player
const audioEl = document.getElementById('audioElement');
const player = new MusicWavePlayer(audioEl, SONGS, {
  onTrackChange: (song) => {
    document.getElementById('playerCover').src = song.cover;
    document.getElementById('playerTitle').textContent = song.title;
    document.getElementById('playerArtist').textContent = song.artist;
    updatePlayerFavBtn(song.id);
    pushRecent(song.id);
    if (currentView === 'recent') renderView();
  },
  onStateChange: ({ currentTime, duration, isPlaying }) => {
    document.getElementById('playPauseBtn').textContent = isPlaying ? '⏸' : '▶';
    document.getElementById('currentTime').textContent = MusicWavePlayer.formatTime(currentTime);
    document.getElementById('totalDuration').textContent = MusicWavePlayer.formatTime(duration);
    const pct = duration ? (currentTime / duration) * 100 : 0;
    document.getElementById('progressBar').value = pct;
  }
});

player.loadTrack(0, false);

function updatePlayerFavBtn(songId) {
  const btn = document.getElementById('playerFavBtn');
  const liked = getFavorites().includes(songId);
  btn.textContent = liked ? '♥' : '♡';
  btn.classList.toggle('liked', liked);
}

function toggleFavorite(songId) {
  let favs = getFavorites();
  if (favs.includes(songId)) {
    favs = favs.filter(id => id !== songId);
    showToast('Removed from Favorites');
  } else {
    favs.push(songId);
    showToast('Added to Favorites 💚');
  }
  saveFavorites(favs);
  updatePlayerFavBtn(SONGS[player.currentIndex].id);
  renderView();
}

function playSongById(songId) {
  const idx = SONGS.findIndex(s => s.id === songId);
  if (idx !== -1) {
    player.loadTrack(idx, true);
  }
}

function createSongCardHTML(song) {
  const isFav = getFavorites().includes(song.id);
  return `
    <article class="song-card">
      <div class="song-cover-wrap">
        <img src="${song.cover}" alt="${song.title}" loading="lazy" />
        <button class="play-overlay-btn" onclick="playSongById(${song.id})" title="Play ${song.title}">▶</button>
      </div>
      <div class="song-info">
        <h3>${song.title}</h3>
        <p>${song.artist}</p>
      </div>
      <div class="song-meta">
        <span class="category-tag">${song.category}</span>
        <div class="card-actions">
          <button class="icon-btn ${isFav ? 'liked' : ''}" onclick="toggleFavorite(${song.id})" title="Favorite">${isFav ? '♥' : '♡'}</button>
          <button class="icon-btn" onclick="openPlaylistModal(${song.id})" title="Add to Playlist">＋</button>
        </div>
      </div>
    </article>
  `;
}

function renderView() {
  const container = document.getElementById('viewContainer');

  if (currentView === 'home') {
    const filtered = activeCategory === 'All' ? SONGS : SONGS.filter(s => s.category === activeCategory);
    container.innerHTML = `
      <div class="hero-banner">
        <div>
          <span class="hero-badge">Now Streaming</span>
          <h1>Feel Every Beat on MusicWave</h1>
          <p>Stream Telugu, Hindi, Tamil, English, and trending hits with zero clutter and pure neon-dark vibes.</p>
          <button class="btn btn-primary" onclick="playSongById(1)">▶ Play Featured Mix</button>
        </div>
      </div>
      <div class="category-pills">
        ${CATEGORIES.map(cat => `<button class="pill-btn ${cat === activeCategory ? 'active' : ''}" onclick="setCategory('${cat}')">${cat}</button>`).join('')}
      </div>
      <div class="section-header">
        <h2>${activeCategory === 'All' ? 'Featured Tracks' : activeCategory}</h2>
      </div>
      <div class="songs-grid">${filtered.map(createSongCardHTML).join('')}</div>
    `;
  } else if (currentView === 'explore') {
    container.innerHTML = `
      <div class="section-header"><h2>Explore All Categories</h2></div>
      <div class="category-pills">
        ${CATEGORIES.map(cat => `<button class="pill-btn ${cat === activeCategory ? 'active' : ''}" onclick="setCategory('${cat}')">${cat}</button>`).join('')}
      </div>
      <div class="songs-grid">
        ${(activeCategory === 'All' ? SONGS : SONGS.filter(s => s.category === activeCategory)).map(createSongCardHTML).join('')}
      </div>
    `;
  } else if (currentView === 'search') {
    const q = searchQuery.toLowerCase();
    const results = SONGS.filter(s =>
      s.title.toLowerCase().includes(q) ||
      s.artist.toLowerCase().includes(q) ||
      s.category.toLowerCase().includes(q)
    );
    container.innerHTML = `
      <div class="section-header"><h2>Search Results ${q ? `for "${searchQuery}"` : ''}</h2></div>
      ${results.length ? `<div class="songs-grid">${results.map(createSongCardHTML).join('')}</div>` : `<div class="empty-state">No songs matched "${searchQuery}". Try another title or artist.</div>`}
    `;
  } else if (currentView === 'favorites') {
    const favIds = getFavorites();
    const favSongs = SONGS.filter(s => favIds.includes(s.id));
    container.innerHTML = `
      <div class="section-header"><h2>Your Favorites (${favSongs.length})</h2></div>
      ${favSongs.length ? `<div class="songs-grid">${favSongs.map(createSongCardHTML).join('')}</div>` : `<div class="empty-state">No favorite songs yet. Click ♡ on any track to save it here.</div>`}
    `;
  } else if (currentView === 'recent') {
    const recentIds = getRecent();
    const recentSongs = recentIds.map(id => SONGS.find(s => s.id === id)).filter(Boolean);
    container.innerHTML = `
      <div class="section-header"><h2>Recently Played</h2></div>
      ${recentSongs.length ? `<div class="songs-grid">${recentSongs.map(createSongCardHTML).join('')}</div>` : `<div class="empty-state">Play any song to start building your listening history.</div>`}
    `;
  } else if (currentView === 'playlists') {
    const playlists = getPlaylists();
    container.innerHTML = `
      <div class="section-header"><h2>Your Playlists</h2></div>
      <div class="playlist-create-bar">
        <input type="text" id="newPlaylistName" placeholder="Enter new playlist name..." />
        <button class="btn btn-primary" onclick="createPlaylistFromInput()">+ Create Playlist</button>
      </div>
      ${playlists.length ? playlists.map((pl, idx) => `
        <div class="playlist-card">
          <div class="playlist-header">
            <h3>🎶 ${pl.name} (${pl.songs.length} songs)</h3>
            <button class="btn btn-glass" onclick="deletePlaylist(${idx})">Delete</button>
          </div>
          ${pl.songs.length ? pl.songs.map(sid => {
            const s = SONGS.find(x => x.id === sid);
            if (!s) return '';
            return `
              <div class="playlist-song-row">
                <span><strong>${s.title}</strong> — ${s.artist}</span>
                <div style="display:flex;gap:8px;">
                  <button class="icon-btn" onclick="playSongById(${s.id})" title="Play">▶</button>
                  <button class="icon-btn" onclick="removeSongFromPlaylist(${idx}, ${s.id})" title="Remove">✕</button>
                </div>
              </div>
            `;
          }).join('') : '<p style="color:var(--text-muted);font-size:0.88rem;">No songs in this playlist yet. Click ＋ on any song card to add.</p>'}
        </div>
      `).join('') : '<div class="empty-state">No playlists yet. Create one above!</div>'}
    `;
  }
}

window.setCategory = (cat) => {
  activeCategory = cat;
  renderView();
};

window.createPlaylistFromInput = () => {
  const input = document.getElementById('newPlaylistName');
  const name = input.value.trim();
  if (!name) return showToast('Please enter a playlist name');
  const playlists = getPlaylists();
  playlists.push({ name, songs: [] });
  savePlaylists(playlists);
  showToast(`Created playlist "${name}"`);
  renderView();
};

window.deletePlaylist = (idx) => {
  const playlists = getPlaylists();
  const removed = playlists.splice(idx, 1);
  savePlaylists(playlists);
  showToast(`Deleted "${removed[0]?.name || 'Playlist'}"`);
  renderView();
};

window.removeSongFromPlaylist = (plIdx, songId) => {
  const playlists = getPlaylists();
  playlists[plIdx].songs = playlists[plIdx].songs.filter(id => id !== songId);
  savePlaylists(playlists);
  renderView();
};

window.openPlaylistModal = (songId) => {
  modalSongId = songId;
  const modal = document.getElementById('playlistModal');
  const list = document.getElementById('modalPlaylistList');
  const playlists = getPlaylists();
  list.innerHTML = playlists.length
    ? playlists.map((pl, idx) => `<button class="btn btn-glass" style="justify-content:space-between;" onclick="addSongToPlaylist(${idx})"><span>${pl.name}</span><span>${pl.songs.length} songs</span></button>`).join('')
    : '<p style="color:var(--text-muted);font-size:0.88rem;">No playlists yet. Create one below:</p>';
  modal.classList.add('open');
};

window.addSongToPlaylist = (plIdx) => {
  const playlists = getPlaylists();
  if (!playlists[plIdx].songs.includes(modalSongId)) {
    playlists[plIdx].songs.push(modalSongId);
    savePlaylists(playlists);
    showToast(`Added to "${playlists[plIdx].name}"`);
  } else {
    showToast('Song already in playlist');
  }
  document.getElementById('playlistModal').classList.remove('open');
  if (currentView === 'playlists') renderView();
};

// Navigation & Controls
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
  currentView = 'search';
  document.querySelectorAll('.nav-btn[data-view]').forEach(b => b.classList.toggle('active', b.dataset.view === 'search'));
  renderView();
});

document.getElementById('mobileMenuBtn').addEventListener('click', () => {
  document.getElementById('sidebar').classList.toggle('open');
});

document.getElementById('playPauseBtn').addEventListener('click', () => player.togglePlay());
document.getElementById('nextBtn').addEventListener('click', () => player.next());
document.getElementById('prevBtn').addEventListener('click', () => player.prev());
document.getElementById('shuffleBtn').addEventListener('click', (e) => {
  const active = player.toggleShuffle();
  e.currentTarget.classList.toggle('active', active);
  showToast(active ? 'Shuffle On' : 'Shuffle Off');
});
document.getElementById('repeatBtn').addEventListener('click', (e) => {
  const mode = player.toggleRepeat();
  e.currentTarget.classList.toggle('active', mode !== 'off');
  e.currentTarget.textContent = mode === 'one' ? '🔂' : '🔁';
  showToast(`Repeat: ${mode.toUpperCase()}`);
});
document.getElementById('progressBar').addEventListener('input', (e) => player.seek(parseFloat(e.target.value)));
document.getElementById('volumeBar').addEventListener('input', (e) => player.setVolume(parseFloat(e.target.value)));
document.getElementById('muteBtn').addEventListener('click', (e) => {
  const muted = player.toggleMute();
  e.currentTarget.textContent = muted ? '🔇' : '🔊';
});
document.getElementById('playerFavBtn').addEventListener('click', () => {
  toggleFavorite(SONGS[player.currentIndex].id);
});

document.getElementById('closeModalBtn').addEventListener('click', () => {
  document.getElementById('playlistModal').classList.remove('open');
});

document.getElementById('modalCreatePlaylistBtn').addEventListener('click', () => {
  const input = document.getElementById('modalNewPlaylistInput');
  const name = input.value.trim();
  if (!name) return;
  const playlists = getPlaylists();
  playlists.push({ name, songs: [modalSongId] });
  savePlaylists(playlists);
  input.value = '';
  document.getElementById('playlistModal').classList.remove('open');
  showToast(`Created "${name}" & added song`);
  if (currentView === 'playlists') renderView();
});

// Auth Header Sync
const currentUser = JSON.parse(localStorage.getItem('mw_current_user') || 'null');
if (currentUser) {
  document.getElementById('userActions').innerHTML = `
    <a href="profile.html" class="btn btn-glass">👤 ${currentUser.name}</a>
  `;
  document.getElementById('sidebarAuthLink').textContent = '✅ Signed In';
}

renderView();
