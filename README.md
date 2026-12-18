# notes-lab

A public, follow-along DevOps series using one small notes app. Run it on your laptop first, then move it to AWS step by step.

**New to this? That's fine.** You only need to know how to open a terminal and type a command.

## What you're building

A notes app (list, add, delete) with three parts:

```mermaid
flowchart LR
    B["Browser<br/>what you see"] --> A["API<br/>the rules"] --> D[("Database<br/>stores notes")]
```

| Part | Built with | What it does |
|---|---|---|
| Frontend | React | the page you click on |
| API | Python (FastAPI) | checks requests and talks to the database |
| Database | PostgreSQL | keeps your notes after a restart |

## The four weeks

| Week | Theme | Topics | Ends with | Status |
|---|---|---|---|---|
| 1 | run it on your laptop | React, FastAPI, Postgres, `.env`, ports, `127.0.0.1` vs `0.0.0.0` | your phone can open the app | [week 1](docs/week-1.md) |
| 2 | put it on a server | custom VPC, subnet, IGW, route table, SG, EC2, Elastic IP, Nginx, HTTPS (Certbot), basic auth, rate limit, systemd, secrets, backups, updates, runbook | a hardened HTTPS server on AWS | [week 2](docs/week-2.md) |
| 3 | stop deploying by hand | CodePipeline, CodeBuild, CodeDeploy, tests, rollback | a push deploys itself | planned |
| 4 | what should AWS run for you? | RDS, backups, monitoring, cost, self-hosted vs managed | you can justify each choice | planned |

## Before you start

- Windows, macOS, or Ubuntu—any one OS is enough for week 1
- Git, Python 3, Node.js, and PostgreSQL — install these beforehand (see [week 1](docs/week-1.md))
- No AWS account needed until week 2 (week 2 uses a free DuckDNS subdomain for HTTPS; buying a domain is optional)

## Where things are

```text
backend/    the API and database setup
deploy/     systemd and Nginx configs (week 2)
frontend/   the web page
docs/       one guide per week
```
