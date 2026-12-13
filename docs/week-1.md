# Week 1: run it on your laptop

You'll run three programs by hand and see how they talk.

```text
Browser (Vite :5173)  →  API (FastAPI :8000)  →  Database (PostgreSQL :5432)
```

Open only the section for your OS. No Docker, VM or WSL needed (week 2 uses an Ubuntu server in AWS, whatever laptop you have).

## 1. Install the tools

<details><summary><b>Windows</b></summary>

Install [Git](https://git-scm.com/downloads/win), [Python](https://www.python.org/downloads/windows/) (tick **Add python.exe to PATH**), [Node.js LTS](https://nodejs.org/) and [PostgreSQL](https://www.postgresql.org/download/windows/) (keep port 5432, remember the `postgres` password, skip Stack Builder; **pgAdmin** is only a client viewer, not the database server).

Reopen PowerShell. If `psql` isn't found, run this with your installed version number:

```powershell
$env:Path += ";C:\Program Files\PostgreSQL\17\bin"
```

</details>

<details><summary><b>macOS</b></summary>

Install [Homebrew](https://brew.sh) and [Postgres.app](https://postgresapp.com/). Open Postgres.app and click **Initialize**. Then run this and open a new terminal:

```bash
brew install git python node
echo /Applications/Postgres.app/Contents/Versions/latest/bin | sudo tee /etc/paths.d/postgresapp
```

</details>

<details><summary><b>Ubuntu</b></summary>

```bash
sudo apt update
sudo apt install -y ca-certificates git curl postgresql python3 python3-venv iproute2
curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash -
sudo apt install -y nodejs
```

</details>

**Check:** `git --version`, `node -v` and `psql --version` each print a version.

## 2. Get the code

```bash
git clone https://github.com/vmalani27/note-lab-devops.git
cd note-lab-devops
```

## 3. Create the database

The app gets its own limited user, `notes_app`, not the admin account.

<details><summary><b>Windows</b></summary>

```powershell
psql -U postgres -c "CREATE ROLE notes_app LOGIN NOSUPERUSER PASSWORD 'change-me-local';"
psql -U postgres -c "CREATE DATABASE notes_db;"
Get-Content backend\schema.sql | psql -U postgres -d notes_db
```

</details>

<details><summary><b>macOS</b></summary>

```bash
psql -d postgres -c "CREATE ROLE notes_app LOGIN NOSUPERUSER PASSWORD 'change-me-local';"
psql -d postgres -c "CREATE DATABASE notes_db;"
psql -d notes_db < backend/schema.sql
```

</details>

<details><summary><b>Ubuntu</b></summary>

```bash
sudo systemctl enable --now postgresql
sudo -iu postgres psql -c "CREATE ROLE notes_app LOGIN NOSUPERUSER PASSWORD 'change-me-local';"
sudo -iu postgres psql -c "CREATE DATABASE notes_db;"
sudo -iu postgres psql -d notes_db < backend/schema.sql
```

</details>

**Check:** you see `CREATE ROLE`, `CREATE DATABASE`, `CREATE TABLE` and `GRANT`.

## 4. Add your settings

Copy `.env.example` to `.env` (`cp .env.example .env` works on all three). Open it and make sure all five values are set:

```dotenv
PGHOST=127.0.0.1
PGPORT=5432
PGDATABASE=notes_db
PGUSER=notes_app
PGPASSWORD=change-me-local
```

**Check:** `git status` doesn't list `.env`. Passwords never go into Git.

## 5. Start the API (terminal 1)

<details><summary><b>Windows</b></summary>

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

If activation is blocked, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.

</details>

<details><summary><b>macOS / Ubuntu</b></summary>

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

</details>

**Check:** http://127.0.0.1:8000/api/health shows `{"status":"ok"}`.

**If it breaks:** read the error in terminal 1. It's usually the password, or Postgres isn't running.

## 6. Start the frontend (terminal 2, from the repo root)

```bash
cd frontend
npm install
npm run dev
```

On Windows, use `npm.cmd` if `npm` is blocked.

**Check:** open http://127.0.0.1:5173, add a note and refresh. It's still there.

## 7. See who's listening (terminal 3)

| OS | Command |
|---|---|
| Windows | `netstat -ano \| findstr LISTENING` |
| macOS | `lsof -iTCP -sTCP:LISTEN -P -n` |
| Ubuntu | `sudo ss -tlnp` |

**Check:** find ports 5432, 8000 and 5173. `127.0.0.1` means only your laptop can reach it.

## 8. Open it on your phone

Use home Wi-Fi or a hotspot, not public Wi-Fi.

1. Find your laptop's IP: `ipconfig` (Windows), `ipconfig getifaddr en0` (macOS) or `hostname -I` (Ubuntu).
2. On your phone, open `http://<that-ip>:5173`. It fails.
3. In terminal 2, press `Ctrl+C`, then run `npm run dev -- --host 0.0.0.0` (or `npm.cmd run dev -- --host 0.0.0.0` on Windows if `npm` is blocked). Allow the firewall prompt if you get one (private networks only).
4. Try your phone again. It works.
5. Press `Ctrl+C` and go back to `npm run dev`.

**Why:** `0.0.0.0` means "listen on every network". The API and database are still private, because Vite passes your phone's requests to them.

**Next:** week 2 puts this on an Ubuntu server in AWS, whatever laptop you have.

## Optional: run tests

From `backend/` (with `.venv` active and Postgres running):

```bash
pip install -r requirements-dev.txt
pytest -v
```
