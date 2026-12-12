from flask import Blueprint, jsonify
from flask_login import login_required, current_user
from app.models import db
from app.models.playlist import Favorite
from app.models.song import Song

favorites_bp = Blueprint('favorites', __name__, url_prefix='/api/favorites')


@favorites_bp.route('', methods=['GET'])
@login_required
def list_favorites():
    favs = Favorite.query.filter_by(user_id=current_user.id).all()
    song_ids = [f.song_id for f in favs]
    songs = Song.query.filter(Song.id.in_(song_ids)).all() if song_ids else []
    return jsonify({'song_ids': song_ids, 'songs': [s.to_dict() for s in songs]}), 200


@favorites_bp.route('/<int:song_id>', methods=['POST'])
@login_required
def toggle_favorite(song_id):
    if not db.session.get(Song, song_id):
        return jsonify({'error': 'Song not found.'}), 404

    existing = Favorite.query.filter_by(user_id=current_user.id, song_id=song_id).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()
        return jsonify({'liked': False, 'message': 'Removed from Favorites'}), 200

    db.session.add(Favorite(user_id=current_user.id, song_id=song_id))
    db.session.commit()
    return jsonify({'liked': True, 'message': 'Added to Favorites'}), 201


@favorites_bp.route('/<int:song_id>', methods=['DELETE'])
@login_required
def remove_favorite(song_id):
    existing = Favorite.query.filter_by(user_id=current_user.id, song_id=song_id).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()
    return jsonify({'liked': False, 'message': 'Removed from Favorites'}), 200
