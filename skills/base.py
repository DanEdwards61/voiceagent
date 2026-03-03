"""
BaseSkill
All voice skills extend this class. Provides shared config accessors
and common behaviors like transferring to a human.
"""

from core.twiml_helpers import transfer_to


class BaseSkill:

    def __init__(self, client_config: dict, skill_config: dict):
        self.client_config = client_config
        self.skill_config = skill_config
        self.client_id = client_config["client_id"]
        self.business_name = client_config.get("business_name", "our office")
        self.voice = client_config.get("voice", "Polly.Joanna")

    def handle_entry(self, caller: str) -> str:
        raise NotImplementedError

    def handle_input(self, speech_result: str, digits: str) -> str:
        raise NotImplementedError

    def transfer_unavailable(self) -> str:
        """Transfer the caller to the human fallback number from client config."""
        number = self.client_config.get("transfer_number", "")
        if not number:
            from core.twiml_helpers import say, hangup, build_response
            return build_response([
                say("We're sorry, no one is available to take your call right now. Please try again later.", self.voice),
                hangup()
            ])
        return transfer_to(number)
