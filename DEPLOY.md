# Deploying VLF on PythonAnywhere (free Beginner account)

These steps put VLF online at **`https://yourusername.pythonanywhere.com`**.

> Everywhere below, replace **`yourusername`** with your own PythonAnywhere
> username (all lowercase, exactly as it appears in the top-right corner).

**What you need:**

- a free PythonAnywhere account (<https://www.pythonanywhere.com> → *Pricing & signup* → *Create a Beginner account*)
- the file `vlf_deploy.zip`
- your secret key: 64 random characters (see step 4)

**What's in the zip:** the Python code (pages are built in `ui/`, there are no template files) and the `static` folder (background photo), plus `requirements.txt`,
`wsgi.py` and this guide. It does **not** contain `venv/`, `__pycache__/`, `vlf.db`,
uploaded photos or `.env`. The site therefore starts empty, and the database is created
automatically the first time it runs.

---

## Step 1 – Upload the zip

1. Log in to PythonAnywhere and open the **Files** tab.
2. Make sure you are in your home folder. The path at the top must read `/home/yourusername/`.
3. Click **Upload a file** and choose `vlf_deploy.zip`.

## Step 2 – Unzip it

1. Open the **Consoles** tab and click **Bash** under "Start a new console".
2. Run:

   ```bash
   cd ~
   unzip vlf_deploy.zip
   ls ~/vlf
   ```

   You should see `app.py`, `wsgi.py`, `requirements.txt`, `static`, `ui` and the other files.
   The project now lives in **`/home/yourusername/vlf`**.

## Step 3 – Create a virtualenv and install the requirements

Still in the Bash console, run:

```bash
mkvirtualenv --python=/usr/bin/python3.13 vlf-venv
pip install -r ~/vlf/requirements.txt
```

- When it finishes, the prompt starts with `(vlf-venv)`.
- VLF needs **Python 3.11 or newer**. If `python3.13` is not found, use the newest version
  PythonAnywhere offers (for example `python3.12`). Use **that same version** in step 5.
- Check the install worked:

  ```bash
  python -c "import flask, flask_login, flask_sqlalchemy, flask_wtf, dotenv; print('OK')"
  ```

  It should print `OK`.

> **Coming back later?** In a new console, run `workon vlf-venv` to switch the virtualenv back on.

## Step 4 – Add the secret key (`.env` file)

The secret key signs login sessions and protects forms. VLF **refuses to start online
without it**. Choose **one** of the two options below.

**Option A – use the key you were given:**

```bash
cd ~/vlf
echo "SECRET_KEY=PASTE-YOUR-64-CHARACTER-KEY-HERE" > .env
chmod 600 .env
```

**Option B – let the server make a brand-new one:**

```bash
cd ~/vlf
python -c "import secrets; print('SECRET_KEY=' + secrets.token_hex(32))" > .env
chmod 600 .env
```

Then check it:

```bash
cat ~/vlf/.env
```

You should see one line: `SECRET_KEY=` followed by 64 letters and numbers.

**Keep the key safe:**

- Never put the key in the zip, a screenshot, GitHub or a chat.
- If it ever leaks, make a new one and reload the site (step 9). Everyone will simply be logged out.

## Step 5 – Create the web app (manual configuration)

1. Open the **Web** tab and click **Add a new web app**, then **Next**.
2. When asked for a framework, choose **Manual configuration**.
   Do *not* choose "Flask": that option creates its own sample project.
3. Pick the **same Python version as in step 3** (for example *Python 3.13*), then click **Next**.
4. Your web app now exists at `yourusername.pythonanywhere.com`.

## Step 6 – Point the web app at your code and virtualenv

On the **Web** tab, scroll down and fill in these settings:

| Section | Setting | Value |
|---------|---------|-------|
| **Code** | Source code | `/home/yourusername/vlf` |
| **Code** | Working directory | `/home/yourusername/vlf` |
| **Virtualenv** | Enter path to a virtualenv | `/home/yourusername/.virtualenvs/vlf-venv` |

To change a value, click it, type, then press the ✓ tick.

## Step 7 – Edit the WSGI file

1. In the **Code** section, click the link next to **WSGI configuration file**.
   It looks like `/var/www/yourusername_pythonanywhere_com_wsgi.py`.
2. The editor opens. **Delete everything** in the file, which is a big commented-out example.
3. Paste exactly this, changing `yourusername`:

   ```python
   # PythonAnywhere WSGI file for VLF
   import sys

   project_home = "/home/yourusername/vlf"
   if project_home not in sys.path:
       sys.path.insert(0, project_home)

   # wsgi.py loads .env (SECRET_KEY), switches on production mode
   # (debug off, HTTPS-only cookies) and creates the Flask app.
   from wsgi import application
   ```

4. Click **Save** (top right).

## Step 8 – Static files and HTTPS

1. Back on the **Web** tab, find the **Static files** section.
2. Click **Enter URL** and **Enter path**, and add this row:

   | URL | Directory |
   |-----|-----------|
   | `/static/` | `/home/yourusername/vlf/static/` |

   - This makes PythonAnywhere serve the CSS, JavaScript, background image and uploaded
     photos directly, which is faster.
   - Uploaded photos live in `static/uploads/`, so they are covered by the same row.
3. Under **Security**, turn **Force HTTPS** **on**.
   - This is required: in production the login cookie is only sent over HTTPS.
   - Without it, anyone who opens the `http://` address would not be able to stay logged in.

## Step 9 – Reload and open the site

1. Scroll to the top of the **Web** tab and click the green **Reload yourusername.pythonanywhere.com** button.
2. Open **`https://yourusername.pythonanywhere.com`**.

You should see the VLF home page with the background photo and counts of 0.
Sign up with a college email (`name.prn@vit.edu` or `name.prn@vu.edu`) to test it.

**After every change** (new code, a new `.env`, or new settings on the Web tab),
click **Reload** again.

---

## Optional: demo data

To fill the site with demo users and items for a presentation, run this in a Bash console:

```bash
workon vlf-venv
cd ~/vlf
python seed.py --demo
```

It prints the demo users' password. It is random each time, so anyone reading your
public GitHub repo can't guess it. Note it down.

Then click **Reload**. To wipe everything (users, items and photos), run `python seed.py --reset`.
It asks you to type `RESET` first.

## Updating the site later

### If you cloned the code from GitHub (`git clone` into `~/vlf`)

In a Bash console, run:

```bash
cd ~/vlf && git pull && workon vlf-venv && pip install -r requirements.txt
```

Then click **Reload** on the Web tab. `git pull` never touches `vlf.db`, `.env`
or uploaded photos (they are in `.gitignore`).

### If you uploaded the zip

1. Make a new `vlf_deploy.zip` on your laptop and upload it to `/home/yourusername/` (step 1).
   Overwrite the old one.
2. In a Bash console, run:

   ```bash
   cd ~
   unzip -o vlf_deploy.zip
   workon vlf-venv
   pip install -r ~/vlf/requirements.txt
   ```

   Your data is safe:
   - `vlf.db`, `.env` and uploaded photos are not in the zip, so they are kept.
   - Old branch names are converted automatically on start-up.
3. Click **Reload** on the Web tab.
4. (Optional) Old versions had `templates/` and `static/js/` folders. `unzip` doesn't
   delete them, but they're no longer used: you can remove them with
   `rm -r ~/vlf/templates ~/vlf/static/js ~/vlf/static/css`.

## Free-account notes

- **Keep it alive:** a free web app is switched off after 3 months unless you log in and
  click **"Run until 3 months from today"** on the Web tab. PythonAnywhere emails you before this happens.
- **Space:** you get about 512 MB of disk.
  - Photos are limited to 5 MB each, but delete old demo photos if space runs out.
  - Check how much you are using on the **Files** tab.
- **Back up the database** now and then. On the **Files** tab, open `vlf/`, click
  `vlf.db` and download it.
- **Lucide icons** are loaded by the visitor's browser from unpkg.com, so the free
  account's internet restrictions don't affect them.
- **Background photo:** before making the site public, check that you are allowed to use
  `static/img/background.jpg`, or replace it with your own photo using the same file name.

## If something goes wrong

On the **Web** tab, open the **Error log** (in the *Log files* section) and scroll to
the bottom. The newest error is last. Common problems:

| What you see | Cause | Fix |
|--------------|-------|-----|
| `RuntimeError: SECRET_KEY is missing or too short` | No `.env`, or it's in the wrong folder | Redo step 4. The file must be `/home/yourusername/vlf/.env`. Then click **Reload**. |
| `ModuleNotFoundError: No module named 'flask'` (or `dotenv`) | Virtualenv not set, or packages not installed | Check the virtualenv path in step 6. Run `workon vlf-venv` and `pip install -r ~/vlf/requirements.txt`, then click **Reload**. |
| `ModuleNotFoundError: No module named 'wsgi'` | Wrong path in the WSGI file | `project_home` must be `/home/yourusername/vlf` with your real username (step 7). |
| "Something went wrong" / Python version errors when installing | Virtualenv and web app use different Python versions | Delete the virtualenv (`rmvirtualenv vlf-venv`). Redo step 3 with the version shown on the Web tab. |
| Page has no colours or background | Static files mapping missing or wrong | Check step 8. The directory must end in `/vlf/static/`. |
| Logging in sends you straight back to the login page | The site was opened over `http://` | Turn on **Force HTTPS** (step 8) and use the `https://` address. |
| "Hello from Flask" or a PythonAnywhere default page | The WSGI file still has the old content | Redo step 7. Delete *everything* before pasting. |
