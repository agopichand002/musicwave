from datetime import datetime, timezone
from app.models import db


class Song(db.Model):
    __tablename__ = 'songs'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False, index=True)
    artist = db.Column(db.String(150), nullable=False, index=True)
    category = db.Column(db.String(80), nullable=False, index=True)
    language = db.Column(db.String(60), default='Multi')
    genre = db.Column(db.String(60), default='Pop')
    cover_path = db.Column(db.String(255), nullable=False)
    audio_path = db.Column(db.String(255), nullable=False)
    duration_sec = db.Column(db.Integer, default=12)
    source_provider = db.Column(db.String(60), default='local')
    license_info = db.Column(db.String(180), default='Local / Admin Uploaded')
    attribution = db.Column(db.String(255), default='')
    is_full_length = db.Column(db.Boolean, default=True)
    artist_id = db.Column(db.Integer, db.ForeignKey('artists.id'), nullable=True)
    album_id = db.Column(db.Integer, db.ForeignKey('albums.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'title': self.title,
            'artist': self.artist,
            'category': self.category,
            'language': self.language,
            'genre': self.genre,
            'cover': f'/static/{self.cover_path}' if not self.cover_path.startswith('/') else self.cover_path,
            'src': f'/api/songs/{self.id}/stream',
            'audio_path': self.audio_path,
            'duration_sec': self.duration_sec,
            'source_provider': self.source_provider or 'local',
            'license_info': self.license_info or 'Local / Admin Uploaded',
            'attribution': self.attribution or '',
            'is_full_length': bool(self.is_full_length),
            'is_preview': not bool(self.is_full_length),
        }
