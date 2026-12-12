from app.models import db


class Album(db.Model):
    __tablename__ = 'albums'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    cover_path = db.Column(db.String(255), default='images/trending-1.svg')
    release_year = db.Column(db.Integer, default=2025)
    artist_id = db.Column(db.Integer, db.ForeignKey('artists.id'), nullable=True)

    songs = db.relationship('Song', backref='album_obj', lazy=True)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'title': self.title,
            'cover_path': self.cover_path,
            'release_year': self.release_year,
            'artist_id': self.artist_id,
        }
