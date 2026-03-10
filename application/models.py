from .database import db
from datetime import datetime

#User table- stores login credentials for all roles
class User(db.Model):
    __tablename__ = 'user'
    id = db.Column(db.Integer(), primary_key=True)
    username = db.Column(db.String(), unique=True, nullable=False)
    password = db.Column(db.String(), nullable=False)
    type = db.Column(db.String(), default="student", nullable=False)
    blocked = db.Column(db.Boolean(), default=False, nullable=False)
    company = db.relationship('Company', backref='user', cascade="all, delete-orphan")
    student = db.relationship('Student', backref='user', cascade="all, delete-orphan")

#Company table- company profile details
class Company(db.Model):
    __tablename__ = 'company'
    id = db.Column(db.Integer(), primary_key=True)
    user_id = db.Column(db.Integer(), db.ForeignKey('user.id', ondelete="CASCADE"), nullable=False)
    company_name = db.Column(db.String(), nullable=False)
    email = db.Column(db.String(), nullable=False)
    hr_contact = db.Column(db.String(), nullable=True)
    website = db.Column(db.String(), nullable=True)
    description = db.Column(db.String(), nullable=True)
    approved = db.Column(db.Boolean(), default=False, nullable=False)
    drives = db.relationship('Drive', backref='company', cascade="all, delete-orphan")

#Student table- student profile details
class Student(db.Model):
    __tablename__ = 'student'
    id = db.Column(db.Integer(), primary_key=True)
    user_id = db.Column(db.Integer(), db.ForeignKey('user.id', ondelete="CASCADE"), nullable=False)
    name = db.Column(db.String(), nullable=False)
    email = db.Column(db.String(), nullable=False)
    phone = db.Column(db.String(), nullable=True)
    department = db.Column(db.String(), nullable=True)
    cgpa = db.Column(db.String(), nullable=True)
    resume_path = db.Column(db.String(), nullable=True)
    applications = db.relationship('Application', backref='student', cascade="all, delete-orphan")

#Drive table - placement drives created by companies
class Drive(db.Model):
    __tablename__ = 'drive'
    id = db.Column(db.Integer(), primary_key=True)
    company_id = db.Column(db.Integer(), db.ForeignKey('company.id', ondelete="CASCADE"), nullable=False)
    drive_name = db.Column(db.String(), nullable=False)
    job_title = db.Column(db.String(), nullable=False)
    description = db.Column(db.String(), nullable=True)
    salary = db.Column(db.String(), nullable=True)
    location = db.Column(db.String(), nullable=True)
    eligibility = db.Column(db.String(), nullable=True)
    deadline = db.Column(db.String(), nullable=False)
    status = db.Column(db.String(), default="Approved", nullable=False)  # Approved, Closed, Cancelled
    applications = db.relationship('Application', backref='drive', cascade="all, delete-orphan")

#Application table - student applications for drives
class Application(db.Model):
    __tablename__ = 'application'
    id = db.Column(db.Integer(), primary_key=True)
    student_id = db.Column(db.Integer(), db.ForeignKey('student.id', ondelete="CASCADE"), nullable=False)
    drive_id = db.Column(db.Integer(), db.ForeignKey('drive.id', ondelete="CASCADE"), nullable=False)
    date_applied = db.Column(db.String(), nullable=False)
    status = db.Column(db.String(), default="Applied", nullable=False)  # Applied, Shortlisted, Selected, Rejected
    interview_type = db.Column(db.String(), nullable=True)
    remark = db.Column(db.String(), nullable=True)
