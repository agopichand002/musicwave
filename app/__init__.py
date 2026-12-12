import os
from flask import Flask
from config import Config
from app.models import db, migrate, login_manager, csrf


def seed_initial_data():
    from app.models.user import User
    from app.models.song import Song

    admin_email = os.environ.get('ADMIN_EMAIL', 'admin@musicwave.local')
    admin_password = os.environ.get('ADMIN_PASSWORD', 'Admin@12345')
    if not User.query.filter_by(email=admin_email).first():
        admin = User(name='MusicWave Admin', email=admin_email, is_admin=True)
        admin.set_password(admin_password)
        db.session.add(admin)

    if Song.query.count() == 0:
        default_songs = [
            ('Neon Devara', 'Anirudh & DSP', 'Telugu Songs', 'Telugu', 'Mass', 'images/telugu-vibes.svg', 'songs/telugu-vibes.wav'),
            ('Raat Bhar', 'Arijit & Pritam', 'Hindi Songs', 'Hindi', 'Romance', 'images/hindi-romance.svg', 'songs/hindi-romance.wav'),
            ('Midnight Pulse', 'The Weeknd Vibe', 'English Songs', 'English', 'Synthpop', 'images/english-pop.svg', 'songs/english-pop.wav'),
            ('Chennai Storm', 'AR Rahman Style', 'Tamil Songs', 'Tamil', 'Electronic', 'images/tamil-beats.svg', 'songs/tamil-beats.wav'),
            ('Electric Horizon', 'Dua & Calvin', 'Trending Songs', 'English', 'Dance', 'images/trending-1.svg', 'songs/trending-1.wav'),
            ('Velvet Moon', 'Shreya & Armaan', 'Romantic Songs', 'Hindi', 'Romantic', 'images/romantic-1.svg', 'songs/romantic-1.wav'),
            ('Rainy Evening', 'Sid Sriram', 'Melody Songs', 'Telugu', 'Melody', 'images/melody-1.svg', 'songs/melody-1.wav'),
            ('Echoes of You', 'Darshan Raval', 'Sad Songs', 'Hindi', 'Sad', 'images/sad-1.svg', 'songs/sad-1.wav'),
            ('Bassline Drop', 'DJ Snake Vibe', 'Party Songs', 'English', 'EDM', 'images/party-1.svg', 'songs/party-1.wav'),
            ('Golden 90s', 'Kishore & Lata', 'Old Songs', 'Hindi', 'Classic', 'images/old-1.svg', 'songs/old-1.wav'),
            ('Samajavaragamana', 'Sid & Thaman', 'Telugu Songs', 'Telugu', 'Melody', 'images/telugu-2.svg', 'songs/telugu-2.wav'),
            ('Kesariya Nights', 'Arijit Singh', 'Hindi Songs', 'Hindi', 'Romantic', 'images/hindi-2.svg', 'songs/hindi-2.wav'),
        ]
        for title, artist, cat, lang, genre, cover, audio in default_songs:
            db.session.add(Song(
                title=title, artist=artist, category=cat,
                language=lang, genre=genre, cover_path=cover, audio_path=audio
            ))

    db.session.commit()


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config['UPLOAD_AUDIO_FOLDER'], exist_ok=True)
    os.makedirs(app.config['UPLOAD_IMAGE_FOLDER'], exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    login_manager.login_view = 'main.login_page'
    csrf.init_app(app)

    from app.routes.main import main_bp
    from app.routes.auth import auth_bp
    from app.routes.songs import songs_bp
    from app.routes.playlists import playlists_bp
    from app.routes.favorites import favorites_bp
    from app.routes.profile import profile_bp
    from app.routes.admin import admin_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(songs_bp)
    app.register_blueprint(playlists_bp)
    app.register_blueprint(favorites_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(admin_bp)

    with app.app_context():
        db.create_all()
        seed_initial_data()

    return app
