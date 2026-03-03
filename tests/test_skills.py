"""
VoiceAgent Tests
Run with: python tests/test_skills.py

These tests validate skill logic WITHOUT needing Twilio or a live call.
They check that the right TwiML is generated for different scenarios.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.config_loader import load_client_config, get_skill_config
from skills.office import OfficeSkill
from skills.scheduling import SchedulingSkill
from skills.feedback import FeedbackSkill


# ── Test Config ───────────────────────────────────────────────────────────────

DEMO_CONFIG = {
    "client_id": "test_client",
    "business_name": "Test Dental",
    "voice": "Polly.Joanna",
    "timezone": "America/Chicago",
    "transfer_number": "+15550000000",
    "skills": {
        "office": {
            "enabled": True,
            "address": "123 Test St, Chicago, IL",
            "directions_hint": "Next to the park.",
            "phone_display": "555-000-0001",
            "timezone": "America/Chicago",
            "hours": {
                "monday": "9:00 AM - 5:00 PM",
                "tuesday": "9:00 AM - 5:00 PM",
                "wednesday": "9:00 AM - 5:00 PM",
                "thursday": "9:00 AM - 5:00 PM",
                "friday": "9:00 AM - 5:00 PM",
                "saturday": "closed",
                "sunday": "closed",
            },
            "holidays": [
                {"date": "2099-01-01", "name": "Far Future Holiday"}
            ]
        },
        "scheduling": {
            "enabled": True,
            "provider": "google_calendar",
            "slot_duration_minutes": 30,
        },
        "feedback": {
            "enabled": True,
            "rating_scale": 5,
            "questions": ["How was your visit?"],
        }
    }
}

OFFICE_CONFIG = DEMO_CONFIG["skills"]["office"]
SCHED_CONFIG = DEMO_CONFIG["skills"]["scheduling"]
FEEDBACK_CONFIG = DEMO_CONFIG["skills"]["feedback"]


# ── Helper ────────────────────────────────────────────────────────────────────

def check(name, condition, detail=""):
    icon = "✓" if condition else "✗"
    print(f"  {icon} {name}" + (f" — {detail}" if detail else ""))
    return condition


# ── Tests ─────────────────────────────────────────────────────────────────────

def test_office_entry():
    print("\n[Office Skill — Entry]")
    skill = OfficeSkill(DEMO_CONFIG, OFFICE_CONFIG)
    twiml = skill.handle_entry(caller="+15559876543")
    check("Returns TwiML", "<Response>" in twiml)
    check("Contains Gather", "<Gather" in twiml)
    check("Contains business name", "Test Dental" in twiml)


def test_office_hours_query():
    print("\n[Office Skill — Hours Query]")
    skill = OfficeSkill(DEMO_CONFIG, OFFICE_CONFIG)
    twiml = skill.handle_input(speech_result="what are your hours", digits="")
    check("Returns TwiML", "<Response>" in twiml)
    check("Mentions hours", "AM" in twiml or "closed" in twiml.lower())
    check("Hangs up after answer", "<Hangup" in twiml)


def test_office_address_query():
    print("\n[Office Skill — Address Query]")
    skill = OfficeSkill(DEMO_CONFIG, OFFICE_CONFIG)
    twiml = skill.handle_input(speech_result="what is your address", digits="")
    check("Returns TwiML", "<Response>" in twiml)
    check("Contains address", "123 Test St" in twiml)
    check("Contains directions hint", "Next to the park" in twiml)


def test_office_transfer():
    print("\n[Office Skill — Transfer to Human]")
    skill = OfficeSkill(DEMO_CONFIG, OFFICE_CONFIG)
    twiml = skill.handle_input(speech_result="I want to speak to someone", digits="")
    check("Returns TwiML", "<Response>" in twiml)
    check("Contains Dial (transfer)", "<Dial" in twiml)
    check("Dials correct number", "+15550000000" in twiml)


def test_office_holiday():
    print("\n[Office Skill — Holiday Detection]")
    skill = OfficeSkill(DEMO_CONFIG, {**OFFICE_CONFIG, "holidays": [
        {"date": "2099-01-01", "name": "Far Future Holiday"}
    ]})
    is_holiday = skill._is_holiday_today()
    check("Non-holiday today correctly detected", not is_holiday)


def test_scheduling_entry():
    print("\n[Scheduling Skill — Entry]")
    skill = SchedulingSkill(DEMO_CONFIG, SCHED_CONFIG)
    twiml = skill.handle_entry(caller="+15559876543")
    check("Returns TwiML", "<Response>" in twiml)
    check("Mentions booking options", "book" in twiml.lower() or "appointment" in twiml.lower())
    check("Contains Gather", "<Gather" in twiml)


def test_scheduling_book_intent():
    print("\n[Scheduling Skill — Book Intent]")
    skill = SchedulingSkill(DEMO_CONFIG, SCHED_CONFIG)
    twiml = skill.handle_input(speech_result="I'd like to book an appointment", digits="")
    check("Returns TwiML", "<Response>" in twiml)
    check("Offers time slots", "AM" in twiml or "PM" in twiml)


def test_scheduling_cancel_intent():
    print("\n[Scheduling Skill — Cancel Intent]")
    skill = SchedulingSkill(DEMO_CONFIG, SCHED_CONFIG)
    twiml = skill.handle_input(speech_result="I need to cancel my appointment", digits="")
    check("Returns TwiML", "<Response>" in twiml)
    check("Asks for name", "name" in twiml.lower())


def test_feedback_entry():
    print("\n[Feedback Skill — Entry]")
    skill = FeedbackSkill(DEMO_CONFIG, FEEDBACK_CONFIG)
    twiml = skill.handle_entry(caller="+15559876543")
    check("Returns TwiML", "<Response>" in twiml)
    check("Asks for rating", "1" in twiml and "5" in twiml)
    check("Contains Gather", "<Gather" in twiml)


def test_feedback_high_rating():
    print("\n[Feedback Skill — High Rating]")
    skill = FeedbackSkill(DEMO_CONFIG, FEEDBACK_CONFIG)
    twiml = skill.handle_input(speech_result="", digits="5")
    check("Returns TwiML", "<Response>" in twiml)
    check("Positive response", any(w in twiml.lower() for w in ["great", "thrilled", "thank"]))
    check("Hangs up", "<Hangup" in twiml)


def test_feedback_low_rating():
    print("\n[Feedback Skill — Low Rating]")
    skill = FeedbackSkill(DEMO_CONFIG, FEEDBACK_CONFIG)
    twiml = skill.handle_input(speech_result="", digits="1")
    check("Returns TwiML", "<Response>" in twiml)
    check("Apologetic response", any(w in twiml.lower() for w in ["sorry", "improve", "perfect"]))


def test_config_loader():
    print("\n[Config Loader]")
    config = load_client_config("demo_dental")
    check("Loads demo_dental config", config is not None)
    if config:
        check("Has business_name", "business_name" in config)
        check("Has skills", "skills" in config)
        check("Client ID injected", config.get("client_id") == "demo_dental")
        
        office = get_skill_config(config, "office")
        check("Office skill enabled", office is not None)
        
        scheduling = get_skill_config(config, "scheduling")
        check("Scheduling skill enabled", scheduling is not None)


def test_twiml_helpers():
    print("\n[TwiML Helpers]")
    from core.twiml_helpers import say, gather, hangup, build_response, transfer_to
    
    response = build_response([
        say("Hello", "Polly.Joanna"),
        gather("/test", "hello,world"),
        hangup()
    ])
    check("Build response wraps in Response tags", response.startswith("<?xml"))
    check("Say generates Say tag", '<Say voice="Polly.Joanna">Hello</Say>' in response)
    check("Gather generates Gather tag", '<Gather' in response)
    check("Hangup generates Hangup tag", '<Hangup/>' in response)
    
    transfer = transfer_to("+15559999999", "+15550000000")
    check("Transfer generates Dial tag", "<Dial" in transfer)
    check("Transfer includes number", "+15559999999" in transfer)


# ── Run All Tests ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 55)
    print("  VoiceAgent Platform — Test Suite")
    print("=" * 55)

    tests = [
        test_twiml_helpers,
        test_config_loader,
        test_office_entry,
        test_office_hours_query,
        test_office_address_query,
        test_office_transfer,
        test_office_holiday,
        test_scheduling_entry,
        test_scheduling_book_intent,
        test_scheduling_cancel_intent,
        test_feedback_entry,
        test_feedback_high_rating,
        test_feedback_low_rating,
    ]

    for test in tests:
        try:
            test()
        except Exception as e:
            print(f"  ✗ EXCEPTION: {e}")

    print("\n" + "=" * 55)
    print("  Tests complete.")
    print("=" * 55)
