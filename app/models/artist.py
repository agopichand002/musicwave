from app.models import db


class Artist(db.Model):
    __tablename__ = 'artists'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), unique=True, nullable=False)
    bio = db.Column(db.Text, default='')

    songs = db.relationship('Song', backref='artist_obj', lazy=True)
    albums = db.relationship('Album', backref='artist_obj', lazy=True)

    def to_dict(self) -> dict:
        return {'id': self.id, 'name': self.name, 'bio': self.bio}
