"""
Call Router
The brain of the platform. Decides which skill responds to a call,
and routes gathered input back to the right skill handler.

Skills are loaded dynamically — add a new skill file and it just works.
"""

from typing import Dict, Any
from core.twiml_helpers import say, gather, hangup, build_response
from core.config_loader import get_skill_config

# Import skill modules
from skills.office import OfficeSkill
from skills.scheduling import SchedulingSkill
from skills.feedback import FeedbackSkill


# Skill registry — maps skill name to its class
SKILL_REGISTRY = {
    "office": OfficeSkill,
    "scheduling": SchedulingSkill,
    "feedback": FeedbackSkill,
}


def handle_inbound_call(config: Dict[str, Any], caller: str) -> str:
    """
    Called when a new inbound call arrives.
    Builds the opening greeting and initial menu based on enabled skills.
    """
    client_name = config.get("business_name", "our office")
    greeting = config.get("greeting", f"Thank you for calling {client_name}.")
    voice = config.get("voice", "Polly.Joanna")
    
    # Figure out which skills are enabled
    enabled_skills = _get_enabled_skills(config)
    
    if not enabled_skills:
        return build_response([
            say(f"{greeting} We're sorry, our system is not configured. Please call back later.", voice),
            hangup()
        ])
    
    # If only one skill is enabled, route directly to it (no menu needed)
    if len(enabled_skills) == 1:
        skill_name = enabled_skills[0]
        skill = _load_skill(skill_name, config)
        return skill.handle_entry(caller)
    
    # Multiple skills — build a menu
    menu_prompt = _build_menu_prompt(config, enabled_skills)
    client_id = config["client_id"]
    
    return build_response([
        say(f"{greeting} {menu_prompt}", voice),
        gather(
            action=f"/call/gather/{client_id}/menu",
            hints=_get_menu_hints(enabled_skills),
            voice=voice,
        ),
        # Fallback if no input
        say("We didn't receive a response. Please call back and try again.", voice),
        hangup()
    ])


def handle_gather_input(
    config: Dict[str, Any],
    skill_name: str,
    speech_result: str,
    digits: str,
) -> str:
    """
    Called when the caller has said something or pressed a key.
    Routes to the appropriate skill handler.
    """
    voice = config.get("voice", "Polly.Joanna")
    
    # Handle top-level menu routing
    if skill_name == "menu":
        return _handle_menu_selection(config, speech_result, digits)
    
    # Route to a specific skill
    skill = _load_skill(skill_name, config)
    if not skill:
        return build_response([
            say("We encountered an error. Please call back.", voice),
            hangup()
        ])
    
    return skill.handle_input(speech_result=speech_result, digits=digits)


def _handle_menu_selection(config: Dict[str, Any], speech: str, digits: str) -> str:
    """Parse what the caller said/pressed and route to the right skill."""
    voice = config.get("voice", "Polly.Joanna")
    client_id = config["client_id"]
    enabled_skills = _get_enabled_skills(config)
    
    speech_lower = speech.lower()
    
    # Map speech keywords and digit presses to skills
    skill_keywords = {
        "office": ["hours", "location", "directions", "address", "office", "open", "closed", "1"],
        "scheduling": ["appointment", "schedule", "book", "reschedule", "cancel", "2"],
        "feedback": ["feedback", "review", "survey", "3"],
    }
    
    matched_skill = None
    for skill_name in enabled_skills:
        keywords = skill_keywords.get(skill_name, [])
        if any(kw in speech_lower for kw in keywords) or digits == str(enabled_skills.index(skill_name) + 1):
            matched_skill = skill_name
            break
    
    if matched_skill:
        skill = _load_skill(matched_skill, config)
        return skill.handle_entry(caller="")
    
    # Didn't understand — re-prompt
    menu_prompt = _build_menu_prompt(config, enabled_skills)
    return build_response([
        say(f"I'm sorry, I didn't understand that. {menu_prompt}", voice),
        gather(
            action=f"/call/gather/{client_id}/menu",
            hints=_get_menu_hints(enabled_skills),
            voice=voice,
        ),
        hangup()
    ])


def _get_enabled_skills(config: Dict[str, Any]) -> list:
    """Return list of skill names that are enabled for this client."""
    enabled = []
    for skill_name in SKILL_REGISTRY.keys():
        skill_cfg = get_skill_config(config, skill_name)
        if skill_cfg:
            enabled.append(skill_name)
    return enabled


def _load_skill(skill_name: str, config: Dict[str, Any]):
    """Instantiate a skill with the client config."""
    skill_class = SKILL_REGISTRY.get(skill_name)
    if not skill_class:
        return None
    skill_cfg = get_skill_config(config, skill_name)
    return skill_class(client_config=config, skill_config=skill_cfg)


def _build_menu_prompt(config: Dict[str, Any], enabled_skills: list) -> str:
    """Build a spoken menu from enabled skills."""
    skill_labels = {
        "office": "hours and location",
        "scheduling": "appointments",
        "feedback": "leave feedback",
    }
    options = []
    for i, skill in enumerate(enabled_skills, 1):
        label = skill_labels.get(skill, skill)
        options.append(f"Press {i} or say {label} for {label}")
    return " ".join(options) + "."


def _get_menu_hints(enabled_skills: list) -> str:
    """Speech recognition hints for the menu."""
    hints = {
        "office": "hours,location,directions,open,closed",
        "scheduling": "appointment,schedule,book,reschedule,cancel",
        "feedback": "feedback,review,survey",
    }
    all_hints = []
    for skill in enabled_skills:
        all_hints.extend(hints.get(skill, "").split(","))
    return ",".join(all_hints)
