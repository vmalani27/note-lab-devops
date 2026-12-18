# Week 1: run it on your laptop

## Where we are

You are starting from zero. Today you will run all three parts of the app on your Windows, macOS, or Ubuntu laptop—no Docker, VM, or WSL needed:

```text
Browser (Vite :5173)  →  API (FastAPI :8000)  →  Database (PostgreSQL :5432)
```

By the end, your phone on the same Wi-Fi can open the app. *(Week 2 moves this to an AWS Ubuntu server, whatever laptop you have.)*

## The problem

A web app is three separate processes. Until you see which port each process owns and how `127.0.0.1` differs from `0.0.0.0`, "connection refused" errors feel like guesswork.

## Guess first

Before reading **Build it**, guess:

1. Why does the React frontend call `/api/notes` instead of `http://127.0.0.1:8000/api/notes`?
2. Why give the API its own `notes_app` database user instead of logging in as `postgres`?
3. When you start Vite normally, why can your laptop open `:5173` while your phone on the same Wi-Fi cannot?

<details>
<summary>Click to check your guesses</summary>

1. Relative `/api` keeps IPs out of the frontend bundle; Vite proxies `/api` to `127.0.0.1:8000` locally.
2. Least privilege: `postgres` can drop databases; `notes_app` can only read, insert, and delete rows in `notes`.
3. By default Vite binds `127.0.0.1` (this machine only), not `0.0.0.0` (all interfaces, including Wi-Fi).

</details>

## Build it

### 1. Install the tools
Open only the block for your OS:

<details><summary><b>Windows (PowerShell)</b></summary>

Install [Git](https://git-scm.com/downloads/win), [Python](https://www.python.org/downloads/windows/) (tick **Add python.exe to PATH**), [Node.js LTS](https://nodejs.org/), and [PostgreSQL](https://www.postgresql.org/download/windows/) (keep port `5432`, remember the `postgres` password, skip Stack Builder; **pgAdmin** is only a client viewer, not the database server). Reopen PowerShell; if `psql` isn't found, run this with your installed version:

```powershell
$env:Path += ";C:\Program Files\PostgreSQL\17\bin"
```

</details>

<details><summary><b>macOS</b></summary>

Install [Homebrew](https://brew.sh) and [Postgres.app](https://postgresapp.com/). Open Postgres.app, click **Initialize**, then run:

```bash
brew install git python node
echo /Applications/Postgres.app/Contents/Versions/latest/bin | sudo tee /etc/paths.d/postgresapp
```

Open a new terminal afterward.

</details>

<details><summary><b>Ubuntu</b></summary>

```bash
sudo apt update && sudo apt install -y ca-certificates git curl postgresql python3 python3-venv iproute2
curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash - && sudo apt install -y nodejs
```

</details>

**Check:** `git --version`, `node -v`, and `psql --version` each print a version.

### 2. Get the code

```bash
git clone https://github.com/vmalani27/note-lab-devops.git
cd note-lab-devops
```

**Check:** `ls` shows `backend`, `docs`, and `frontend` (plus `deploy` from week 2 onward).

### 3. Create the database and limited user

<details><summary><b>Windows (PowerShell)</b></summary>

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

**Check:** You see `CREATE ROLE`, `CREATE DATABASE`, `CREATE TABLE`, and `GRANT`.

### 4. Put DB settings in `.env`
Copy `.env.example` to `.env` (`cp .env.example .env`) and confirm all five lines:

```dotenv
PGHOST=127.0.0.1
PGPORT=5432
PGDATABASE=notes_db
PGUSER=notes_app
PGPASSWORD=change-me-local
```

**Check:** `git status` does **not** list `.env`.

### 5. Start the API (terminal 1)

<details><summary><b>Windows (PowerShell)</b></summary>

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

*(If activation is blocked, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.)*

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

**Check:** `http://127.0.0.1:8000/api/health` shows `{"status":"ok"}`.

### 6. Start the frontend (terminal 2, from the repo root)

```bash
cd frontend
npm install
npm run dev
```

*(Windows: use `npm.cmd` if `npm` is blocked.)*  
**Check:** Open `http://127.0.0.1:5173`, add a note, and refresh. It stays saved.

### 7. See who's listening (terminal 3)

| OS | Command |
|---|---|
| Windows | `netstat -ano \| findstr LISTENING` |
| macOS | `lsof -iTCP -sTCP:LISTEN -P -n` |
| Ubuntu | `sudo ss -tlnp` |

**Check:** Ports `5432`, `8000`, and `5173` are bound to `127.0.0.1` (except Postgres on Windows, which listens on `0.0.0.0:5432` by default).

### 8. Open it on your phone
Use home Wi-Fi or a hotspot, not public Wi-Fi:

1. Find your laptop's IP: `ipconfig` (Windows), `ipconfig getifaddr en0` (macOS), or `hostname -I` (Ubuntu).
2. On your phone, open `http://<that-ip>:5173`—it fails because Vite is on `127.0.0.1`.
3. In terminal 2, press `Ctrl+C` and run `npm run dev -- --host 0.0.0.0` (allow any private-network firewall prompt).

**Check:** `http://<that-ip>:5173` opens on your phone and saves notes.

## Break it

On your phone, try opening `http://<that-ip>:8000/api/notes` directly. It fails because `uvicorn` is still bound to `127.0.0.1:8000`—your phone only reached the API because Vite proxied `/api` locally.

## Clean up

In terminal 2, press `Ctrl+C` and restart `npm run dev` (never leave `0.0.0.0` running on public Wi-Fi), or press `Ctrl+C` in both terminals to stop.  
*(Optional: in `backend/` with `.venv` active, run `pip install -r requirements-dev.txt && pytest -v`.)*

## Next problem

Your laptop sleeps when closed, so nobody else can rely on it. In **week 2**, we put these three boxes on an AWS Ubuntu server behind a firewall.
