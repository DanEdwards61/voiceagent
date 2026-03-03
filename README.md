# VoiceAgent Platform

AI-powered voice agents for small businesses. Replace outdated IVR systems with smart, configurable voice agents that handle office info, scheduling, and customer feedback — with a per-client config file.

---

## Architecture

```
Caller dials a number
        ↓
   Twilio receives it          ← your phone infrastructure
        ↓
 FastAPI Backend (this app)    ← routes the call to the right skill
        ↓
   Skills Engine               ← Office / Scheduling / Feedback
        ↓
  Client Config (YAML)         ← one file per client controls everything
```

---

## Project Structure

```
voiceagent/
├── main.py                    ← FastAPI app, Twilio webhook entry points
├── requirements.txt
├── .env.example               ← copy to .env and fill in your keys
│
├── core/
│   ├── router.py              ← routes calls to the right skill
│   ├── config_loader.py       ← reads per-client YAML config
│   └── twiml_helpers.py       ← clean helpers for Twilio XML
│
├── skills/
│   ├── base.py                ← BaseSkill class (all skills inherit this)
│   ├── office.py              ← Office Skill: hours, address, holidays
│   ├── scheduling.py          ← Scheduling Skill: book/reschedule/cancel
│   └── feedback.py            ← Feedback Skill: ratings, outbound calls
│
├── clients/
│   └── demo_dental.yaml       ← Example client config (copy to add clients)
│
└── tests/
    └── test_skills.py         ← Run offline tests (no Twilio needed)
```

---

## Quick Start

### 1. Clone and install

```bash
git clone <your-repo>
cd voiceagent
pip install -r requirements.txt
```

### 2. Set up environment

```bash
cp .env.example .env
# Edit .env with your Twilio credentials
```

### 3. Create your first client

```bash
cp clients/demo_dental.yaml clients/my_client.yaml
# Edit my_client.yaml with the client's real info
```

### 4. Run locally

```bash
python main.py
# Server starts at http://localhost:8000
```

### 5. Expose to Twilio (for testing)

```bash
# Install ngrok (free): https://ngrok.com
ngrok http 8000
# Copy the https URL — you'll use it in Twilio
```

### 6. Configure Twilio

1. Go to [twilio.com/console](https://twilio.com/console)
2. Buy a phone number (or use an existing one)
3. Set the webhook URL to:
   ```
   https://your-ngrok-url.ngrok.io/call/inbound/my_client
   ```
4. Call the number — it works!

---

## Adding a New Client

1. Copy the demo config:
   ```bash
   cp clients/demo_dental.yaml clients/acme_plumbing.yaml
   ```

2. Edit `acme_plumbing.yaml` with their info (hours, address, etc.)

3. Buy a Twilio number and point its webhook to:
   ```
   https://your-server.com/call/inbound/acme_plumbing
   ```

4. Done. No code changes needed.

---

## Adding a New Skill

1. Create `skills/my_skill.py` extending `BaseSkill`
2. Implement `handle_entry()` and `handle_input()`
3. Add it to `SKILL_REGISTRY` in `core/router.py`
4. Enable it in client YAML files: `my_skill: enabled: true`

---

## Running Tests

```bash
python tests/test_skills.py
```

Tests run without Twilio, phone calls, or any external APIs.

---

## Deploying to Production

### Railway (recommended, ~$5/mo)

```bash
# Install Railway CLI
npm install -g @railway/cli

railway login
railway init
railway up
```

Set environment variables in the Railway dashboard.

### Other options: Render, Fly.io, DigitalOcean App Platform

---

## Roadmap

- [ ] Google Calendar integration (real slot availability)
- [ ] Calendly integration
- [ ] SMS confirmation after booking
- [ ] Admin web UI (configure clients without editing YAML)
- [ ] AI conversation layer (GPT-4o for natural dialogue)
- [ ] Call logging dashboard
- [ ] Outbound feedback call trigger
- [ ] Multi-language support
