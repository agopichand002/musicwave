import os
import uuid
from functools import wraps
from flask import Blueprint, request, jsonify, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app.models import db
from app.models.user import User
from app.models.song import Song
from app.models.artist import Artist
from app.models.album import Album
from app.models.playlist import Playlist

admin_bp = Blueprint('admin', __name__, url_prefix='/api/admin')


def admin_required(fn):
    @wraps(fn)
    @login_required
    def wrapper(*args, **kwargs):
        if not current_user.is_admin:
            return jsonify({'error': 'Administrator access required.'}), 403
        return fn(*args, **kwargs)
    return wrapper


def _allowed_file(filename, allowed_set):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_set


@admin_bp.route('/stats', methods=['GET'])
@admin_required
def stats():
    return jsonify({
        'users': User.query.count(),
        'songs': Song.query.count(),
        'artists': Artist.query.count(),
        'albums': Album.query.count(),
        'playlists': Playlist.query.count(),
    }), 200


@admin_bp.route('/songs', methods=['POST'])
@admin_required
def add_song():
    title = (request.form.get('title') or '').strip()
    artist = (request.form.get('artist') or '').strip()
    category = (request.form.get('category') or 'Trending Songs').strip()
    language = (request.form.get('language') or 'Multi').strip()
    genre = (request.form.get('genre') or 'Pop').strip()

    if not title or not artist:
        return jsonify({'error': 'Title and artist are required.'}), 400

    audio_file = request.files.get('audio')
    if not audio_file or not audio_file.filename:
        return jsonify({'error': 'Audio file is required.'}), 400
    if not _allowed_file(audio_file.filename, current_app.config['ALLOWED_AUDIO_EXTENSIONS']):
        return jsonify({'error': 'Invalid audio format. Allowed: mp3, wav, ogg, m4a.'}), 400

    audio_ext = audio_file.filename.rsplit('.', 1)[1].lower()
    audio_name = secure_filename(f"{uuid.uuid4().hex[:10]}.{audio_ext}")
    os.makedirs(current_app.config['UPLOAD_AUDIO_FOLDER'], exist_ok=True)
    audio_file.save(os.path.join(current_app.config['UPLOAD_AUDIO_FOLDER'], audio_name))

    cover_rel = 'images/trending-1.svg'
    cover_file = request.files.get('cover')
    if cover_file and cover_file.filename:
        if not _allowed_file(cover_file.filename, current_app.config['ALLOWED_IMAGE_EXTENSIONS']):
            return jsonify({'error': 'Invalid cover image format.'}), 400
        cover_ext = cover_file.filename.rsplit('.', 1)[1].lower()
        cover_name = secure_filename(f"{uuid.uuid4().hex[:10]}.{cover_ext}")
        os.makedirs(current_app.config['UPLOAD_IMAGE_FOLDER'], exist_ok=True)
        cover_file.save(os.path.join(current_app.config['UPLOAD_IMAGE_FOLDER'], cover_name))
        cover_rel = f'images/{cover_name}'

    song = Song(
        title=title,
        artist=artist,
        category=category,
        language=language,
        genre=genre,
        cover_path=cover_rel,
        audio_path=f'songs/{audio_name}',
    )
    db.session.add(song)
    db.session.commit()
    return jsonify({'message': 'Song added.', 'song': song.to_dict()}), 201


@admin_bp.route('/songs/<int:song_id>', methods=['PUT'])
@admin_required
def edit_song(song_id):
    song = db.session.get(Song, song_id)
    if not song:
        return jsonify({'error': 'Song not found.'}), 404
    data = request.get_json(silent=True) or {}
    for field in ('title', 'artist', 'category', 'language', 'genre'):
        if field in data and str(data[field]).strip():
            setattr(song, field, str(data[field]).strip())
    db.session.commit()
    return jsonify({'message': 'Song updated.', 'song': song.to_dict()}), 200


@admin_bp.route('/songs/<int:song_id>', methods=['DELETE'])
@admin_required
def delete_song(song_id):
    song = db.session.get(Song, song_id)
    if not song:
        return jsonify({'error': 'Song not found.'}), 404
    db.session.delete(song)
    db.session.commit()
    return jsonify({'message': 'Song deleted.'}), 200


@admin_bp.route('/artists', methods=['GET', 'POST'])
@admin_required
def manage_artists():
    if request.method == 'GET':
        return jsonify({'artists': [a.to_dict() for a in Artist.query.all()]}), 200
    data = request.get_json(silent=True) or {}
    name = (data.get('name') or '').strip()
    if not name:
        return jsonify({'error': 'Artist name is required.'}), 400
    artist = Artist(name=name, bio=(data.get('bio') or '').strip())
    db.session.add(artist)
    db.session.commit()
    return jsonify({'artist': artist.to_dict()}), 201


@admin_bp.route('/albums', methods=['GET', 'POST'])
@admin_required
def manage_albums():
    if request.method == 'GET':
        return jsonify({'albums': [a.to_dict() for a in Album.query.all()]}), 200
    data = request.get_json(silent=True) or {}
    title = (data.get('title') or '').strip()
    if not title:
        return jsonify({'error': 'Album title is required.'}), 400
    album = Album(title=title, release_year=int(data.get('release_year') or 2025))
    db.session.add(album)
    db.session.commit()
    return jsonify({'album': album.to_dict()}), 201


@admin_bp.route('/users', methods=['GET'])
@admin_required
def list_users():
    return jsonify({'users': [u.to_dict() for u in User.query.all()]}), 200
