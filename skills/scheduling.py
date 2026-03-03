"""
Scheduling Skill
Handles: book, reschedule, cancel appointments.
Supports: Google Calendar (direct) and Calendly (via API).

This skill is conversational — it walks the caller through a multi-step flow:
1. Ask what they want (book / reschedule / cancel)
2. Collect name + phone (if booking)
3. Offer available slots
4. Confirm and book

Config example:
  skills:
    scheduling:
      enabled: true
      provider: google_calendar   # or "calendly"
      google_calendar:
        calendar_id: "your-calendar-id@group.calendar.google.com"
        service_account_file: "secrets/google_sa.json"
      calendly:
        api_token: "your-token"
        event_type_uuid: "your-event-uuid"
      slot_duration_minutes: 30
      advance_booking_days: 14
      confirmation_sms: true       # send SMS confirmation via Twilio
"""

from skills.base import BaseSkill
from core.twiml_helpers import say, gather, hangup, build_response


class SchedulingSkill(BaseSkill):
    """
    Scheduling skill with multi-step call flow.
    
    NOTE: Full calendar integration (Google + Calendly) is implemented in
    core/calendar_providers.py. This skill focuses on the call flow.
    The calendar calls are clearly marked with TODO so you can see
    exactly where each integration hooks in.
    """

    def handle_entry(self, caller: str) -> str:
        """Ask what the caller wants to do."""
        return build_response([
            say(
                f"You've reached the scheduling line for {self.business_name}. "
                "Would you like to book a new appointment, reschedule an existing one, "
                "or cancel an appointment? You can also press 0 to speak with someone.",
                self.voice
            ),
            gather(
                action=f"/call/gather/{self.client_id}/scheduling",
                hints="book,new appointment,schedule,reschedule,change,cancel,0",
                voice=self.voice,
                timeout=6,
            ),
            say("We didn't receive a response. Please call back to schedule your appointment.", self.voice),
            hangup()
        ])

    def handle_input(self, speech_result: str, digits: str) -> str:
        """Route to the right scheduling action."""
        speech = speech_result.lower()

        if digits == "0" or any(w in speech for w in ["speak", "human", "representative", "person"]):
            return self.transfer_unavailable()

        # Check cancel/reschedule before book: "cancel my appointment" contains "appointment"
        if any(w in speech for w in ["cancel", "delete", "remove", "cancellation"]):
            return self._start_cancel_flow()

        if any(w in speech for w in ["reschedule", "change", "move", "different time"]):
            return self._start_reschedule_flow()

        if any(w in speech for w in ["book", "new", "schedule", "appointment", "make"]):
            return self._start_booking_flow()

        # Didn't understand
        return build_response([
            say(
                "I'm sorry, I didn't catch that. "
                "Please say 'book' to make a new appointment, "
                "'reschedule' to change one, or 'cancel' to cancel.",
                self.voice
            ),
            gather(
                action=f"/call/gather/{self.client_id}/scheduling",
                hints="book,reschedule,cancel",
                voice=self.voice,
            ),
            hangup()
        ])

    # ── Booking Flow ──────────────────────────────────────────────────────────

    def _start_booking_flow(self) -> str:
        """
        Step 1 of booking: offer available slots.
        
        TODO: Replace the example slots below with a real calendar call:
            from core.calendar_providers import get_calendar_provider
            provider = get_calendar_provider(self.skill_config)
            slots = provider.get_available_slots(days_ahead=7)
        """
        # STUB: In production, these come from Google Calendar / Calendly
        example_slots = [
            "Tomorrow at 10 AM",
            "Tomorrow at 2 PM",
            "Wednesday at 9 AM",
            "Wednesday at 3 PM",
        ]

        slots_spoken = ", or ".join(example_slots[:3])

        return build_response([
            say(
                f"I can offer you the following available times: {slots_spoken}. "
                "Which would you prefer? You can also ask for more options.",
                self.voice
            ),
            gather(
                action=f"/call/gather/{self.client_id}/scheduling_confirm",
                hints="tomorrow,10 AM,2 PM,Wednesday,9 AM,3 PM,more options",
                voice=self.voice,
                timeout=8,
            ),
            say("I didn't catch your choice. Please call back to complete your booking.", self.voice),
            hangup()
        ])

    # ── Reschedule Flow ───────────────────────────────────────────────────────

    def _start_reschedule_flow(self) -> str:
        """
        Rescheduling: collect their name/phone to look up the appointment.
        
        TODO: After collecting info, call:
            provider.find_appointment(name=..., phone=...)
            provider.reschedule_appointment(appt_id, new_slot)
        """
        return build_response([
            say(
                "To reschedule your appointment, I'll need to look up your booking. "
                "Please say your name after the tone.",
                self.voice
            ),
            gather(
                action=f"/call/gather/{self.client_id}/scheduling_lookup",
                hints="",
                voice=self.voice,
                timeout=8,
                input_type="speech",
            ),
            say("I didn't catch that. Please call back to reschedule.", self.voice),
            hangup()
        ])

    # ── Cancel Flow ───────────────────────────────────────────────────────────

    def _start_cancel_flow(self) -> str:
        """
        Cancellation flow.
        
        TODO: After collecting info, call:
            provider.cancel_appointment(appt_id)
        """
        return build_response([
            say(
                "To cancel your appointment, please say your name and we'll look up your booking.",
                self.voice
            ),
            gather(
                action=f"/call/gather/{self.client_id}/scheduling_cancel_lookup",
                hints="",
                voice=self.voice,
                timeout=8,
                input_type="speech",
            ),
            say("I didn't catch your name. Please call back to cancel your appointment.", self.voice),
            hangup()
        ])
