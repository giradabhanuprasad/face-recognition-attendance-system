from datetime import datetime
from extensions import db
from sqlalchemy.exc import SQLAlchemyError

class Attendance(db.Model):
    __tablename__ = 'attendance'
    
    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey('employees.id', ondelete='CASCADE'), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    time_in = db.Column(db.DateTime, nullable=False)
    time_out = db.Column(db.DateTime)
    status = db.Column(db.String(20), default='present')
    
    def __repr__(self):
        return f'<Attendance {self.employee_id} {self.timestamp}>'
    
    def set_time_out(self, time_out=None):
        """Set the time_out for the attendance record."""
        try:
            self.time_out = time_out or datetime.utcnow()
            db.session.commit()
        except SQLAlchemyError as e:
            db.session.rollback()
            raise Exception(f"Failed to set time out: {str(e)}")
    
    @classmethod
    def get_user_attendance(cls, employee_id, start_date=None, end_date=None):
        """Get attendance records for a specific employee within a date range."""
        try:
            query = cls.query.filter_by(employee_id=employee_id)
            if start_date:
                query = query.filter(cls.timestamp >= start_date)
            if end_date:
                query = query.filter(cls.timestamp <= end_date)
            return query.order_by(cls.timestamp.desc()).all()
        except SQLAlchemyError as e:
            raise Exception(f"Failed to get user attendance: {str(e)}")
    
    @classmethod
    def get_all_attendance(cls, start_date=None, end_date=None):
        """Get all attendance records within a date range."""
        try:
            query = cls.query
            if start_date:
                query = query.filter(cls.timestamp >= start_date)
            if end_date:
                query = query.filter(cls.timestamp <= end_date)
            return query.order_by(cls.timestamp.desc()).all()
        except SQLAlchemyError as e:
            raise Exception(f"Failed to get all attendance: {str(e)}")
    
    @classmethod
    def mark_attendance(cls, employee_id, time_in=None, status='present'):
        """Mark attendance for an employee with the given status."""
        try:
            now = time_in or datetime.utcnow()
            today = now.date()
            existing = cls.query.filter_by(employee_id=employee_id).filter(cls.timestamp >= today).first()
            if existing:
                return existing
            
            attendance = cls(
                employee_id=employee_id,
                timestamp=now,
                time_in=now,
                status=status
            )
            db.session.add(attendance)
            db.session.commit()
            return attendance
        except SQLAlchemyError as e:
            db.session.rollback()
            raise Exception(f"Failed to mark attendance: {str(e)}")
    
    def calculate_hours_worked(self):
        """Calculate hours worked based on time_in and time_out."""
        if self.time_in and self.time_out:
            delta = self.time_out - self.time_in
            return delta.total_seconds() / 3600  # Convert to hours
        return 0.0