# CLAUDE.md — VoiceAgent Platform

A Python platform for building voice agent applications using Twilio and AI agents (LangChain/LangGraph). The core idea: compose discrete voice skills into multi-skill phone applications, driven by per-client YAML configs.

---

## Stack

- **Python 3.13** with virtual environment in `.venv/`
- **FastAPI + Uvicorn** — HTTP server, Twilio webhook endpoints
- **Twilio** — inbound/outbound call handling via TwiML and ConversationRelay
- **WebSockets** — for ConversationRelay real-time agent connections
- **LangChain / LangGraph** — AI agent orchestration within skills
- **PyYAML** — client configuration files

Run the server: `uvicorn main:app --reload` or `python main.py`

---

## Project Structure

```
voiceagent/
├── main.py               # FastAPI app, Twilio webhook entry points
├── core/                 # Platform internals (not skill-specific)
│   ├── router.py         # Routes inbound calls to the right skill
│   ├── config_loader.py  # Loads and validates client YAML configs
│   ├── twiml_helpers.py  # say(), gather(), hangup(), build_response()
│   └── calendar_providers.py  # Google Calendar / Calendly integrations
├── skills/               # Individual voice skills
│   ├── base.py           # BaseSkill — all skills extend this
│   ├── office.py         # Hours, address, holiday closures
│   ├── scheduling.py     # Book / reschedule / cancel appointments
│   └── feedback.py       # Post-visit ratings and follow-up
├── clients/              # Per-client YAML config files
│   └── demo_dental.yaml  # Example: Bright Smile Dental
├── secrets/              # Credentials (gitignored)
├── tests/                # Test files
│   └── test_skills.py    # Skill unit tests (no Twilio required)
└── requirements.txt
```

If adding a new file and its destination is unclear, leave it in root and ask.

---

## Skill Pattern

Every skill extends `BaseSkill` (in `skills/base.py`) and implements two methods:

```python
class MySkill(BaseSkill):
    def handle_entry(self, caller: str) -> str:
        """Called when the skill is first activated. Returns TwiML."""

    def handle_input(self, speech_result: str, digits: str) -> str:
        """Called when the caller responds. Returns TwiML."""
```

Skills are registered in `core/router.py`'s `SKILL_REGISTRY` dict and enabled per-client in their YAML config.

---

## Client Configuration

Each client gets a YAML file in `clients/`. The filename (without `.yaml`) is the `client_id` used in webhook URLs (`/call/inbound/{client_id}`).

Config keys: `business_name`, `timezone`, `voice`, `greeting`, `transfer_number`, `skills: {skill_name: {enabled: true, ...}}`.

---

## ConversationRelay / WebSocket Direction

The platform is evolving from TwiML-based call flows toward **Twilio ConversationRelay** with LangGraph agents. New skills or call handling may use WebSocket connections instead of HTTP gather/redirect loops. When building ConversationRelay features:
- WebSocket handler lives in `core/`
- Each agent session maps to a LangGraph graph
- Skills become subgraphs or tools within the agent

---

## Never Do

- Don't modify files in `secrets/` or add credentials to any other file
- Don't commit `secrets/` contents
- Don't change `clients/*.yaml` files without confirming — they represent real or demo client data
- Don't add new pip dependencies without flagging them first

---

## Tests

Run without Twilio: `python tests/test_skills.py`

Tests validate TwiML output by string-checking the XML. No mock framework — just direct skill instantiation with a test config dict.
