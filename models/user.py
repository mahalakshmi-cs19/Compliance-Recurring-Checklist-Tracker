from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from models import db

class User(UserMixin, db.Model):
    __tablename__ = 'users'

    ROLE_ADMIN = 'ADMIN'
    ROLE_OPERATOR = 'OPERATOR'
    ROLE_AUDITOR = 'AUDITOR'
    ROLES = [ROLE_ADMIN, ROLE_OPERATOR, ROLE_AUDITOR]

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), nullable=False, default=ROLE_OPERATOR)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    reset_otp = db.Column(db.String(6), nullable=True)
    reset_otp_expiry = db.Column(db.DateTime, nullable=True)

    # Relationships
    created_templates = db.relationship('ChecklistTemplate', backref='creator', lazy=True, foreign_keys='ChecklistTemplate.created_by_id')
    completed_tasks = db.relationship('TaskInstance', backref='completer', lazy=True, foreign_keys='TaskInstance.completed_by_id')
    uploaded_evidences = db.relationship('TaskEvidence', backref='uploader', lazy=True, foreign_keys='TaskEvidence.uploaded_by_id')
    audit_logs = db.relationship('AuditLog', backref='user', lazy=True, foreign_keys='AuditLog.user_id')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self):
        return self.role == self.ROLE_ADMIN

    @property
    def is_operator(self):
        return self.role == self.ROLE_OPERATOR

    @property
    def is_auditor(self):
        return self.role == self.ROLE_AUDITOR

    @property
    def can_manage_checklists(self):
        return self.is_admin

    @property
    def can_complete_tasks(self):
        return self.is_admin or self.is_operator

    @property
    def can_view_audit(self):
        return self.is_admin or self.is_auditor

    @property
    def can_manage_users(self):
        return self.is_admin

    def generate_reset_otp(self):
        import random
        from datetime import datetime, timedelta
        otp = f"{random.randint(100000, 999999)}"
        self.reset_otp = otp
        self.reset_otp_expiry = datetime.utcnow() + timedelta(minutes=10)
        return otp

    def verify_reset_otp(self, otp_attempt):
        from datetime import datetime
        if not self.reset_otp or not self.reset_otp_expiry:
            return False, "No OTP request found. Please request a new verification code."
        if datetime.utcnow() > self.reset_otp_expiry:
            return False, "The OTP code has expired. Please request a new one."
        if str(self.reset_otp).strip() != str(otp_attempt).strip():
            return False, "Invalid OTP code. Please enter the correct 6-digit code."
        return True, "OTP verified successfully."

    def clear_reset_otp(self):
        self.reset_otp = None
        self.reset_otp_expiry = None

    def __repr__(self):
        return f'<User {self.username} ({self.role})>'
