# Priority Inbox Guardian

**Built for the Caspian Buildathon 2026**

Priority Inbox Guardian is an AI-powered, multi-channel inbox assistant that transforms important emails into actionable reminders and safely managed replies.

The agent receives email through Caspian, classifies it using Featherless.ai, stores deadlines persistently, alerts the user through Telegram, and supports an AI-assisted reply workflow with human approval before sending.

## The Problem

Important emails are often forgotten because they are not urgent when they first arrive.

Examples include:

* Submitting an application before a deadline
* Confirming an interview
* Paying rent or an invoice
* Cancelling a subscription before renewal
* Completing university coursework
* Responding to administrative requests

Most inbox assistants summarize messages when they arrive. They do not remember future obligations or help the user safely take action later.

## The Solution

Priority Inbox Guardian combines Caspian, Featherless.ai, Telegram, and persistent SQLite memory to create a deadline-aware communication agent.

It can:

* Receive and process incoming email
* Detect duplicate email deliveries
* Classify and summarize email with AI
* Extract tasks and due dates
* Send immediate Telegram alerts for action-required email
* Send scheduled deadline reminders
* Prevent duplicate reminders
* Generate and refine reply drafts
* Require explicit human approval
* Send approved replies to the original email conversation
* Prevent duplicate email sending

## Channels

| Channel  | Purpose                                                                           |
| -------- | --------------------------------------------------------------------------------- |
| Email    | Receive incoming messages and send approved replies                               |
| Telegram | Receive alerts, inspect email, manage drafts, approve replies, and view deadlines |

Both channels are handled by one Python agent through a shared Caspian `on_message` handler.

## Architecture

![Priority Inbox Guardian Architecture](diagrams/architectural_design.png)

The main workflow is:

```text
Incoming email
    ↓
Caspian shared message handler
    ↓
Featherless.ai classification
    ↓
Persistent email and deadline storage
    ↓
Telegram action alert
    ↓
Draft → Refine → Approve → Send
    ↓
Reply delivered to the original email conversation
```

## AI Classification

For each incoming email, Featherless.ai returns structured JSON:

```json
{
  "summary": "Confirmation is required for an interview by 18 August 2026.",
  "tag": "career",
  "urgency": "action",
  "status": "classified",
  "task_description": "Confirm interview",
  "due_date": "2026-08-18"
}
```

Supported tags are:

* `career`
* `academic`
* `finance`
* `general`

Urgency is classified as either:

* `action` — the user needs to do something
* `info` — informational email with no required action

## Proactive Telegram Alerts

When an email is classified as requiring action, the agent immediately sends a Telegram alert containing:

* Email ID
* Subject
* AI-generated summary
* Category tag
* Due date
* Available commands

Example:

```text
Action required
Email ID: 3
Subject: Interview deadline
Summary: Confirmation required for an interview by 18 August 2026.
Tag: career
Due date: 2026-08-18

Available actions:
full 3
draft 3
```

## Scheduled Deadline Reminders

When the AI extracts a task and due date, the agent stores a deadline with a reminder date:

```text
remind_at = due_date - 3 days
```

A background reminder service periodically checks for pending reminders.

After Caspian accepts a Telegram reminder for delivery, the agent records a `reminder_sent_at` timestamp. This prevents the same scheduled reminder from being sent more than once, including after the application or Docker container restarts.

## Human-in-the-Loop Reply Workflow

Outbound replies follow an explicit approval process:

```text
draft
  ↓
pending
  ↓
refine (optional)
  ↓
approve
  ↓
approved
  ↓
send
  ↓
sent
```

Generating a draft does not send it.

Approving a draft does not send it.

Only the separate `send` command submits an approved draft for delivery. This keeps the user in control of outbound communication.

Cancelled and already-sent drafts cannot be sent again.

## Telegram Commands

| Command                            | Description                                               |
| ---------------------------------- | --------------------------------------------------------- |
| `summary <email_id>`               | Show the email summary, tag, and urgency                  |
| `full <email_id>`                  | Show the sender, subject, and full email body             |
| `draft <email_id>`                 | Generate and save an AI reply draft                       |
| `refine <email_id> <instructions>` | Revise a draft using natural-language feedback            |
| `approve <email_id>`               | Approve a draft without sending it                        |
| `cancel <email_id>`                | Cancel a draft                                            |
| `send <email_id>`                  | Send an approved draft to the original email conversation |
| `deadlines`                        | List tracked deadlines in chronological order             |
| `help`                             | Display the available commands                            |

Example refinement:

```text
refine 6 make it shorter and warmer
```

## Persistent Memory

The project uses SQLite databases for local persistent memory:

| Database          | Purpose                                                          |
| ----------------- | ---------------------------------------------------------------- |
| Email database    | Stores incoming email and AI classification metadata             |
| Deadline database | Stores tasks, due dates, reminder dates, and delivery timestamps |
| Draft database    | Stores reply drafts and approval state                           |
| Settings database | Stores application settings such as the Telegram conversation ID |

When running with Docker Compose, database files are stored in the mounted `data/` directory so they survive container restarts.

Database files, API keys, caches, and generated files are excluded from Git.

## Duplicate Protection

The agent includes protection against several duplicate actions:

* Incoming email is deduplicated using the Caspian `message_id`
* Scheduled reminders use `reminder_sent_at`
* Sent drafts have a `sent` status
* A sent or cancelled draft cannot be sent again

## Technology Stack

* Python 3.13
* Caspian SDK
* Featherless.ai
* DeepSeek V3
* Telegram through Caspian
* SQLite
* Docker and Docker Compose
* GitHub

## Repository Structure

```text
priority-inbox-guardian/
├── agent/
│   └── orchestrator.py
├── diagrams/
├── docs/
├── handlers/
├── memory/
│   ├── email_repository.py
│   ├── deadline_repository.py
│   ├── draft_repository.py
│   └── settings_repository.py
├── models/
├── services/
│   ├── featherless_service.py
│   └── reminder_service.py
├── utils/
├── .dockerignore
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── main.py
├── requirements.txt
└── README.md
```

## Environment Variables

Create a `.env` file in the repository root:

```env
CASPIAN_API_KEY=your_caspian_api_key
FEATHERLESS_API_KEY=your_featherless_api_key
TELEGRAM_BOT_TOKEN=your_telegram_bot_token

APP_TIMEZONE=Africa/Nairobi
REMINDER_CHECK_SECONDS=300
```

Do not commit the `.env` file.

## Running with Docker

Build and start the agent:

```bash
docker compose up -d --build
```

View its logs:

```bash
docker compose logs -f
```

Stop the application:

```bash
docker compose down
```

The SQLite databases remain available in the local `data/` directory.

## Running Locally

Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

Install the dependencies:

```bash
python -m pip install -r requirements.txt
```

Create the `.env` file and then start the agent:

```bash
python main.py
```

## Demonstration Workflow

A complete demonstration can be performed as follows:

1. Send an action-required email to the Caspian agent address.
2. The agent classifies the email and extracts its deadline.
3. Telegram receives an immediate action alert.
4. Use `full <email_id>` to inspect the email.
5. Use `draft <email_id>` to generate a reply.
6. Use `refine <email_id> <instructions>` to revise it.
7. Use `approve <email_id>` to approve the final draft.
8. Use `send <email_id>` to send it.
9. Confirm that the reply arrives in the original email conversation.
10. Use `deadlines` to view the stored obligation.
11. The scheduled reminder service sends the reminder once when its reminder date is reached.

## Project Status

* [x] Caspian email integration
* [x] Caspian Telegram integration
* [x] Shared multi-channel message handler
* [x] Featherless.ai classification
* [x] Email summaries and category tags
* [x] Task and deadline extraction
* [x] SQLite persistence
* [x] Duplicate email detection
* [x] Immediate Telegram action alerts
* [x] Scheduled deadline reminders
* [x] Duplicate reminder protection
* [x] AI reply generation
* [x] Natural-language draft refinement
* [x] Human approval workflow
* [x] Approved email delivery
* [x] Duplicate-send protection
* [x] Docker deployment
* [x] Persistent Docker data storage

## Why This Project Is Different

A conventional inbox notification is reactive:

```text
Email arrives → Notify user
```

Priority Inbox Guardian creates a persistent, actionable workflow:

```text
Email arrives
    ↓
AI understands the message
    ↓
The obligation is remembered
    ↓
Telegram alerts the user
    ↓
The user creates and refines a reply
    ↓
Human approval is required
    ↓
The reply is safely sent
    ↓
A scheduled reminder prevents the deadline being forgotten
```

The agent does not only understand communication. It remembers commitments, coordinates actions across channels, and keeps the human in control.

## Hackathon Compliance

* Uses `caspian-sdk`
* Operates across Email and Telegram
* Uses one agent with one shared message handler
* Demonstrates inbound and outbound communication
* Uses AI to interpret real messages
* Includes persistent memory
* Includes proactive cross-channel communication
* Requires human approval before outbound email
* Available in a public GitHub repository
* Developed during the hackathon window

## Current Scope

The current version is a private single-user demonstration using SQLite.

Possible future improvements include:

* Multi-user accounts
* Gmail OAuth
* PostgreSQL
* Web dashboard
* Calendar integration
* Multiple AI providers
* Advanced analytics
* Mobile application

## Author

**Johnson Nyabicha**

University of Exeter
BSc Computer Science with Industrial Placement
