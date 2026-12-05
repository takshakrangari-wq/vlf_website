"""
seed.py - Demo data for presentations. It does NOTHING unless you ask:

    python seed.py --demo    -> adds demo users, found items and lost reports
                                (only if the database is empty)
    python seed.py --reset   -> DELETES all users, found items, lost reports
                                and uploaded photos (asks you to confirm)
    python seed.py --reset --demo   -> wipe, then add the demo data

The live site starts completely empty: just run `python app.py`.
Demo users get a password that is printed when the data is added, so you can
log in straight away. It is random each time, or set VLF_DEMO_PASSWORD (in the
environment or .env) to choose it. No password is written in this file.
To show the "first login" flow, sign up a new account.
"""
import sys
from datetime import date, datetime, timedelta

import os
import secrets

from app import create_app
from config import MIN_PASSWORD_LENGTH, UPLOAD_FOLDER
from models import FoundItem, LoginAttempt, LostReport, User, db

# Never hard-coded: read from VLF_DEMO_PASSWORD, or a random one (16 characters)
DEMO_PASSWORD = os.environ.get("VLF_DEMO_PASSWORD") or secrets.token_urlsafe(12)

USERS = [
    dict(full_name="Priya Sharma", email="priya.12210001@vit.edu", prn="12210001",
         phone="9876543210", branch="CE", division="A"),
    dict(full_name="Rohan Deshmukh", email="rohan.12210002@vit.edu", prn="12210002",
         phone="9123456780", branch="MECH", division="D"),
    dict(full_name="Sneha Patil", email="sneha.12210003@vu.edu", prn="12210003",
         phone="9988776655", branch="AIDS", division="C"),
]

# user = index into USERS. hours_ago sets created_at, so some items get "NEW".
FOUND_ITEMS = [
    dict(user=0, item_name="Black boAt Airdopes", category="electronics",
         description="Black earbuds in a matte case, small scratch on the lid. 'R.K.' written inside.",
         location_found="Library 2nd floor, near the window seats", days=0, hours_ago=3),
    dict(user=1, item_name="Casio fx-991ES Calculator", category="electronics",
         description="Grey scientific calculator with a cat sticker on the back.",
         location_found="Room A-204 (Maths tutorial)", days=1, hours_ago=20),
    dict(user=2, item_name="Silver chain with heart pendant", category="jewellery",
         description="Thin silver chain, small heart pendant. Clasp is slightly bent.",
         location_found="Girls' common room", days=2, hours_ago=40),
    dict(user=0, item_name="Brown leather wallet", category="wallets-bags",
         description="Brown bi-fold wallet with some cash and a metro card. No ID inside.",
         location_found="Canteen, table near the juice counter", days=3, hours_ago=72),
    dict(user=1, item_name="College ID card – 2nd year IT", category="id-documents",
         description="Student ID card on a blue lanyard. Name starts with 'Om'.",
         location_found="Main gate security cabin", days=4, hours_ago=96),
    dict(user=2, item_name="Engineering Mechanics textbook", category="books-stationery",
         description="Lots of pencil notes and yellow highlighting in chapter 3.",
         location_found="Seminar hall, back row", days=5, hours_ago=120),
    dict(user=0, item_name="Honda Activa key", category="keys",
         description="Single scooter key with a red Spider-Man keychain.",
         location_found="Two-wheeler parking, near gate 2", days=6, hours_ago=150),
    # --- returned ones ---
    dict(user=0, item_name="Blue Milton water bottle", category="clothing-bottles",
         description="1 litre steel bottle, blue, with a dent at the bottom.",
         location_found="Basketball court bench", days=8, hours_ago=190, returned=True),
    dict(user=1, item_name="Grey hoodie (size M)", category="clothing-bottles",
         description="Plain grey hoodie, 'Decathlon' tag, pen mark on the left sleeve.",
         location_found="Workshop changing room", days=10, hours_ago=240, returned=True),
    dict(user=0, item_name="Black umbrella", category="others",
         description="Foldable black umbrella with a wooden handle.",
         location_found="B-block staircase", days=12, hours_ago=290, returned=True),
]

LOST_REPORTS = [
    dict(user=1, item_name="Spectacles in a brown case", category="others",
         description="Black rectangular frame, brown hard case with 'Lenskart' printed.",
         location_lost="Library reading hall or canteen", days=0, hours_ago=5),
    dict(user=2, item_name="OnePlus phone charger", category="electronics",
         description="Red 65W charger with a white cable. Small tape on the plug.",
         location_lost="Computer lab 3", days=1, hours_ago=30),
    dict(user=0, item_name="Room key with green tag", category="keys",
         description="Two keys on a ring with a green plastic tag saying 'H-12'.",
         location_lost="Somewhere between the hostel and B-block", days=3, hours_ago=80),
    dict(user=1, item_name="Drawing kit (blue box)", category="books-stationery",
         description="Blue box with a mini-drafter and set squares, name 'Rohan D' inside the lid.",
         location_lost="ED drawing hall", days=9, hours_ago=210, recovered=True),
]


def reset_everything():
    """Delete every user, found item, lost report, login attempt and photo."""
    FoundItem.query.delete()
    LostReport.query.delete()
    LoginAttempt.query.delete()
    User.query.delete()
    db.session.commit()
    removed = 0
    for name in os.listdir(UPLOAD_FOLDER):
        if name != ".gitkeep":
            os.remove(os.path.join(UPLOAD_FOLDER, name))
            removed += 1
    print(f"Deleted all users, found items and lost reports, and {removed} uploaded photo(s).")


def add_demo_data():
    if User.query.count() > 0:
        print("The database already has users, so no demo data was added.")
        print("Run `python seed.py --reset --demo` to wipe it and add the demo data.")
        return

    if len(DEMO_PASSWORD) < MIN_PASSWORD_LENGTH:
        print(f"VLF_DEMO_PASSWORD must be at least {MIN_PASSWORD_LENGTH} characters. Nothing was added.")
        return

    now = datetime.now()

    users = []
    for i, data in enumerate(USERS):
        user = User(**data, created_at=now - timedelta(days=30 - i * 5),
                    must_change_password=False)
        user.set_password(DEMO_PASSWORD)
        db.session.add(user)
        users.append(user)
    db.session.flush()  # gives each user an id

    for data in FOUND_ITEMS:
        data = dict(data)  # copy so we can pop keys safely
        returned = data.pop("returned", False)
        item = FoundItem(
            user_id=users[data.pop("user")].id,
            date_found=date.today() - timedelta(days=data.pop("days")),
            created_at=now - timedelta(hours=data.pop("hours_ago")),
            **data,
        )
        if returned:
            item.status = "returned"
            item.returned_at = now - timedelta(days=1)
        db.session.add(item)

    for data in LOST_REPORTS:
        data = dict(data)
        recovered = data.pop("recovered", False)
        report = LostReport(
            user_id=users[data.pop("user")].id,
            date_lost=date.today() - timedelta(days=data.pop("days")),
            created_at=now - timedelta(hours=data.pop("hours_ago")),
            **data,
        )
        if recovered:
            report.status = "recovered"
            report.recovered_at = now - timedelta(days=2)
        db.session.add(report)

    db.session.commit()

    print(f"Added {len(USERS)} users, {len(FOUND_ITEMS)} found items "
          f"and {len(LOST_REPORTS)} lost reports.\n")
    print("Demo logins (password for all: " + DEMO_PASSWORD + ")")
    print("-" * 52)
    for user in users:
        found = FoundItem.query.filter_by(user_id=user.id).count()
        print(f"  {user.email:<28} {user.full_name} ({found} found)")
    print("-" * 52)


def main():
    want_demo = "--demo" in sys.argv
    want_reset = "--reset" in sys.argv
    if not (want_demo or want_reset):
        print(__doc__)
        print("Nothing was changed.")
        return

    app = create_app()
    with app.app_context():
        if want_reset:
            answer = input("This permanently deletes ALL users, items, lost reports and photos. "
                           "Type RESET to continue: ")
            if answer.strip() != "RESET":
                print("Cancelled. Nothing was deleted.")
                return
            reset_everything()
        if want_demo:
            add_demo_data()


if __name__ == "__main__":
    main()
