# Telegram Bulk Group Leaver

A Flask API server that lets you leave all your Telegram groups/channels in bulk. Designed to be triggered from n8n or any HTTP client.

---

## Prerequisites

- Python 3.10+
- pip
- A Telegram account

---

## 1. Get Telegram API Credentials

1. Go to [https://my.telegram.org/apps](https://my.telegram.org/apps)
2. Log in with your phone number
3. Click **API development tools**
4. Fill in the form (app title and short name can be anything)
5. Copy your **API ID** (a number) and **API Hash** (a hex string)

---

## 2. Installation

```bash
git clone https://github.com/Abhishek79201/-Bulk-leave-Telegram-groups.git
cd -Bulk-leave-Telegram-groups
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and paste your credentials:

```
TELEGRAM_API_ID=12345678
TELEGRAM_API_HASH=abcdef1234567890abcdef1234567890
```

---

## 3. First-Time Login (Generate Session String)

Run the setup script:

```bash
python setup_session.py
```

It will prompt you for:

1. Your **phone number** (with country code, e.g. `+911234567890`)
2. The **login code** Telegram sends you
3. Your **2FA password** if enabled

It will print a session string like:

```
TELEGRAM_SESSION=1BVtsOH0Bu...long string...
```

Copy that entire line into your `.env` file. You only need to do this once.

---

## 4. Start the Server

```bash
python main.py
```

Output:

```
Telegram client connected.
Starting server on http://0.0.0.0:5005
```

---

## 5. API Endpoints

### GET /health

Check if the server is running.

```bash
curl http://localhost:5005/health
```

```json
{"status": "ok", "timestamp": "2025-01-01T12:00:00+00:00"}
```

### GET /session-status

Check if the Telegram client is connected.

```bash
curl http://localhost:5005/session-status
```

```json
{"connected": true}
```

### GET /preview

Dry run — see all groups/channels you're in (no action taken).

```bash
curl http://localhost:5005/preview
```

```json
{
  "total": 42,
  "groups": [
    {"name": "Some Group", "id": 123456, "type": "supergroup"},
    {"name": "Some Channel", "id": 789012, "type": "channel"},
    {"name": "Old Chat", "id": 345678, "type": "group"}
  ]
}
```

Types: `channel` (broadcast), `supergroup` (megagroup), `group` (basic chat).

### POST /leave

Leave all groups/channels at once. Optionally skip specific ones.

```bash
curl -X POST http://localhost:5005/leave \
  -H "Content-Type: application/json" \
  -d '{"skip": ["Family Group", "Work Team"]}'
```

```json
{
  "status": "done",
  "left_count": 40,
  "skipped_count": 2,
  "error_count": 0,
  "left": ["Group1", "Group2"],
  "skipped": ["Family Group", "Work Team"],
  "errors": []
}
```

### POST /leave-one

Leave a single group/channel by ID. Designed for n8n Split Out workflows.

```bash
curl -X POST http://localhost:5005/leave-one \
  -H "Content-Type: application/json" \
  -d '{"id": 123456, "name": "Some Group", "type": "supergroup"}'
```

Success:

```json
{"status": "left", "name": "Some Group"}
```

Rate limited (HTTP 429):

```json
{"status": "flood", "wait": 300, "name": "Some Group"}
```

The `wait` field tells you how many seconds to wait before retrying.

---

## 6. Connect to n8n

### Import the Workflow

A ready-to-use workflow is included in this repo:

1. Open n8n
2. Go to **Workflows** > **Import from File**
3. Select `n8n-workflow.json` from this repo
4. Update the URL in each HTTP Request node if your server isn't on `localhost:5005`
5. Click **Execute Workflow**

### Option A: Leave All at Once

| Node | Type | Config |
|------|------|--------|
| 1 | **Manual Trigger** | Start the workflow |
| 2 | **HTTP Request** | `GET http://localhost:5005/health` |
| 3 | **HTTP Request** | `POST http://localhost:5005/leave` with body `{"skip": ["Important Group"]}` |

### Option B: Leave One by One (Recommended)

| Node | Type | Config |
|------|------|--------|
| 1 | **Manual Trigger** | Start the workflow |
| 2 | **HTTP Request** | `GET http://localhost:5005/preview` |
| 3 | **Split Out** | Split `groups` array into individual items |
| 4 | **HTTP Request** | `POST http://localhost:5005/leave-one` with body `{{ JSON.stringify({id: $json.id, name: $json.name, type: $json.type}) }}` |

**Important n8n settings for Node 4:**
- **Method:** POST
- **URL:** `http://localhost:5005/leave-one`
- **Body Content Type:** Raw
- **Content Type:** `application/json`
- Under **Settings** > **Batching**, set batch size to **1** and add a delay between batches to avoid flooding

### Docker n8n Note

If n8n runs in Docker, replace `localhost` with your host machine IP:

- **Windows/Mac:** `host.docker.internal`
- **Linux:** your machine's LAN IP (e.g. `192.168.1.x`)

Example: `http://host.docker.internal:5005/leave-one`

---

## 7. Project Structure

```
├── main.py               ← Flask server with all endpoints
├── telethon_client.py    ← Telethon logic (connect, cache, leave)
├── config.py             ← Loads API_ID, API_HASH, SESSION from .env
├── setup_session.py      ← One-time login to generate session string
├── requirements.txt      ← flask, telethon, python-dotenv
├── .env.example          ← Template for secrets
└── .gitignore            ← Ignores .env, .session, __pycache__
```

---

## 8. Safety Warnings

- **Rate Limits:** Telegram may temporarily restrict your account if you leave too many groups too fast. The server returns `429` with a `wait` time when rate limited.
- **Account Risk:** Aggressive bulk actions can trigger Telegram's anti-spam system. If restricted, wait 24 hours before trying again.
- **Irreversible:** Once you leave a group, you lose access to its history (unless it's public). Use `/preview` first to review the list.
- **Session Security:** Your `TELEGRAM_SESSION` string in `.env` gives full access to your Telegram account. Never share it or commit it to git.

---

## License

MIT
