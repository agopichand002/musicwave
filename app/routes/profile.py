import os
import uuid
from flask import Blueprint, request, jsonify, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app.models import db
from app.models.playlist import Favorite, Playlist, RecentlyPlayed

profile_bp = Blueprint('profile', __name__, url_prefix='/api/profile')


@profile_bp.route('', methods=['GET'])
@login_required
def get_profile():
    fav_count = Favorite.query.filter_by(user_id=current_user.id).count()
    pl_count = Playlist.query.filter_by(user_id=current_user.id).count()
    recent_count = RecentlyPlayed.query.filter_by(user_id=current_user.id).count()
    return jsonify({
        'user': current_user.to_dict(),
        'stats': {
            'favorites': fav_count,
            'playlists': pl_count,
            'recent': recent_count,
        }
    }), 200


@profile_bp.route('', methods=['PUT'])
@login_required
def update_profile():
    data = request.get_json(silent=True) or {}
    name = (data.get('name') or '').strip()
    if len(name) < 2:
        return jsonify({'error': 'Name must be at least 2 characters.'}), 400
    current_user.name = name
    db.session.commit()
    return jsonify({'message': 'Profile updated.', 'user': current_user.to_dict()}), 200


@profile_bp.route('/avatar', methods=['POST'])
@login_required
def upload_avatar():
    if 'avatar' not in request.files:
        return jsonify({'error': 'No file uploaded.'}), 400
    file = request.files['avatar']
    if not file.filename:
        return jsonify({'error': 'Empty filename.'}), 400

    ext = file.filename.rsplit('.', 1)[-1].lower() if '.' in file.filename else ''
    if ext not in current_app.config['ALLOWED_IMAGE_EXTENSIONS']:
        return jsonify({'error': 'Invalid image format.'}), 400

    filename = f"avatar_{current_user.id}_{uuid.uuid4().hex[:8]}.{ext}"
    filename = secure_filename(filename)
    save_dir = current_app.config['UPLOAD_IMAGE_FOLDER']
    os.makedirs(save_dir, exist_ok=True)
    file.save(os.path.join(save_dir, filename))

    current_user.profile_pic = f'/static/images/{filename}'
    db.session.commit()
    return jsonify({'message': 'Avatar updated.', 'profile_pic': current_user.profile_pic}), 200
