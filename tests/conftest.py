"""
Shared test setup. Every test gets a brand-new app with its own temporary
database and upload folder, so tests never touch your real vlf.db or photos.

Run all tests from the project folder with:   pytest
"""
import io
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
# Importing app.py builds a module-level `app`; keep that one in memory too
os.environ["DATABASE_URL"] = "sqlite://"
os.environ.pop("VLF_ENV", None)

from app import create_app  # noqa: E402
from models import FoundItem, LostReport, User, db  # noqa: E402


@pytest.fixture
def app(tmp_path):
    test_app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'test.db'}",
        "UPLOAD_FOLDER": str(tmp_path / "uploads"),
        "WTF_CSRF_ENABLED": False,
    })
    yield test_app
    with test_app.app_context():
        db.session.remove()
        db.engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def html(response):
    """The page as text, with &amp; &#39; etc. decoded, so tests can look for
    the words people actually see. (test_text_is_escaped uses the raw HTML.)"""
    import html as html_lib
    return html_lib.unescape(response.get_data(as_text=True))


def make_user(app, email="priya.12210001@vit.edu", password="password123",
              branch="CE", must_change=False, full_name=None):
    """Create a user straight in the database (fast). Returns the user id."""
    from forms import parse_college_email
    clean, name, prn = parse_college_email(email)
    with app.app_context():
        user = User(full_name=full_name or name, email=clean, prn=prn, phone="9876543210",
                    branch=branch, division="A", must_change_password=must_change)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return user.id


def login(client, email="priya.12210001@vit.edu", password="password123"):
    return client.post("/login", data={"email": email, "password": password})


def sign_up(client, email, phone="9876543210", branch="CE", division="A", full_name=""):
    """Both sign-up steps. Returns the step-2 response."""
    step1 = client.post("/register", data={"email": email})
    assert step1.status_code == 302 and step1.headers["Location"].startswith("/register/details"), html(step1)
    return client.post("/register/details", data={"full_name": full_name, "phone": phone,
                                                  "branch": branch, "division": division})


def photo_bytes(size=(4000, 3000), fmt="JPEG", mode="RGB", exif=True):
    """An in-memory test photo (big, like a phone camera's)."""
    from PIL import Image
    image = Image.new(mode, size, (255, 212, 0) if mode == "RGB" else (255, 212, 0, 128))
    buffer = io.BytesIO()
    kwargs = {}
    if exif and fmt == "JPEG":
        data = Image.Exif()
        data[0x010F] = "TestPhone"     # camera maker
        data[0x0112] = 6               # "rotate 90°" orientation flag
        kwargs["exif"] = data
    image.save(buffer, fmt, **kwargs)
    buffer.seek(0)
    return buffer


def add_found(app, user_id, name="Black wallet", category="wallets-bags", place="Library",
              when=None, status="available", created=None):
    from datetime import date, datetime
    with app.app_context():
        item = FoundItem(item_name=name, category=category, description="A test item description",
                         location_found=place, date_found=when or date.today(),
                         user_id=user_id, status=status, created_at=created or datetime.now())
        db.session.add(item)
        db.session.commit()
        return item.id


def add_lost(app, user_id, name="Red umbrella", category="clothing-bottles", place="Canteen"):
    from datetime import date
    with app.app_context():
        report = LostReport(item_name=name, category=category, description="A test lost report",
                            location_lost=place, date_lost=date.today(), user_id=user_id)
        db.session.add(report)
        db.session.commit()
        return report.id
