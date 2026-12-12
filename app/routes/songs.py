import os
import re
import mimetypes
from flask import Blueprint, request, jsonify, Response, current_app, abort, redirect
from flask_login import current_user, login_required
from app.models import db
from app.models.song import Song
from app.models.playlist import RecentlyPlayed
from app.services.music_api import search_audius, get_audius_trending, get_audius_stream_url, unified_search

songs_bp = Blueprint('songs', __name__, url_prefix='/api/songs')


@songs_bp.route('', methods=['GET'])
def list_songs():
    q = (request.args.get('q') or '').strip()
    category = (request.args.get('category') or '').strip()
    language = (request.args.get('language') or '').strip()
    genre = (request.args.get('genre') or '').strip()

    query = Song.query
    if category and category != 'All':
        query = query.filter(Song.category == category)
    if language:
        query = query.filter(Song.language.ilike(f'%{language}%'))
    if genre:
        query = query.filter(Song.genre.ilike(f'%{genre}%'))
    if q:
        like = f'%{q}%'
        query = query.filter(
            db.or_(Song.title.ilike(like), Song.artist.ilike(like), Song.category.ilike(like))
        )

    songs = query.order_by(Song.id.asc()).all()
    local_list = [s.to_dict() for s in songs]

    api_errors = []
    if q or (language and language != 'All'):
        ext_term = q or (category if category and category != 'All' else 'hits')
        ext_lang = '' if language == 'All' else language
        combined, api_errors = unified_search(local_list, ext_term, language=ext_lang)
    else:
        combined = local_list

    return jsonify({'songs': combined, 'api_error': '; '.join(api_errors)}), 200


@songs_bp.route('/discover', methods=['GET'])
def discover_songs():
    language = (request.args.get('language') or '').strip()
    genre = (request.args.get('genre') or 'Trending').strip()
    if language and language not in ('', 'All'):
        ext_songs, api_error = search_audius(genre, language=language, limit=16)
    else:
        ext_songs, api_error = get_audius_trending(genre=genre, limit=16)
    return jsonify({'songs': ext_songs, 'api_error': api_error}), 200


@songs_bp.route('/audius/<track_id>/stream', methods=['GET'])
def stream_audius(track_id):
    return redirect(get_audius_stream_url(track_id), code=302)


@songs_bp.route('/<int:song_id>/stream', methods=['GET'])
def stream_song(song_id):
    song = db.session.get(Song, song_id)
    if not song:
        abort(404)

    rel_path = song.audio_path.lstrip('/')
    if rel_path.startswith('static/'):
        rel_path = rel_path[len('static/'):]
    file_path = os.path.join(current_app.root_path, 'static', rel_path)

    if not os.path.isfile(file_path):
        abort(404)

    file_size = os.path.getsize(file_path)
    mime_type = mimetypes.guess_type(file_path)[0] or 'audio/wav'
    range_header = request.headers.get('Range')

    if not range_header:
        def generate_full():
            with open(file_path, 'rb') as f:
                while chunk := f.read(65536):
                    yield chunk

        resp = Response(generate_full(), 200, mimetype=mime_type)
        resp.headers.add('Content-Length', str(file_size))
        resp.headers.add('Accept-Ranges', 'bytes')
        return resp

    match = re.search(r'bytes=(\d+)-(\d*)', range_header)
    if not match:
        abort(416)

    start = int(match.group(1))
    end = int(match.group(2)) if match.group(2) else file_size - 1
    end = min(end, file_size - 1)
    if start > end or start >= file_size:
        abort(416)

    length = end - start + 1

    def generate_range():
        with open(file_path, 'rb') as f:
            f.seek(start)
            remaining = length
            while remaining > 0:
                chunk = f.read(min(65536, remaining))
                if not chunk:
                    break
                remaining -= len(chunk)
                yield chunk

    resp = Response(generate_range(), 206, mimetype=mime_type, direct_passthrough=True)
    resp.headers.add('Content-Range', f'bytes {start}-{end}/{file_size}')
    resp.headers.add('Accept-Ranges', 'bytes')
    resp.headers.add('Content-Length', str(length))
    return resp


@songs_bp.route('/<int:song_id>/play', methods=['POST'])
@login_required
def record_play(song_id):
    song = db.session.get(Song, song_id)
    if not song:
        return jsonify({'error': 'Song not found'}), 404

    entry = RecentlyPlayed(user_id=current_user.id, song_id=song_id)
    db.session.add(entry)
    db.session.commit()
    return jsonify({'message': 'Recorded'}), 201


@songs_bp.route('/recent', methods=['GET'])
@login_required
def get_recent():
    entries = (
        RecentlyPlayed.query
        .filter_by(user_id=current_user.id)
        .order_by(RecentlyPlayed.played_at.desc())
        .limit(30)
        .all()
    )
    seen = set()
    songs = []
    for e in entries:
        if e.song and e.song_id not in seen:
            seen.add(e.song_id)
            songs.append(e.song.to_dict())
    return jsonify({'songs': songs[:15]}), 200
