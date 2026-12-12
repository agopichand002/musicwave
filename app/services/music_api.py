import os
import json
import time
import urllib.parse
import urllib.request
from typing import Dict, List, Tuple

AUDIUS_API_BASE = 'https://api.audius.co/v1'
CACHE_TTL_SECONDS = 600  # 10 minutes
_CACHE: Dict[Tuple[str, str, int], Tuple[float, List[dict]]] = {}

DEFAULT_COVER = '/static/images/default-cover.svg'


def _audius_headers() -> dict:
    headers = {'User-Agent': 'MusicWave/1.0', 'Accept': 'application/json'}
    api_key = os.environ.get('AUDIUS_API_KEY', '').strip()
    if api_key:
        headers['x-api-key'] = api_key
    return headers


def _audius_app_name() -> str:
    return os.environ.get('AUDIUS_APP_NAME', 'MusicWave').strip() or 'MusicWave'


def _extract_artwork(artwork_obj) -> str:
    if isinstance(artwork_obj, dict):
        return artwork_obj.get('480x480') or artwork_obj.get('150x150') or artwork_obj.get('1000x1000') or DEFAULT_COVER
    return DEFAULT_COVER


def _normalize_audius_track(item: dict, language: str = '') -> dict:
    track_id = item.get('id')
    user = item.get('user') or {}
    return {
        'id': f'audius_{track_id}',
        'audius_id': track_id,
        'title': item.get('title') or 'Untitled Track',
        'artist': user.get('name') or user.get('handle') or 'Audius Artist',
        'album': item.get('mood') or 'Single',
        'category': item.get('genre') or 'Trending Songs',
        'language': language or 'Multi',
        'genre': item.get('genre') or 'Electronic',
        'cover': _extract_artwork(item.get('artwork')),
        'src': f'/api/songs/audius/{track_id}/stream',
        'duration_sec': int(item.get('duration') or 0),
        'release_date': (item.get('release_date') or '')[:10],
        'source_provider': 'Audius',
        'license_info': 'Audius Open Streaming',
        'is_external': True,
        'is_full_length': True,
        'is_preview': False,
        'is_streamable': bool(item.get('is_streamable', True)),
    }


def search_audius(query: str, language: str = '', limit: int = 16) -> Tuple[List[dict], str]:
    """Search full-length streamable tracks via Audius API v1."""
    clean_query = (query or '').strip()
    clean_lang = (language or '').strip()
    search_term = f'{clean_query} {clean_lang}'.strip()
    if not search_term:
        return [], ''

    cache_key = ('search', search_term.lower(), limit)
    now = time.time()
    if cache_key in _CACHE:
        cached_at, cached_data = _CACHE[cache_key]
        if now - cached_at < CACHE_TTL_SECONDS:
            return cached_data, ''

    params = urllib.parse.urlencode({
        'query': search_term,
        'app_name': _audius_app_name(),
    })
    url = f'{AUDIUS_API_BASE}/tracks/search?{params}'

    try:
        req = urllib.request.Request(url, headers=_audius_headers())
        with urllib.request.urlopen(req, timeout=8) as resp:
            payload = json.loads(resp.read().decode('utf-8'))
    except Exception as exc:
        return [], f'Audius API unavailable: {exc}'

    tracks = []
    for item in (payload.get('data') or [])[:limit]:
        if not item.get('id') or item.get('is_streamable') is False:
            continue
        tracks.append(_normalize_audius_track(item, language=clean_lang))

    _CACHE[cache_key] = (now, tracks)
    return tracks, ''


def get_audius_trending(genre: str = '', limit: int = 16) -> Tuple[List[dict], str]:
    """Fetch trending full-length tracks from Audius API v1."""
    cache_key = ('trending', (genre or '').lower(), limit)
    now = time.time()
    if cache_key in _CACHE:
        cached_at, cached_data = _CACHE[cache_key]
        if now - cached_at < CACHE_TTL_SECONDS:
            return cached_data, ''

    query_params = {'app_name': _audius_app_name()}
    if genre and genre not in ('All', 'Trending', 'Trending Songs'):
        query_params['genre'] = genre

    url = f'{AUDIUS_API_BASE}/tracks/trending?{urllib.parse.urlencode(query_params)}'
    try:
        req = urllib.request.Request(url, headers=_audius_headers())
        with urllib.request.urlopen(req, timeout=8) as resp:
            payload = json.loads(resp.read().decode('utf-8'))
    except Exception as exc:
        return [], f'Audius API unavailable: {exc}'

    tracks = []
    for item in (payload.get('data') or [])[:limit]:
        if not item.get('id') or item.get('is_streamable') is False:
            continue
        tracks.append(_normalize_audius_track(item))

    _CACHE[cache_key] = (now, tracks)
    return tracks, ''


def get_audius_stream_url(track_id: str) -> str:
    params = urllib.parse.urlencode({'app_name': _audius_app_name()})
    return f'{AUDIUS_API_BASE}/tracks/{urllib.parse.quote(str(track_id))}/stream?{params}'


ITUNES_SEARCH_URL = 'https://itunes.apple.com/search'
JAMENDO_API_URL = 'https://api.jamendo.com/v3.0/tracks/'


def search_itunes_metadata(term: str, language: str = '', limit: int = 12) -> Tuple[List[dict], str]:
    """Query Apple iTunes Search API for metadata, artwork, and 30s previews."""
    clean_term = (term or '').strip()
    clean_lang = (language or '').strip()
    query_str = f'{clean_term} {clean_lang}'.strip()
    if not query_str:
        return [], ''

    cache_key = ('itunes', query_str.lower(), limit)
    now = time.time()
    if cache_key in _CACHE:
        cached_at, cached_data = _CACHE[cache_key]
        if now - cached_at < CACHE_TTL_SECONDS:
            return cached_data, ''

    params = urllib.parse.urlencode({
        'term': query_str,
        'media': 'music',
        'entity': 'song',
        'limit': limit,
    })
    try:
        req = urllib.request.Request(f'{ITUNES_SEARCH_URL}?{params}', headers={'User-Agent': 'MusicWave/1.0'})
        with urllib.request.urlopen(req, timeout=6) as resp:
            payload = json.loads(resp.read().decode('utf-8'))
    except Exception as exc:
        return [], f'iTunes API unavailable: {exc}'

    results = []
    for item in payload.get('results', []):
        preview = item.get('previewUrl') or ''
        if not preview:
            continue
        art = item.get('artworkUrl100') or item.get('artworkUrl60') or ''
        if '100x100bb' in art:
            art = art.replace('100x100bb', '600x600bb')
        results.append({
            'id': f"itunes_{item.get('trackId')}",
            'title': item.get('trackName') or 'Unknown Track',
            'artist': item.get('artistName') or 'Unknown Artist',
            'album': item.get('collectionName') or 'Single',
            'category': item.get('primaryGenreName') or 'Trending Songs',
            'language': clean_lang or 'Multi',
            'genre': item.get('primaryGenreName') or 'Pop',
            'cover': art or DEFAULT_COVER,
            'src': preview,
            'duration_sec': max(1, int((item.get('trackTimeMillis') or 30000) // 1000)),
            'release_date': (item.get('releaseDate') or '')[:10],
            'source_provider': 'iTunes',
            'license_info': '30-Second Preview Only',
            'is_external': True,
            'is_full_length': False,
            'is_preview': True,
            'preview_notice': 'Full-length playback is not available for this track.',
        })
    _CACHE[cache_key] = (now, results)
    return results, ''


def search_jamendo_cc(term: str, language: str = '', limit: int = 8) -> Tuple[List[dict], str]:
    """Query Jamendo v3.0 API for free, legal, full-length Creative Commons tracks."""
    client_id = os.environ.get('JAMENDO_CLIENT_ID', '').strip()
    if not client_id:
        return [], ''
    clean_term = f'{term} {language}'.strip() or 'music'
    params = urllib.parse.urlencode({
        'client_id': client_id,
        'format': 'json',
        'limit': limit,
        'search': clean_term,
        'audioformat': 'mp32',
    })
    try:
        req = urllib.request.Request(f'{JAMENDO_API_URL}?{params}', headers={'User-Agent': 'MusicWave/1.0'})
        with urllib.request.urlopen(req, timeout=6) as resp:
            payload = json.loads(resp.read().decode('utf-8'))
    except Exception as exc:
        return [], f'Jamendo API unavailable: {exc}'

    results = []
    for item in payload.get('results', []):
        audio_url = item.get('audio') or ''
        if not audio_url:
            continue
        results.append({
            'id': f"jamendo_{item.get('id')}",
            'title': item.get('name') or 'Untitled',
            'artist': item.get('artist_name') or 'Independent Artist',
            'album': item.get('album_name') or 'Single',
            'category': 'Independent',
            'language': language or 'Multi',
            'genre': 'Creative Commons',
            'cover': item.get('image') or DEFAULT_COVER,
            'src': audio_url,
            'duration_sec': int(item.get('duration') or 180),
            'source_provider': 'Jamendo',
            'license_info': item.get('license_ccurl') or 'Creative Commons',
            'attribution': f"CC Track by {item.get('artist_name', 'Artist')} via Jamendo",
            'is_external': True,
            'is_full_length': True,
            'is_preview': False,
        })
    return results, ''


def unified_search(local_songs: List[dict], query: str, language: str = '') -> Tuple[List[dict], List[str]]:
    """Combine local, Audius, Jamendo, and iTunes results; prioritize full-length & deduplicate."""
    errors = []
    aud_songs, aud_err = search_audius(query, language=language, limit=12)
    if aud_err:
        errors.append(aud_err)
    jam_songs, jam_err = search_jamendo_cc(query, language=language, limit=8)
    if jam_err:
        errors.append(jam_err)
    itu_songs, itu_err = search_itunes_metadata(query, language=language, limit=12)
    if itu_err:
        errors.append(itu_err)

    # Full-length first (Local -> Audius -> Jamendo), then iTunes previews
    ordered = [*local_songs, *aud_songs, *jam_songs, *itu_songs]
    seen = set()
    deduped = []
    for song in ordered:
        key = (song.get('title', '').strip().lower(), song.get('artist', '').strip().lower())
        if key in seen:
            continue
        seen.add(key)
        deduped.append(song)
    return deduped, errors
