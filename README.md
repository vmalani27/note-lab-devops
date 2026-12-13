# notes-lab

Learn DevOps with one small app. You run it on your own computer first, then put it on AWS.

**New to this? That's fine.** You only need to know how to open a terminal and type a command.

## What you're building

A notes app: you can add a note, see your notes and delete them. It has three parts.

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

| Week | You will | Status |
|---|---|---|
| 1 | run all three parts on your own computer | [start here](docs/week-1.md) |
| 2 | put the app on one AWS Ubuntu server and secure it | coming next |
| 3 | AWS-native CI/CD (CodePipeline, CodeBuild, CodeDeploy), keeping GitHub as the reference repo | planned |
| 4 | managed AWS services, and self-hosted vs managed | planned |

## Before you start

- Windows, macOS, or Ubuntu (no Docker, VM, or WSL needed for week 1; week 2 uses an Ubuntu server)
- Git, Python 3, Node.js, and PostgreSQL
- No AWS account needed until week 2

## Two rules

1. **Never commit a password.** Real values go in `.env`, which Git ignores. [`.env.example`](.env.example) holds placeholders only.
2. **Stuck? Read the error first.** Then check the "if it breaks" note for that step.

## Where things are

```text
backend/    the API and database setup
frontend/   the web page
docs/       one guide per week
```