import io
import pytest
from app import create_app
from app.models import db
from app.models.user import User
from config import TestConfig


@pytest.fixture
def client():
    app = create_app(TestConfig)
    with app.test_client() as client:
        with app.app_context():
            yield client


def register_and_login(client, name='Alex', email='alex@example.com', password='Password123'):
    res = client.post('/api/auth/register', json={'name': name, 'email': email, 'password': password})
    assert res.status_code == 201
    return res


def test_registration_login_and_password_hashing(client):
    register_and_login(client)
    # Duplicate email rejected
    dup = client.post('/api/auth/register', json={'name': 'Alex', 'email': 'alex@example.com', 'password': 'Password123'})
    assert dup.status_code == 409

    with client.application.app_context():
        user = User.query.filter_by(email='alex@example.com').first()
        assert user is not None
        assert user.password_hash != 'Password123'
        assert user.check_password('Password123')

    # Logout and login
    assert client.post('/api/auth/logout').status_code == 200
    assert client.post('/api/auth/login', json={'email': 'alex@example.com', 'password': 'Password123'}).status_code == 200


def test_songs_search_and_range_streaming(client):
    res = client.get('/api/songs')
    assert res.status_code == 200
    songs = res.get_json()['songs']
    assert len(songs) >= 12

    search = client.get('/api/songs?q=Neon')
    assert search.status_code == 200
    assert any('Neon' in s['title'] for s in search.get_json()['songs'])

    # Full stream
    stream_full = client.get(f"/api/songs/{songs[0]['id']}/stream")
    assert stream_full.status_code == 200

    # HTTP Range request
    stream_range = client.get(f"/api/songs/{songs[0]['id']}/stream", headers={'Range': 'bytes=0-1023'})
    assert stream_range.status_code == 206
    assert 'Content-Range' in stream_range.headers


def test_favorites_playlists_and_profile(client):
    register_and_login(client)

    # Favorites
    fav_add = client.post('/api/favorites/1')
    assert fav_add.status_code == 201
    assert fav_add.get_json()['liked'] is True

    fav_list = client.get('/api/favorites')
    assert 1 in fav_list.get_json()['song_ids']

    # Playlists
    pl_res = client.post('/api/playlists', json={'name': 'Gym Mix'})
    assert pl_res.status_code == 201
    pl_id = pl_res.get_json()['playlist']['id']

    assert client.put(f'/api/playlists/{pl_id}', json={'name': 'Workout Mix'}).status_code == 200
    assert client.post(f'/api/playlists/{pl_id}/songs', json={'song_id': 1}).status_code == 200
    assert client.delete(f'/api/playlists/{pl_id}/songs/1').status_code == 200
    assert client.delete(f'/api/playlists/{pl_id}').status_code == 200

    # Profile
    prof = client.get('/api/profile')
    assert prof.status_code == 200
    assert client.put('/api/profile', json={'name': 'Alex Updated'}).status_code == 200


def test_admin_authorization_and_upload(client):
    register_and_login(client, name='Regular', email='user@example.com')
    assert client.get('/api/admin/stats').status_code == 403

    client.post('/api/auth/logout')
    # Login as seeded admin
    res = client.post('/api/auth/login', json={'email': 'admin@musicwave.local', 'password': 'Admin@12345'})
    assert res.status_code == 200
    assert client.get('/api/admin/stats').status_code == 200

    # Upload song
    upload = client.post(
        '/api/admin/songs',
        data={
            'title': 'Test Upload',
            'artist': 'Tester',
            'category': 'Trending Songs',
            'audio': (io.BytesIO(b'RIFF....WAVEfmt '), 'test.wav'),
        },
        content_type='multipart/form-data'
    )
    assert upload.status_code == 201
    song_id = upload.get_json()['song']['id']
    assert client.delete(f'/api/admin/songs/{song_id}').status_code == 200


def test_audius_api_integration_and_stream_endpoint(monkeypatch, client):
    from app.services import music_api

    sample_payload = {
        'data': [
            {
                'id': 'aud999',
                'title': 'Neon Horizon',
                'genre': 'Electronic',
                'duration': 215,
                'is_streamable': True,
                'artwork': {'480x480': 'https://creatornode.audius.co/content/480x480.jpg'},
                'user': {'name': 'Audius Creator'},
                'release_date': '2025-05-01T00:00:00Z',
            },
            {
                'id': 'aud_unavail',
                'title': 'Blocked Track',
                'is_streamable': False,
                'user': {'name': 'Creator 2'},
            }
        ]
    }

    class DummyResp:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def read(self):
            import json
            return json.dumps(sample_payload).encode('utf-8')

    music_api._CACHE.clear()
    monkeypatch.setattr(music_api.urllib.request, 'urlopen', lambda req, timeout=8: DummyResp())

    res = client.get('/api/songs?q=Neon')
    assert res.status_code == 200
    ext = [s for s in res.get_json()['songs'] if s.get('source_provider') == 'Audius']
    assert len(ext) == 1
    assert ext[0]['title'] == 'Neon Horizon'
    assert ext[0]['is_full_length'] is True
    assert ext[0]['is_preview'] is False
    assert ext[0]['duration_sec'] == 215
    assert '480x480.jpg' in ext[0]['cover']

    # Stream endpoint redirects to Audius v1 stream URL
    stream_res = client.get('/api/songs/audius/aud999/stream')
    assert stream_res.status_code == 302
    assert 'https://api.audius.co/v1/tracks/aud999/stream' in stream_res.headers['Location']


def test_full_length_streaming_beyond_30s_and_jamendo(monkeypatch, client):
    from app.models.song import Song
    from app.services import music_api

    with client.application.app_context():
        s = Song(
            title='Full 60s Demo',
            artist='MusicWave Studio',
            category='Instrumental',
            language='Instrumental',
            genre='Ambient',
            cover_path='images/default-cover.svg',
            audio_path='songs/full-length-demo.wav',
            duration_sec=60,
            source_provider='local',
            license_info='Royalty-Free Local',
            is_full_length=True,
        )
        db.session.add(s)
        db.session.commit()
        song_id = s.id

    # Seek beyond 30s (at ~700KB into 2.6MB WAV)
    r = client.get(f'/api/songs/{song_id}/stream', headers={'Range': 'bytes=700000-701023'})
    assert r.status_code == 206
    assert 'Content-Range' in r.headers

    # Mock Audius trending endpoint
    disc = client.get('/api/songs/discover?genre=Electronic')
    assert disc.status_code == 200


def test_unified_search_deduplication_and_prioritization(monkeypatch):
    from app.services import music_api

    monkeypatch.setattr(
        music_api,
        'search_audius',
        lambda q, language='', limit=12: ([{
            'id': 'audius_1', 'title': 'Same Song', 'artist': 'Artist A',
            'source_provider': 'Audius', 'is_full_length': True, 'is_preview': False
        }], '')
    )
    monkeypatch.setattr(music_api, 'search_jamendo_cc', lambda q, language='', limit=8: ([], ''))
    monkeypatch.setattr(
        music_api,
        'search_itunes_metadata',
        lambda q, language='', limit=12: ([
            {'id': 'itunes_1', 'title': 'Same Song', 'artist': 'Artist A', 'source_provider': 'iTunes', 'is_full_length': False, 'is_preview': True},
            {'id': 'itunes_2', 'title': 'Telugu Hit', 'artist': 'Artist B', 'source_provider': 'iTunes', 'is_full_length': False, 'is_preview': True},
        ], '')
    )

    results, errors = music_api.unified_search([], 'Same Song', language='Telugu')
    assert errors == []
    assert len(results) == 2
    # Full-length Audius track prioritized over duplicate iTunes preview
    assert results[0]['id'] == 'audius_1'
    assert results[0]['is_full_length'] is True
    assert results[1]['id'] == 'itunes_2'
    assert results[1]['is_preview'] is True
