from datetime import datetime

from flask_login import UserMixin

from extensions import db, login_manager


class User(db.Model, UserMixin):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    media_items = db.relationship(
        "MediaItem", backref="user", lazy=True, cascade="all, delete-orphan",
        order_by="MediaItem.created_at.desc()"
    )


class MediaItem(db.Model):
    __tablename__ = "media_items"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)

    prompt = db.Column(db.Text, nullable=False)
    media_type = db.Column(db.String(20), nullable=False)  # image | video | audio
    filename = db.Column(db.String(255))
    provider = db.Column(db.String(50))  # e.g. "stability", "elevenlabs", "mock"

    status = db.Column(db.String(20), default="pending")  # pending | completed | failed
    error_message = db.Column(db.Text)

    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    def to_dict(self):
        return {
            "id": self.id,
            "prompt": self.prompt,
            "media_type": self.media_type,
            "filename": self.filename,
            "url": f"/static/generated/{self.user_id}/{self.filename}" if self.filename else None,
            "download_url": f"/download/{self.id}" if self.filename else None,
            "status": self.status,
            "error_message": self.error_message,
            "provider": self.provider,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M UTC"),
        }


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))
