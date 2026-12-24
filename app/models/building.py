from ..extensions import db
from ..utils.helpers import iso, utcnow


class Building(db.Model):
    __tablename__ = "buildings"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    code = db.Column(db.String(20), nullable=False, unique=True)
    location = db.Column(db.String(200), nullable=False)
    description = db.Column(db.String(1000))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    rooms = db.relationship("Room", back_populates="building", passive_deletes="all")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "code": self.code,
            "location": self.location,
            "description": self.description,
            "created_at": iso(self.created_at),
        }
