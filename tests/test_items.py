"""Upload found items (with Pillow), search + filters, details,
mark returned / recovered (owner only), report lost."""
import io
import os
import re
from datetime import date, datetime, timedelta

from PIL import Image

from conftest import add_found, add_lost, html, login, make_user, photo_bytes
from models import FoundItem, LostReport, db


def upload(client, photo=None, filename="IMG_0001.JPG", **overrides):
    data = {"item_name": "Black boAt earphones", "category": "electronics",
            "description": "Black case with a scratch on the lid", "location_found": "Library 2nd floor",
            "date_found": date.today().isoformat()}
    data.update(overrides)
    if photo is not None:
        data["photo"] = (photo, filename)
    return client.post("/upload", data=data, content_type="multipart/form-data")


# ---------------------------------------------------------------------------
# Upload + Pillow compression
# ---------------------------------------------------------------------------
def test_upload_found_item_with_photo_is_compressed(client, app):
    uid = make_user(app)
    login(client)
    original = photo_bytes((4000, 3000))
    original_size = len(original.getvalue())
    response = upload(client, original)
    assert response.status_code == 302 and "/upload/success/" in response.headers["Location"]

    with app.app_context():
        item = FoundItem.query.one()
        assert item.user_id == uid and item.status == "available"
        path = os.path.join(app.config["UPLOAD_FOLDER"], item.image_filename)
    assert item.image_filename.endswith(".jpg")
    saved = Image.open(path)
    assert saved.format == "JPEG"
    assert max(saved.size) == 1600                        # shrunk
    assert saved.size == (1200, 1600)                     # EXIF "rotate 90°" applied
    assert len(saved.getexif()) == 0                      # EXIF (and GPS) removed
    assert os.path.getsize(path) < original_size

    page = html(client.get(response.headers["Location"]))
    assert "Thank you, Priya!" in page
    assert f"/static/uploads/{item.image_filename}" in html(client.get(f"/item/{item.id}"))


def test_transparent_png_and_webp_accepted(client, app):
    make_user(app)
    login(client)
    assert upload(client, photo_bytes((800, 600), "PNG", "RGBA"), "pic.png").status_code == 302
    assert upload(client, photo_bytes((800, 600), "WEBP"), "pic.webp").status_code == 302
    with app.app_context():
        assert FoundItem.query.count() == 2


def test_fake_image_rejected(client, app):
    make_user(app)
    login(client)
    response = upload(client, io.BytesIO(b"this is not a picture at all"), "photo.jpg")
    assert "doesn't look like a real image" in html(response)
    response = upload(client, io.BytesIO(b"\xff\xd8\xff\xe0" + b"broken" * 50), "photo.jpg")
    assert "doesn't look like a real image" in html(response)
    response = upload(client, io.BytesIO(b"GIF89a....."), "anim.gif")
    assert "Only JPG, JPEG, PNG or WEBP" in html(response)
    with app.app_context():
        assert FoundItem.query.count() == 0
    assert os.listdir(app.config["UPLOAD_FOLDER"]) == []


def test_upload_without_photo_and_validation(client, app):
    make_user(app)
    login(client)
    assert upload(client).status_code == 302          # photo is optional
    future = (date.today() + timedelta(days=2)).isoformat()
    page = html(upload(client, date_found=future, item_name="   "))
    assert "can't be in the future" in page and "Please enter the item name." in page


def test_upload_needs_login(client):
    response = client.get("/upload")
    assert response.status_code == 302 and response.headers["Location"].startswith("/login")


# ---------------------------------------------------------------------------
# Search + filters
# ---------------------------------------------------------------------------
def names(page):
    return re.findall(r'<h3 class="item-name">([^<]+)</h3>', page)


def test_search_and_filters(client, app):
    uid = make_user(app)
    now = datetime.now()
    add_found(app, uid, "Old calculator", "electronics", "Room A-204",
              when=date.today() - timedelta(days=10), created=now - timedelta(days=10))
    add_found(app, uid, "Blue bottle", "clothing-bottles", "Gym", created=now - timedelta(hours=5))
    add_found(app, uid, "Black wallet", "wallets-bags", "Library", created=now - timedelta(hours=1))
    add_found(app, uid, "Returned keys", "keys", "Canteen", status="returned", created=now)

    # Newest first, returned items hidden by default
    assert names(html(client.get("/browse"))) == ["Black wallet", "Blue bottle", "Old calculator"]
    # Text search (name, description or place, any case)
    assert names(html(client.get("/browse?q=LIBRARY"))) == ["Black wallet"]
    # Category filter
    assert names(html(client.get("/browse?category=electronics"))) == ["Old calculator"]
    # Date range (also works when the dates are the wrong way round)
    week_ago = (date.today() - timedelta(days=7)).isoformat()
    assert "Old calculator" not in names(html(client.get(f"/browse?date_from={week_ago}")))
    swapped = names(html(client.get(f"/browse?date_from={date.today()}&date_to={week_ago}")))
    assert swapped == ["Black wallet", "Blue bottle"]
    # Show returned
    assert names(html(client.get("/browse?show_returned=1")))[0] == "Returned keys"
    # Empty result
    page = html(client.get("/browse?q=zzzz"))
    assert "0 items" in page and "clear the filters" in page


def test_lost_reports_tab(client, app):
    uid = make_user(app)
    add_lost(app, uid, "Red umbrella")
    page = html(client.get("/browse?tab=lost"))
    assert "Red umbrella" in page and "1 report" in page


def test_text_is_escaped(client, app):
    uid = make_user(app)
    add_found(app, uid, '<script>alert("x")</script>')
    raw_page = client.get("/browse").get_data(as_text=True)
    assert "<script>alert" not in raw_page and "&lt;script&gt;" in raw_page


# ---------------------------------------------------------------------------
# Item detail + mark returned (owner only)
# ---------------------------------------------------------------------------
def test_contact_details_hidden_until_login(client, app):
    uid = make_user(app)
    item_id = add_found(app, uid)
    page = html(client.get(f"/item/{item_id}"))
    assert "Log in to see the finder" in page and "98765" not in page
    make_user(app, "rohan.12210002@vit.edu")
    login(client, "rohan.12210002@vit.edu")
    page = html(client.get(f"/item/{item_id}"))
    assert "+91 98765 43210" in page and "wa.me/919876543210" in page


def test_mark_returned_owner_only(client, app):
    owner = make_user(app)
    item_id = add_found(app, owner, "Black wallet")
    make_user(app, "rohan.12210002@vit.edu")

    # Not logged in -> login page
    assert client.get(f"/item/{item_id}/return").headers["Location"].startswith("/login")

    # Another student -> 403 for the page AND the POST
    login(client, "rohan.12210002@vit.edu")
    assert "Mark as Returned" not in html(client.get(f"/item/{item_id}"))
    assert client.get(f"/item/{item_id}/return").status_code == 403
    response = client.post(f"/item/{item_id}/return")
    assert response.status_code == 403 and "Not allowed" in html(response)
    client.get("/logout")

    # The owner sees an "Are you sure?" page, then confirms
    login(client)
    assert f'href="/item/{item_id}/return"' in html(client.get(f"/item/{item_id}"))
    page = html(client.get(f"/item/{item_id}/return?next=/profile"))
    assert "Are you sure?" in page and "Black wallet" in page and 'name="next" type="hidden" value="/profile"' in page
    response = client.post(f"/item/{item_id}/return", data={"next": "/profile"})
    assert response.headers["Location"] == "/profile"
    with app.app_context():
        item = db.session.get(FoundItem, item_id)
        assert item.status == "returned" and item.returned_at is not None
    # Already returned -> back to the item with a message
    assert client.get(f"/item/{item_id}/return").status_code == 302
    page = html(client.get("/profile"))
    assert '<span class="stat-number">1</span>' in page and "You've helped return" in page


def test_unknown_item_is_404(client):
    response = client.get("/item/999")
    assert response.status_code == 404 and "Page not found" in html(response)


# ---------------------------------------------------------------------------
# Report lost + mark recovered
# ---------------------------------------------------------------------------
def test_report_lost_and_mark_recovered(client, app):
    make_user(app)
    login(client)
    response = client.post("/report-lost", data={
        "item_name": "Casio calculator", "category": "electronics",
        "description": "fx-991ES with my name on the back", "location_lost": "Canteen",
        "date_lost": date.today().isoformat(), "photo": (photo_bytes((1200, 900)), "calc.jpg")},
        content_type="multipart/form-data")
    assert response.status_code == 302
    with app.app_context():
        report = LostReport.query.one()
        report_id = report.id
        assert report.status == "searching" and report.image_filename.endswith(".jpg")

    # Profile counts the lost report
    assert '<span class="stat-sub">0 recovered</span>' in html(client.get("/profile"))

    # Another student can't mark it recovered
    client.get("/logout")
    make_user(app, "rohan.12210002@vit.edu")
    login(client, "rohan.12210002@vit.edu")
    assert client.get(f"/lost/{report_id}/recover").status_code == 403
    assert client.post(f"/lost/{report_id}/recover").status_code == 403
    client.get("/logout")

    login(client)
    assert "Are you sure?" in html(client.get(f"/lost/{report_id}/recover"))
    client.post(f"/lost/{report_id}/recover")
    with app.app_context():
        assert db.session.get(LostReport, report_id).status == "recovered"
    assert '<span class="stat-sub">1 recovered</span>' in html(client.get("/profile"))
