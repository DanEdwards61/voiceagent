"""
Feedback / Follow-up Skill
Handles: inbound feedback requests + outbound feedback calls/SMS.

Inbound: caller can voluntarily leave feedback.
Outbound: your system triggers a call/SMS to a customer after service.

Config example:
  skills:
    feedback:
      enabled: true
      rating_scale: 5           # 1-5 or 1-10
      questions:
        - "How would you rate your overall experience?"
        - "Would you recommend us to a friend?"
      sms_template: "Hi {name}, thanks for visiting {business}! How was your experience? Reply 1-5."
      webhook_url: "https://yourcrm.com/webhooks/feedback"  # where to send results
"""

from skills.base import BaseSkill
from core.twiml_helpers import say, gather, hangup, build_response


class FeedbackSkill(BaseSkill):

    def handle_entry(self, caller: str) -> str:
        """Entry point for inbound feedback calls."""
        questions = self.skill_config.get("questions", [
            "How would you rate your overall experience today?"
        ])
        scale = self.skill_config.get("rating_scale", 5)
        first_question = questions[0]

        return build_response([
            say(
                f"Thank you for calling {self.business_name}. "
                f"We'd love to hear about your recent experience. "
                f"{first_question} "
                f"Please press a number from 1 to {scale}, where 1 is poor and {scale} is excellent.",
                self.voice
            ),
            gather(
                action=f"/call/gather/{self.client_id}/feedback",
                hints=",".join(str(i) for i in range(1, scale + 1)),
                voice=self.voice,
                timeout=8,
                num_digits=1,
            ),
            say("We didn't receive your rating. Thank you for calling.", self.voice),
            hangup()
        ])

    def handle_input(self, speech_result: str, digits: str) -> str:
        """Receive a rating and optionally ask a follow-up."""
        scale = self.skill_config.get("rating_scale", 5)

        # Validate rating
        rating = None
        if digits and digits.isdigit():
            rating = int(digits)
        elif speech_result:
            for word in speech_result.split():
                if word.isdigit():
                    rating = int(word)
                    break

        if not rating or not (1 <= rating <= scale):
            return build_response([
                say(f"I didn't catch a valid rating. Please call back and press a number between 1 and {scale}.", self.voice),
                hangup()
            ])

        # Log the rating (TODO: send to webhook or database)
        print(f"[FEEDBACK] client={self.client_id} rating={rating}/{scale}")
        self._log_feedback(rating)

        # Personalized response based on rating
        if rating >= 4:
            message = (
                f"Thank you so much! We're thrilled you had a great experience. "
                f"We look forward to serving you again."
            )
        elif rating == 3:
            message = (
                f"Thank you for your feedback. We're always working to improve. "
                f"We hope to serve you better next time."
            )
        else:
            message = (
                f"We're sorry to hear your experience wasn't perfect. "
                f"Your feedback helps us improve. Someone may reach out to you soon."
            )

        return build_response([
            say(message, self.voice),
            hangup()
        ])

    def _log_feedback(self, rating: int):
        """
        Log feedback result.
        
        TODO: Send to a webhook, save to database, or push to CRM.
        Example:
            import requests
            webhook_url = self.skill_config.get("webhook_url")
            if webhook_url:
                requests.post(webhook_url, json={
                    "client_id": self.client_id,
                    "rating": rating,
                    "timestamp": datetime.now().isoformat()
                })
        """
        pass  # Logging stub — integrate your storage/webhook here
