"""
Office Skill
Handles: business hours, address/directions, holiday closures, human transfer.

Config example (in client YAML):
  skills:
    office:
      enabled: true
      address: "123 Main St, Springfield, IL 62701"
      directions_hint: "We're next to the CVS on Main Street"
      phone_display: "(555) 123-4567"
      hours:
        monday:    "9:00 AM - 5:00 PM"
        tuesday:   "9:00 AM - 5:00 PM"
        wednesday: "9:00 AM - 5:00 PM"
        thursday:  "9:00 AM - 5:00 PM"
        friday:    "9:00 AM - 4:00 PM"
        saturday:  "closed"
        sunday:    "closed"
      holidays:
        - date: "2025-12-25"
          name: "Christmas Day"
        - date: "2026-01-01"
          name: "New Year's Day"
"""

from datetime import datetime, date
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from skills.base import BaseSkill
from core.twiml_helpers import say, gather, hangup, build_response


class OfficeSkill(BaseSkill):

    def handle_entry(self, caller: str) -> str:
        """Greet and offer office info options."""
        return build_response([
            say(
                f"You've reached the office information line for {self.business_name}. "
                "You can ask about our hours, address, or whether we're open today. "
                "You can also press 0 at any time to speak with someone.",
                self.voice
            ),
            gather(
                action=f"/call/gather/{self.client_id}/office",
                hints="hours,address,directions,open,closed,speak to someone,representative,0",
                voice=self.voice,
                timeout=6,
            ),
            # If no input, give them the status automatically
            self._auto_status_response(),
        ])

    def handle_input(self, speech_result: str, digits: str) -> str:
        """Respond to what the caller asked."""
        speech = speech_result.lower()

        # Transfer to human
        if digits == "0" or any(w in speech for w in ["speak", "human", "representative", "person", "agent"]):
            return self.transfer_unavailable()

        # Hours
        if any(w in speech for w in ["hour", "open", "close", "today", "when"]):
            return self._hours_response()

        # Address / directions
        if any(w in speech for w in ["address", "direction", "location", "where", "find you", "located"]):
            return self._address_response()

        # Didn't understand — give them the status and options
        return build_response([
            say("I didn't quite catch that. Let me give you our current status.", self.voice),
            say(self._get_status_message(), self.voice),
            say(self._get_hours_summary(), self.voice),
            self._address_twiml(),
            hangup()
        ])

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _auto_status_response(self) -> str:
        """If caller doesn't say anything, speak the current status."""
        return say(
            self._get_status_message() + " " + self._get_hours_summary() + " " + self._get_address_line(),
            self.voice
        )

    def _hours_response(self) -> str:
        status = self._get_status_message()
        hours_summary = self._get_hours_summary()
        return build_response([
            say(f"{status} {hours_summary}", self.voice),
            hangup()
        ])

    def _address_response(self) -> str:
        address_line = self._get_address_line()
        return build_response([
            say(address_line, self.voice),
            hangup()
        ])

    def _address_twiml(self) -> str:
        return say(self._get_address_line(), self.voice)

    def _get_status_message(self) -> str:
        """Returns 'We are currently open/closed' based on current time."""
        if self._is_holiday_today():
            holiday_name = self._get_todays_holiday()
            return f"We are closed today in observance of {holiday_name}."

        if self._is_open_now():
            return f"{self.business_name} is currently open."
        else:
            return f"{self.business_name} is currently closed."

    def _get_hours_summary(self) -> str:
        """Returns today's hours and a weekly summary."""
        hours = self.skill_config.get("hours", {})
        today_name = datetime.now().strftime("%A").lower()
        today_hours = hours.get(today_name, "not listed")

        if today_hours.lower() == "closed":
            today_str = f"We are closed today, {datetime.now().strftime('%A')}."
        else:
            today_str = f"Today, {datetime.now().strftime('%A')}, our hours are {today_hours}."

        # Build weekly summary
        days = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
        week_parts = []
        for day in days:
            h = hours.get(day, "closed")
            week_parts.append(f"{day.capitalize()}: {h}")

        weekly = " ".join(week_parts)
        return f"{today_str} Our weekly hours are: {weekly}."

    def _get_address_line(self) -> str:
        address = self.skill_config.get("address", "")
        directions = self.skill_config.get("directions_hint", "")
        phone = self.skill_config.get("phone_display", "")

        parts = []
        if address:
            parts.append(f"We are located at {address}.")
        if directions:
            parts.append(directions)
        if phone:
            parts.append(f"You can also reach us by phone at {phone}.")

        return " ".join(parts) if parts else "Address information is not available."

    def _is_open_now(self) -> bool:
        """Check if the business is open right now based on hours config."""
        tz_name = self.skill_config.get("timezone", self.client_config.get("timezone", "America/Chicago"))
        try:
            tz = ZoneInfo(tz_name)
        except Exception:
            tz = ZoneInfo("America/Chicago")

        now = datetime.now(tz)
        day_name = now.strftime("%A").lower()
        hours = self.skill_config.get("hours", {})
        today_hours = hours.get(day_name, "closed")

        if today_hours.lower() == "closed":
            return False

        try:
            open_str, close_str = [t.strip() for t in today_hours.split("-")]
            open_time = datetime.strptime(open_str, "%I:%M %p").replace(
                year=now.year, month=now.month, day=now.day, tzinfo=tz
            )
            close_time = datetime.strptime(close_str, "%I:%M %p").replace(
                year=now.year, month=now.month, day=now.day, tzinfo=tz
            )
            return open_time <= now <= close_time
        except Exception:
            return False

    def _is_holiday_today(self) -> bool:
        today_str = date.today().isoformat()
        holidays = self.skill_config.get("holidays", [])
        return any(h.get("date") == today_str for h in holidays)

    def _get_todays_holiday(self) -> str:
        today_str = date.today().isoformat()
        holidays = self.skill_config.get("holidays", [])
        for h in holidays:
            if h.get("date") == today_str:
                return h.get("name", "a holiday")
        return "a holiday"
