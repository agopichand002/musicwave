from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from app.models import db
from app.models.playlist import Playlist, PlaylistSong
from app.models.song import Song

playlists_bp = Blueprint('playlists', __name__, url_prefix='/api/playlists')


@playlists_bp.route('', methods=['GET'])
@login_required
def list_playlists():
    pls = Playlist.query.filter_by(user_id=current_user.id).order_by(Playlist.id.desc()).all()
    return jsonify({'playlists': [p.to_dict() for p in pls]}), 200


@playlists_bp.route('', methods=['POST'])
@login_required
def create_playlist():
    data = request.get_json(silent=True) or {}
    name = (data.get('name') or '').strip()
    if not name:
        return jsonify({'error': 'Playlist name is required.'}), 400

    pl = Playlist(name=name, user_id=current_user.id)
    db.session.add(pl)
    db.session.commit()
    return jsonify({'playlist': pl.to_dict()}), 201


@playlists_bp.route('/<int:playlist_id>', methods=['PUT'])
@login_required
def rename_playlist(playlist_id):
    pl = Playlist.query.filter_by(id=playlist_id, user_id=current_user.id).first()
    if not pl:
        return jsonify({'error': 'Playlist not found.'}), 404

    data = request.get_json(silent=True) or {}
    name = (data.get('name') or '').strip()
    if not name:
        return jsonify({'error': 'Playlist name is required.'}), 400

    pl.name = name
    db.session.commit()
    return jsonify({'playlist': pl.to_dict()}), 200


@playlists_bp.route('/<int:playlist_id>', methods=['DELETE'])
@login_required
def delete_playlist(playlist_id):
    pl = Playlist.query.filter_by(id=playlist_id, user_id=current_user.id).first()
    if not pl:
        return jsonify({'error': 'Playlist not found.'}), 404
    db.session.delete(pl)
    db.session.commit()
    return jsonify({'message': 'Playlist deleted.'}), 200


@playlists_bp.route('/<int:playlist_id>/songs', methods=['POST'])
@login_required
def add_song(playlist_id):
    pl = Playlist.query.filter_by(id=playlist_id, user_id=current_user.id).first()
    if not pl:
        return jsonify({'error': 'Playlist not found.'}), 404

    data = request.get_json(silent=True) or {}
    song_id = data.get('song_id')
    if not db.session.get(Song, song_id):
        return jsonify({'error': 'Song not found.'}), 404

    exists = PlaylistSong.query.filter_by(playlist_id=pl.id, song_id=song_id).first()
    if not exists:
        db.session.add(PlaylistSong(playlist_id=pl.id, song_id=song_id))
        db.session.commit()
    return jsonify({'playlist': pl.to_dict()}), 200


@playlists_bp.route('/<int:playlist_id>/songs/<int:song_id>', methods=['DELETE'])
@login_required
def remove_song(playlist_id, song_id):
    pl = Playlist.query.filter_by(id=playlist_id, user_id=current_user.id).first()
    if not pl:
        return jsonify({'error': 'Playlist not found.'}), 404

    item = PlaylistSong.query.filter_by(playlist_id=pl.id, song_id=song_id).first()
    if item:
        db.session.delete(item)
        db.session.commit()
    return jsonify({'playlist': pl.to_dict()}), 200
