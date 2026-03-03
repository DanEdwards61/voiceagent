"""
TwiML Helpers
Thin wrappers that produce Twilio Markup Language (TwiML) XML fragments.
Use build_response() to assemble fragments into a complete response.
"""


def say(text: str, voice: str = "Polly.Joanna") -> str:
    return f'<Say voice="{voice}">{text}</Say>'


def gather(
    action: str,
    hints: str = "",
    voice: str = None,
    timeout: int = 5,
    num_digits: int = None,
    input_type: str = None,
) -> str:
    input_val = input_type if input_type else "speech dtmf"
    attrs = f'action="{action}" input="{input_val}" timeout="{timeout}"'
    if hints:
        attrs += f' hints="{hints}"'
    if num_digits is not None:
        attrs += f' numDigits="{num_digits}"'
    return f'<Gather {attrs}/>'


def hangup() -> str:
    return '<Hangup/>'


def build_response(parts: list) -> str:
    body = "\n  ".join(parts)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<Response>\n  {body}\n</Response>'


def transfer_to(number: str, caller_id: str = "") -> str:
    caller_attr = f' callerId="{caller_id}"' if caller_id else ""
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<Response>\n  <Dial{caller_attr}>{number}</Dial>\n</Response>'
    )
