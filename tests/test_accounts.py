"""Sign up (two steps), login, forced password change, lockout, profile."""
from datetime import datetime, timedelta

import pytest

from config import BRANCHES
from conftest import html, login, make_user, sign_up
from models import LoginAttempt, User, db


# ---------------------------------------------------------------------------
# Two-step sign-up
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("email, name, prn", [
    ("rahul.12345678@vit.edu", "Rahul", "12345678"),
    ("Amit.87654321@VU.edu", "Amit", "87654321"),
])
def test_two_step_signup_both_domains(client, app, email, name, prn):
    step1 = client.post("/register", data={"email": email})
    assert step1.status_code == 302
    assert step1.headers["Location"] == "/register/details"

    # Step 2 shows what the SERVER read from the email
    page = html(client.get("/register/details"))
    assert f"<strong>{name}</strong>" in page and f"<strong>{prn}</strong>" in page
    assert f'value="{name}"' in page          # name field is pre-filled

    done = client.post("/register/details", data={"full_name": "", "phone": "+91 98765-43210",
                                                  "branch": "CSE-AIML", "division": "B"})
    assert done.status_code == 302 and done.headers["Location"].startswith("/login?email=")
    with app.app_context():
        user = User.query.filter_by(prn=prn).one()
        assert user.email == email.lower()
        assert user.full_name == name
        assert user.phone == "9876543210"
        assert user.branch == "CSE-AIML"
        assert user.must_change_password is True
        assert user.check_password(prn)           # first password = PRN


@pytest.mark.parametrize("email", [
    "rahul.12345678@gmail.com", "rahul@vit.edu", "12345678@vit.edu", "rahul.12345678@vit.edu.com",
    "rahul.12345678@vitxedu", "rahul.12345678@vvu.edu", "rahul.12a45678@vit.edu", "",
])
def test_non_college_emails_rejected(client, email):
    response = client.post("/register", data={"email": email})
    assert response.status_code == 200
    if email:
        assert "Please use your college email (name.prn@vit.edu or name.prn@vu.edu)" in html(response)
    with client.session_transaction() as session:
        assert "signup_email" not in session


def test_prn_unique_across_domains(client, app):
    make_user(app, "priya.12210001@vit.edu")
    response = client.post("/register", data={"email": "someone.12210001@vu.edu"})
    assert "An account with this PRN already exists" in html(response)
    response = client.post("/register", data={"email": "priya.12210001@vit.edu"})
    assert "An account with this email already exists" in html(response)


def test_step_two_needs_step_one(client):
    response = client.get("/register/details")
    assert response.status_code == 302 and response.headers["Location"] == "/register"


def test_signup_branch_must_be_valid(client, app):
    client.post("/register", data={"email": "neha.11112222@vit.edu"})
    for bad in ["", "Computer", "IT", "ce", "<script>"]:
        response = client.post("/register/details", data={"phone": "9876543210", "branch": bad,
                                                          "division": "A"})
        assert "Please select a valid branch" in html(response)
    with app.app_context():
        assert User.query.count() == 0


def test_signup_lists_the_ten_branches_in_order(client):
    client.post("/register", data={"email": "neha.11112222@vit.edu"})
    page = html(client.get("/register/details"))
    positions = [page.index(f'value="{code}"') for code, _label in BRANCHES]
    assert positions == sorted(positions) and len(positions) == 10
    assert "Instrumentation & Control Engineering (ICE)" in page


# ---------------------------------------------------------------------------
# Login with PRN + forced password change
# ---------------------------------------------------------------------------
def test_login_with_prn_then_forced_password_change(client, app):
    sign_up(client, "rahul.12345678@vit.edu")
    response = login(client, "rahul.12345678@vit.edu", "12345678")
    assert response.headers["Location"].startswith("/set-password")

    # Every other page sends them back to /set-password
    for url in ["/", "/profile", "/upload", "/browse"]:
        assert client.get(url).headers["Location"].startswith("/set-password")

    assert "can't be the same as your PRN" in html(client.post(
        "/set-password", data={"new_password": "12345678", "confirm_password": "12345678"}))
    assert "at least 8 characters" in html(client.post(
        "/set-password", data={"new_password": "short", "confirm_password": "short"}))
    assert "don't match" in html(client.post(
        "/set-password", data={"new_password": "goodpass1", "confirm_password": "goodpass2"}))

    response = client.post("/set-password", data={"new_password": "mypassword9",
                                                  "confirm_password": "mypassword9"})
    assert response.status_code == 302
    assert client.get("/profile").status_code == 200

    client.get("/logout")
    assert login(client, "rahul.12345678@vit.edu", "12345678").status_code == 200   # PRN no longer works
    assert login(client, "rahul.12345678@vit.edu", "mypassword9").status_code == 302


def test_login_rejects_gmail(client):
    response = login(client, "someone@gmail.com", "whatever1")
    assert "Please use your college email" in html(response)


def test_wrong_password_same_message_as_unknown_user(client, app):
    make_user(app)
    a = html(login(client, "priya.12210001@vit.edu", "wrongpass"))
    b = html(login(client, "nobody.99999999@vit.edu", "wrongpass"))
    assert "Wrong email or password" in a and "Wrong email or password" in b


def test_lockout_after_five_failed_logins(client, app):
    make_user(app)
    for _ in range(5):
        login(client, "priya.12210001@vit.edu", "wrongpass")
    response = login(client, "priya.12210001@vit.edu", "password123")   # correct, but locked
    assert response.status_code == 429
    assert "Too many attempts, try again later." in html(response)
    # Another student is not affected
    make_user(app, "rohan.12210002@vit.edu")
    assert login(client, "rohan.12210002@vit.edu", "password123").status_code == 302


def test_lockout_ends_after_fifteen_minutes(client, app):
    make_user(app)
    with app.app_context():
        old = datetime.now() - timedelta(minutes=16)
        for _ in range(5):
            db.session.add(LoginAttempt(email="priya.12210001@vit.edu", attempted_at=old))
        db.session.commit()
    assert login(client).status_code == 302


def test_open_redirect_blocked(client, app):
    make_user(app)
    response = client.post("/login?next=https://evil.example.com",
                           data={"email": "priya.12210001@vit.edu", "password": "password123"})
    assert response.headers["Location"] == "/"


# ---------------------------------------------------------------------------
# Profile + edit profile
# ---------------------------------------------------------------------------
def test_profile_counts_start_at_zero(client, app):
    make_user(app)
    login(client)
    page = html(client.get("/profile"))
    assert page.count('<span class="stat-number">0</span>') == 3
    assert "You haven't found or lost anything yet" in page
    assert "Computer Engineering (CE)" in page


def test_profile_needs_login(client):
    response = client.get("/profile")
    assert response.status_code == 302 and response.headers["Location"].startswith("/login")


def test_edit_profile_new_branches(client, app):
    make_user(app)
    login(client)
    page = html(client.get("/profile/edit"))
    assert all(f'value="{code}"' in page for code, _ in BRANCHES)

    response = client.post("/profile/edit", data={"phone": "9123456780", "branch": "ENTC", "division": "C"})
    assert response.status_code == 302
    with app.app_context():
        user = User.query.one()
        assert (user.branch, user.phone, user.division) == ("ENTC", "9123456780", "C")
    assert "E&TC" in html(client.get("/profile"))

    response = client.post("/profile/edit", data={"phone": "9123456780", "branch": "Computer", "division": "C"})
    assert "Please select a valid branch" in html(response)


def test_edit_profile_change_password(client, app):
    make_user(app)
    login(client)
    data = {"phone": "9876543210", "branch": "CE", "division": "A",
            "new_password": "brandnew99", "confirm_new_password": "brandnew99"}
    assert "current password is not correct" in html(client.post(
        "/profile/edit", data={**data, "current_password": "nope"}))
    assert client.post("/profile/edit", data={**data, "current_password": "password123"}).status_code == 302
    client.get("/logout")
    assert login(client, password="brandnew99").status_code == 302


def test_old_branch_migration(app):
    from app import migrate_old_branches
    with app.app_context():
        for i, old in enumerate(["Computer", "IT", "Chemical", "Mechanical", "MECH"]):
            db.session.add(User(full_name="X", email=f"x.{1000000 + i}@vit.edu", prn=str(1000000 + i),
                                phone="9876543210", branch=old, division="A", password_hash="x"))
        db.session.commit()
        assert migrate_old_branches() == 4
        assert [u.branch for u in User.query.order_by(User.id)] == ["CE", "", "", "MECH", "MECH"]
        assert migrate_old_branches() == 0          # safe to run again


def test_empty_branch_asks_to_choose_on_login(client, app):
    make_user(app, branch="")
    login(client)
    assert "Please choose your branch in Edit Profile" in html(client.get("/"))
