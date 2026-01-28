from flask_login import UserMixin
from datetime import datetime
from extensions import db
from werkzeug.security import generate_password_hash, check_password_hash

class User(UserMixin, db.Model):
    __tablename__ = 'employees'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    # Use Text to accommodate modern password hashes (e.g., scrypt) that exceed 128 chars
    password_hash = db.Column(db.Text, nullable=False)
    face_embedding = db.Column(db.PickleType)  # Stores face embedding
    is_admin = db.Column(db.Boolean, default=False)
    role = db.Column(db.String(20), default='employee')
    department = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Updated relationship name to avoid conflict
    attendance = db.relationship('Attendance', backref='user', lazy=True, cascade='all, delete-orphan')
    
    def set_password(self, password):
        """Set the password hash for the user."""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Verify if the provided password matches the stored hash."""
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.name}>'
    
    def get_id(self):
        """Return the user ID as a string (required by Flask-Login)."""
        return str(self.id)