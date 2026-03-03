"""
VoiceAgent Platform — Main Application
Receives inbound calls from Twilio and routes them through the skill engine.
"""

from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse
import uvicorn

from core.router import handle_inbound_call, handle_gather_input
from core.config_loader import load_client_config

app = FastAPI(title="VoiceAgent Platform", version="1.0.0")


@app.get("/health")
async def health_check():
    """Quick check to confirm the server is running."""
    return {"status": "ok", "message": "VoiceAgent Platform is running"}


@app.post("/call/inbound/{client_id}")
async def inbound_call(client_id: str, request: Request):
    """
    Entry point for every inbound call.
    Twilio hits this URL when someone calls a client's number.
    client_id maps to a config file in /clients/
    """
    form_data = await request.form()
    caller = form_data.get("From", "Unknown")
    
    print(f"[CALL] Inbound call for client '{client_id}' from {caller}")
    
    config = load_client_config(client_id)
    if not config:
        # Return a polite error in TwiML (Twilio's XML format)
        return HTMLResponse(
            content=_twiml_error("We're sorry, this number is not configured. Please try again later."),
            media_type="application/xml"
        )
    
    twiml = handle_inbound_call(config, caller)
    return HTMLResponse(content=twiml, media_type="application/xml")


@app.post("/call/gather/{client_id}/{skill_name}")
async def gather_response(
    client_id: str,
    skill_name: str,
    request: Request,
    SpeechResult: str = Form(default=""),
    Digits: str = Form(default=""),
):
    """
    Handles caller input (speech or keypad) after a prompt.
    Twilio sends back what the caller said or pressed.
    """
    print(f"[GATHER] client={client_id} skill={skill_name} speech='{SpeechResult}' digits='{Digits}'")
    
    config = load_client_config(client_id)
    twiml = handle_gather_input(
        config=config,
        skill_name=skill_name,
        speech_result=SpeechResult,
        digits=Digits,
    )
    return HTMLResponse(content=twiml, media_type="application/xml")


@app.post("/call/status/{client_id}")
async def call_status(client_id: str, request: Request):
    """Twilio calls this when a call ends. Used for logging."""
    form_data = await request.form()
    status = form_data.get("CallStatus", "unknown")
    duration = form_data.get("CallDuration", "0")
    print(f"[STATUS] client={client_id} status={status} duration={duration}s")
    return {"received": True}


def _twiml_error(message: str) -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say voice="Polly.Joanna">{message}</Say>
    <Hangup/>
</Response>"""


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
