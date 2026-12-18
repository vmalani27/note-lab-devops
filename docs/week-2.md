# Week 2: put it on a server

## Where we are

In week 1, all three boxes ran on your laptop. Today you move them onto one Ubuntu server in AWS, add a domain, HTTPS, login protection, backups, and a runbook:

```text
Browser ──HTTPS (:443)──▶ Nginx (:80 redirect + :443) ──▶ FastAPI (127.0.0.1:8000) ──▶ PostgreSQL (127.0.0.1:5432)
                           static dist/ + auth + rate limit   systemd (notesapp)         localhost + password
```

**Before you start:** Sign in as a **non-root admin user** with MFA (not the AWS root user). Enable **IAM access to Billing** once as root first ([AWS IAM guide](https://docs.aws.amazon.com/IAM/latest/UserGuide/getting-started-account-iam.html)). You will use a free **DuckDNS** subdomain (`https://www.duckdns.org`) for HTTPS—buying your own domain is optional.

## The problem

Your laptop sleeps when closed, and exposing an app to the internet without encryption, login, rate limits, backups, or automatic OS updates puts user data and your AWS bill at risk.

## Guess first

Before reading **Build it**, guess:

1. Why attach an **Elastic IP** instead of using EC2's auto-assigned public IP for your domain?
2. Why wait until *after* Certbot HTTPS and basic auth both work before opening port `443` to everyone (`0.0.0.0/0`)?
3. If your database only accepts connections on `127.0.0.1`, what happens if the EC2 disk fails without backups?

<details>
<summary>Click to check your guesses</summary>

1. EC2's auto-assigned IP can change if the instance stops and starts, breaking your DNS `A` record; an Elastic IP stays fixed until you release it.
2. Opening `443` before auth lets anyone read or spam your notes, and enabling basic auth over plain HTTP exposes passwords in cleartext.
3. Everything on that single disk is lost—so you need both logical SQL backups (`pg_dump`) and an EBS volume snapshot.

</details>

## Build it

You can do this across multiple sittings—there are three checkpoints:

| Checkpoint | Steps | You can say |
|---|---|---|
| 1. It runs | 1–14 | "My app is on a server" |
| 2. It's safe to open | 15–17 | "Only people with the password get in" |
| 3. It survives | 18–19 | "I can reboot it and restore it" |

### 1. Set a billing alert *(AWS console)*
**Why:** Catch surprise charges before creating anything.  
Open **Billing → Budgets → Create budget** → **Zero spend** (or **$5 monthly**) → add your email.  
**You should see:** The budget listed as active.

### 2. Create a custom VPC and Security Group *(AWS console)*
**Why:** Isolate your server in your own network with a firewall that blocks `5432` and `8000`.  
1. **VPC → Create VPC**: **VPC only** (`10.0.0.0/16`), one **public subnet** (`10.0.1.0/24`), one **Internet gateway** attached (no NAT). Add route `0.0.0.0/0 → Internet gateway` and associate the subnet.
2. **EC2 → Security Groups**: allow inbound **22**, **80**, and **443** from **My IP** only. Keep **22 (SSH)** restricted to **My IP** always.

**You should see:** Route table shows `0.0.0.0/0 → igw-...`; SG lists only `22`, `80`, and `443` from `<your-ip>/32`.

### 3. Launch an Ubuntu EC2 server *(AWS console)*
**Why:** Start one small server with safe metadata and CPU settings.  
In **EC2 → Launch instance**: **Ubuntu Server LTS**, `t3.micro` (or `t2.micro`), new `.pem` key (keep outside this repo), your VPC + public subnet, your Security Group, **IAM instance profile: None**, **Metadata version: V2 only (IMDSv2)**, **Credit specification: Standard**.  
**You should see:** Instance state is `Running`.

### 4. Attach an Elastic IP and point a DuckDNS subdomain *(AWS console + DuckDNS)*
**Why:** Give your server a fixed IPv4 address so a hostname always finds it. **Cost:** AWS charges **$0.005/hour (~$3.60/month)** for every public IPv4 / Elastic IP (attached or unattached).

A **DNS `A` record** maps a human-friendly hostname (like `my-notes.duckdns.org`) to an IPv4 address (like your Elastic IP).  
When your browser visits that hostname, it looks up the `A` record to learn which server IP to connect to.

1. *(AWS console)* **EC2 → Elastic IPs → Allocate Elastic IP address → Actions → Associate** it to your EC2 instance.
2. *(DuckDNS)* Sign in at `https://www.duckdns.org`, create a free subdomain (for example `<your-name>.duckdns.org`), and set its **current ip** to your Elastic IP (buying your own domain and adding an `A` record at a registrar is optional).

**You should see:** `nslookup <your-name>.duckdns.org` (on your **laptop**) returns your Elastic IP.

### 5. Connect over SSH *(Laptop)*
**Why:** Open a terminal on your remote Ubuntu server.

<details><summary><b>Windows (PowerShell)</b></summary>

```powershell
ssh -i C:\path\to\key.pem ubuntu@<ELASTIC-IP>
```

</details>

<details><summary><b>macOS / Ubuntu</b></summary>

```bash
chmod 400 ~/path/to/key.pem && ssh -i ~/path/to/key.pem ubuntu@<ELASTIC-IP>
```

</details>

**You should see:** Your prompt changes to `ubuntu@ip-...`.

### 6. Enable automatic security updates *(Server)*
**Why:** Patch OS security bugs automatically without manual `apt upgrade` every week.

```bash
sudo apt update && sudo apt install -y unattended-upgrades
sudo dpkg-reconfigure -f noninteractive unattended-upgrades
```

**You should see:** `cat /etc/apt/apt.conf.d/20auto-upgrades` shows `"1"` for both lines.

### 7. Install server software *(Server)*
**Why:** Install **Nginx** (web server that handles HTTP/HTTPS in front of the API), PostgreSQL, Python, **Certbot** (free HTTPS certificate tool), and Node.js 22.

```bash
sudo apt install -y ca-certificates git curl nginx postgresql python3 python3-venv apache2-utils certbot python3-certbot-nginx
curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash - && sudo apt install -y nodejs
nginx -v && psql --version && node -v
```

**You should see:** Version numbers printed for `nginx`, `psql`, and `node` (`v22.x.x`).

### 8. Clone the repository *(Server)*
**Why:** Download the app code and server config files into `/opt/notes-lab`.

```bash
sudo git clone https://github.com/vmalani27/note-lab-devops.git /opt/notes-lab
ls /opt/notes-lab
```

**You should see:** `backend`, `deploy`, `docs`, and `frontend`.

### 9. Create the database user and table *(Server)*
**Why:** Give the app a **non-superuser role** (cannot drop databases) and load the `notes` **schema** (table definition).

```bash
sudo -iu postgres psql -c "CREATE ROLE notes_app LOGIN NOSUPERUSER PASSWORD '<strong-password>';"
sudo -iu postgres psql -c "CREATE DATABASE notes_db;"
sudo -iu postgres psql -d notes_db < /opt/notes-lab/backend/schema.sql
PGPASSWORD='<strong-password>' psql -h 127.0.0.1 -U notes_app -d notes_db -c "\dt"
```

**You should see:** `CREATE ROLE`, `CREATE DATABASE`, `CREATE TABLE`, `GRANT`, and `notes` listed at the end.

### 10. Build the frontend static files *(Server)*
**Why:** Compile React into plain HTML/CSS/JS files (**static build**) inside `dist/` so Nginx can serve them directly.

```bash
cd /opt/notes-lab/frontend && sudo npm ci && sudo npm run build
ls /opt/notes-lab/frontend/dist/index.html
```

**You should see:** `dist/index.html` built cleanly and listed.

### 11. Install backend packages in a virtual environment *(Server)*
**Why:** Put FastAPI and `psycopg` in an isolated Python **virtual environment (`venv`)** for the server service.

```bash
cd /opt/notes-lab/backend && sudo python3 -m venv .venv && sudo .venv/bin/pip install -r requirements.txt
ls /opt/notes-lab/backend/.venv/bin/uvicorn
```

**You should see:** `/opt/notes-lab/backend/.venv/bin/uvicorn`.

### 12. Save DB secrets in a root-only file *(Server)*
**Why:** Keep the database password in a `0600` file readable only by `root` so other users and apps on the machine cannot read it.

```bash
sudo mkdir -p /etc/notes-lab && sudo chmod 700 /etc/notes-lab
sudo tee /etc/notes-lab/notes-api.env >/dev/null <<'EOF'
PGHOST=127.0.0.1
PGPORT=5432
PGDATABASE=notes_db
PGUSER=notes_app
PGPASSWORD=<strong-password>
EOF
sudo chmod 600 /etc/notes-lab/notes-api.env
sudo ls -l /etc/notes-lab/notes-api.env
```

**You should see:** `-rw------- 1 root root ... /etc/notes-lab/notes-api.env`.

### 13. Start the API with `systemd` as a non-root user *(Server)*
**Why:** **`systemd`** keeps FastAPI running in the background as a locked-down **`system user`** (`notesapp`, no login shell) and starts it on boot.

```bash
sudo useradd --system --no-create-home --shell /usr/sbin/nologin notesapp
sudo cp /opt/notes-lab/deploy/notes-api.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now notes-api
sudo systemctl status notes-api --no-pager -n 3
curl -s http://127.0.0.1:8000/api/health
```

**You should see:** `active (running)` and `{"status":"ok"}`.

### 14. Configure Nginx with your domain and rate limit *(Server)*
**Why:** Add an Nginx **server block** (site config) that serves `dist/`, proxies `/api/` to FastAPI, caps request bodies at `16k`, and enforces a **rate limit** (`10` requests/second per IP).

```bash
sudo cp /opt/notes-lab/deploy/nginx-notes.conf /etc/nginx/sites-available/notes-lab
sudo nano /etc/nginx/sites-available/notes-lab
```

**Before:**
```nginx
    listen 80;
    server_name _;
```

**After** (replace `<your-name>.duckdns.org` with your subdomain, save with `Ctrl+O`, `Enter`, `Ctrl+X`):
```nginx
    listen 80;
    server_name <your-name>.duckdns.org;
```

Enable the site, test syntax, and restart Nginx *(Server)*:

```bash
sudo ln -sf /etc/nginx/sites-available/notes-lab /etc/nginx/sites-enabled/notes-lab
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl restart nginx
```

**You should see:** `syntax is ok`, and opening `http://<your-name>.duckdns.org` on your **laptop** loads the app.

> **Checkpoint 1 — It runs ("My app is on a server"):**  
> **Working:** Nginx, non-root FastAPI (`systemd`), and localhost PostgreSQL are serving your app at `http://<your-name>.duckdns.org` to **My IP**.  
> **Missing:** HTTPS encryption, a login password, backups, and a reboot test (keep port `80` limited to **My IP** if you stop here).  
> **Billing note:** If you pause here, your EC2 instance, Elastic IP (`$0.005/hour`), and EBS volume keep billing until **Clean up** (stopping EC2 pauses instance compute, not the Elastic IP or EBS storage).

### 15. Open port 80 and get an HTTPS certificate *(AWS console, then Server)*
**Why:** A **TLS certificate** encrypts traffic (`https://`); Let's Encrypt needs port `80` open to verify your domain and redirect HTTP to HTTPS.

1. *(AWS console)* In **Security Groups**, set port **80** source to `0.0.0.0/0`. Keep **443** and **22** restricted to **My IP**.
2. *(Server)* Request the certificate and configure the HTTPS redirect:

```bash
sudo certbot --nginx -d <your-name>.duckdns.org --redirect
sudo certbot renew --dry-run
```

**You should see:** `Successfully received certificate` and `https://<your-name>.duckdns.org` loads with a lock icon on your **laptop**.

### 16. Enable Nginx basic auth *(Server)*
**Why:** **Basic auth** adds a browser username/password prompt so strangers cannot read or spam your notes once port `443` opens.

Create the password file and open the Nginx config:

```bash
sudo htpasswd -c /etc/nginx/.htpasswd admin
sudo nano /etc/nginx/sites-available/notes-lab
```

**Before** (inside both `location /` and `location /api/`):
```nginx
        # auth_basic "notes-lab";
        # auth_basic_user_file /etc/nginx/.htpasswd;
```

**After** (uncomment inside both `location /` and `location /api/`):
```nginx
        auth_basic "notes-lab";
        auth_basic_user_file /etc/nginx/.htpasswd;
```

Test and reload Nginx *(Server)*:

```bash
sudo nginx -t && sudo systemctl reload nginx
curl -i https://<your-name>.duckdns.org/api/notes
```

**You should see:** `HTTP/1.1 401 Unauthorized` without credentials, and `https://<your-name>.duckdns.org` asks for your `admin` password on your **laptop**.

### 17. Open port 443 to everyone *(AWS console)*
**Why:** Now that HTTPS and basic auth both work, visitors can reach the app safely while SSH stays private.  
In **Security Groups**, change port **443** source to `0.0.0.0/0`. Keep **22 (SSH)** restricted to **My IP**.  
**You should see:** On your **laptop**, `curl -i -u admin:<password> https://<your-name>.duckdns.org/api/notes` (use `curl.exe` in PowerShell) returns `200 OK`.

> **Checkpoint 2 — It's safe to open ("Only people with the password get in"):**  
> **Working:** Certbot HTTPS (`http://` redirects to `https://`), Nginx basic auth (`401` without login), `/api/` rate limiting, and port `443` open to everyone while SSH (`22`) stays locked to **My IP**.  
> **Missing:** Scheduled `pg_dump` backups, an EBS snapshot, a restore test, and a reboot check.  
> **Billing note:** If you pause here, your EC2 instance, Elastic IP (`$0.005/hour`), and EBS volume keep billing until **Clean up**.

### 18. Schedule `pg_dump`, take an EBS snapshot, and test one restore *(Server + AWS console)*
**Why:** Prove you can recover if someone deletes data or the server disk fails.

1. *(Server)* Schedule daily `02:00` UTC SQL backups (keeping 7 days):

```bash
sudo install -d -o postgres -g postgres -m 700 /var/backups/notes-lab
sudo tee /etc/cron.d/notes-backup >/dev/null <<'EOF'
0 2 * * * postgres pg_dump --clean --if-exists notes_db > /var/backups/notes-lab/notes_$(date +\%F).sql
15 2 * * * root find /var/backups/notes-lab -name '*.sql' -mtime +7 -delete
EOF
```

2. *(AWS console)* In **EC2 → Volumes**, select your volume → **Actions → Create snapshot** (~$0.05/GB-month).
3. *(Server)* Add a note in the browser, dump, wipe rows, and restore:

```bash
sudo -iu postgres sh -c 'pg_dump --clean --if-exists notes_db > /var/backups/notes-lab/test.sql'
sudo -iu postgres psql -d notes_db -c "DELETE FROM notes;"
sudo -iu postgres sh -c 'psql -d notes_db < /var/backups/notes-lab/test.sql'
```

**You should see:** Refreshing the browser shows your note is back.

### 19. Reboot check and logs *(Server)*
**Why:** Confirm all services start on their own after a reboot and logs leak no secrets.

```bash
sudo reboot
```

Reconnect via SSH after 60 seconds and run *(Server)*:

```bash
systemctl is-active postgresql notes-api nginx
sudo journalctl -u notes-api -n 20 --no-pager
sudo tail -n 20 /var/log/nginx/error.log /var/log/postgresql/postgresql-*-main.log
```

**You should see:** Three `active` lines, `https://<your-name>.duckdns.org` loads, and no passwords appear in logs.

> **Checkpoint 3 — It survives ("I can reboot it and restore it"):**  
> **Working:** Automatic security updates, HTTPS + basic auth + rate limiting, daily `pg_dump` backups, an EBS snapshot, a verified database restore, and services coming back automatically after `sudo reboot`.  
> **Missing:** Automated deploys on `git push` (that's Week 3).  
> **Billing note:** Your EC2 instance, Elastic IP (`$0.005/hour`), EBS volume, and snapshot keep billing until you finish **Break it** and run **Clean up**.

## Break it

1. **Rate limit (`429`)** *(Server)*: Fire 40 requests in parallel (`30` at a time) so Nginx hits `burst=20`:
   ```bash
   seq 1 40 | xargs -P 30 -I{} curl -s -o /dev/null -w "%{http_code}\n" -u admin:<password> https://<your-name>.duckdns.org/api/notes | sort | uniq -c
   ```
   You should see both `200` and `429` counts.
2. **Closed Postgres port** *(Laptop)*: Run `psql -h <ELASTIC-IP> -p 5432 -U notes_app -d notes_db` (or `psql.exe` on Windows)—it times out because port `5432` is closed in AWS and Postgres listens only on `127.0.0.1`.
3. **Security Group block** *(AWS console, then Laptop)*: Set port `443` source to `192.0.2.1/32` and refresh `https://<your-name>.duckdns.org`—it times out. Restore `0.0.0.0/0`.

## Clean up

1. *(AWS console)* **EC2 → Instances:** terminate the instance (deletes its root EBS volume).
2. *(AWS console)* **EC2 → Elastic IPs:** disassociate and **Release** the Elastic IP (stops the $0.005/hour charge).
3. *(AWS console)* **EC2 → Snapshots:** delete your EBS snapshot.
4. *(AWS console)* **EC2 → Security Groups & VPC:** delete your Security Group, detach/delete the Internet gateway, subnet, route table, and VPC.
5. *(DuckDNS / registrar)* Remove your DuckDNS subdomain at `https://www.duckdns.org` (or delete the `A` record at your registrar if you used your own domain).

**You should see:** **Instances**, **Volumes**, **Snapshots**, and **Elastic IPs** are empty; only the default VPC remains.

## Next problem

Every code change still requires SSHing in, pulling Git, rebuilding `dist/`, and restarting `notes-api`. In **week 3**, we automate tests, deployment, and rollback on every push.

### One-page runbook

| Check / Task | Command or Location |
|---|---|
| Service status | `systemctl status postgresql notes-api nginx` |
| Listening ports | `sudo ss -tlnp \| grep -E '5432\|8000\|80\|443'` |
| API health (local) | `curl -s http://127.0.0.1:8000/api/health` |
| API logs (no secrets) | `sudo journalctl -u notes-api -n 50 --no-pager` |
| Nginx logs & config test | `sudo tail -n 30 /var/log/nginx/error.log` · `sudo nginx -t` |
| Postgres logs | `sudo tail -n 30 /var/log/postgresql/postgresql-*-main.log` |
| DB secrets file | `/etc/notes-lab/notes-api.env` (`root`-only, `0600`) |
| Restart API / Nginx | `sudo systemctl restart notes-api` · `sudo systemctl reload nginx` |
| `502 Bad Gateway` | `notes-api` is down → check `journalctl -u notes-api` |
| `503 Database unavailable` | Postgres down or wrong `PG*` in `/etc/notes-lab/notes-api.env` |
| `429 Too Many Requests` | Rate limit (`10r/s`, burst `20`) hit in `nginx-notes.conf` |
| Restore database | `sudo -iu postgres sh -c 'psql -d notes_db < /var/backups/notes-lab/<file>.sql'` |
