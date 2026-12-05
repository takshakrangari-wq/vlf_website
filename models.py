"""
models.py - Database tables for VLF.

User          -> a student account
FoundItem     -> something a student FOUND and uploaded
LostReport    -> something a student LOST and is looking for
LoginAttempt  -> one FAILED login (used to block password guessing)

Counts (items found, returned, ...) are never stored. They are always
calculated with queries, so they can never get out of date.
"""
from datetime import datetime, timedelta

from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

from config import NEW_BADGE_HOURS, get_category

db = SQLAlchemy()


class User(UserMixin, db.Model):
    """A student. UserMixin gives Flask-Login what it needs (is_authenticated etc.)."""
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    prn = db.Column(db.String(30), unique=True, nullable=False)
    phone = db.Column(db.String(10), nullable=False)
    branch = db.Column(db.String(50), nullable=False)
    division = db.Column(db.String(10), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    # New accounts start with their PRN as the password, so they MUST pick
    # their own password the first time they log in.
    must_change_password = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    # One user -> many found items / lost reports
    found_items = db.relationship("FoundItem", backref="finder", lazy="dynamic")
    lost_reports = db.relationship("LostReport", backref="owner", lazy="dynamic")

    def set_password(self, password):
        """Never store the real password, only a secure hash of it."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def initials(self):
        """'Priya Sharma' -> 'PS' (used for the avatar circle)."""
        parts = self.full_name.split()
        if not parts:
            return "?"
        if len(parts) == 1:
            return parts[0][:2].upper()
        return (parts[0][0] + parts[-1][0]).upper()

    @property
    def first_name(self):
        return self.full_name.split()[0] if self.full_name.split() else self.full_name

    def __repr__(self):
        return f"<User {self.email}>"


class ItemMixin:
    """Helpers shared by FoundItem and LostReport (so we don't write them twice)."""

    @property
    def is_new(self):
        """Posted within the last NEW_BADGE_HOURS hours?"""
        return datetime.now() - self.created_at < timedelta(hours=NEW_BADGE_HOURS)

    @property
    def category_info(self):
        """Full category dict (name + icon). Falls back to 'Others'."""
        return get_category(self.category) or get_category("others")


class FoundItem(ItemMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    item_name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False, index=True)
    description = db.Column(db.Text, nullable=False)
    location_found = db.Column(db.String(150), nullable=False)
    date_found = db.Column(db.Date, nullable=False)
    image_filename = db.Column(db.String(100), nullable=True)  # None = no photo
    status = db.Column(db.String(20), nullable=False, default="available", index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now, index=True)
    returned_at = db.Column(db.DateTime, nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)

    @property
    def is_returned(self):
        return self.status == "returned"

    def __repr__(self):
        return f"<FoundItem {self.id} {self.item_name!r} ({self.status})>"


class LostReport(ItemMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    item_name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False, index=True)
    description = db.Column(db.Text, nullable=False)
    location_lost = db.Column(db.String(150), nullable=False)
    date_lost = db.Column(db.Date, nullable=False)
    image_filename = db.Column(db.String(100), nullable=True)
    status = db.Column(db.String(20), nullable=False, default="searching", index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now, index=True)
    recovered_at = db.Column(db.DateTime, nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)

    @property
    def is_recovered(self):
        return self.status == "recovered"

    def __repr__(self):
        return f"<LostReport {self.id} {self.item_name!r} ({self.status})>"


class LoginAttempt(db.Model):
    """One failed login for an email address. We count the recent ones to
    lock out password guessing (see LOGIN_MAX_ATTEMPTS in config.py)."""
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), nullable=False, index=True)
    attempted_at = db.Column(db.DateTime, nullable=False, default=datetime.now, index=True)
