import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-fallback-secret-key-change-in-prod')
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        'sqlite:///' + os.path.join(BASE_DIR, 'instance', 'musicwave.db')
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    MAX_CONTENT_LENGTH = 25 * 1024 * 1024  # 25 MB max upload
    UPLOAD_AUDIO_FOLDER = os.path.join(BASE_DIR, 'app', 'static', 'songs')
    UPLOAD_IMAGE_FOLDER = os.path.join(BASE_DIR, 'app', 'static', 'images')
    ALLOWED_AUDIO_EXTENSIONS = {'mp3', 'wav', 'ogg', 'm4a'}
    ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp', 'svg'}
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    WTF_CSRF_TIME_LIMIT = None
    STREAMING_PROVIDER_BASE_URL = os.environ.get('STREAMING_PROVIDER_BASE_URL', '')
    STREAMING_PROVIDER_API_KEY = os.environ.get('STREAMING_PROVIDER_API_KEY', '')
    AUDIUS_API_KEY = os.environ.get('AUDIUS_API_KEY', '')
    AUDIUS_APP_NAME = os.environ.get('AUDIUS_APP_NAME', 'MusicWave')


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False
