"""Set up the Twilio number, or have it call you.

python phone.py point https://your-address.ngrok-free.app
python phone.py call https://your-address.ngrok-free.app +919800000000
python phone.py story https://your-address.ngrok-free.app +919800000000 --language ta-IN
python phone.py approve https://your-address.ngrok-free.app +919800000000 1210
"""

import argparse
from urllib.parse import urlencode, urlsplit

from twilio.base.exceptions import TwilioRestException
from twilio.rest import Client

import cases
import config
import hosts


def app_url(address: str, path: str = "voice", **query: str) -> str:
    parts = urlsplit(address)
    if parts.scheme != "https" or not parts.netloc:
        raise SystemExit("The address must start with https://")
    return f"https://{parts.netloc}/{path}" + (f"?{urlencode(query)}" if query else "")


def point(client: Client, address: str) -> None:
    numbers = client.incoming_phone_numbers.list(phone_number=config.TWILIO_NUMBER, limit=1)
    if not numbers:
        raise SystemExit("TWILIO_NUMBER isn't on this Twilio account. Check it in .env.")
    numbers[0].update(voice_url=app_url(address), voice_method="POST", voice_application_sid="")
    print("Done. Calls to your Twilio number now reach this app.")


def ring(client: Client, to: str, url: str) -> None:
    client.calls.create(to=to, from_=config.TWILIO_NUMBER, url=url)
    print("Calling now. Pick up.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Set up the Twilio number, or have it call you.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, summary in (
        ("point", "send calls to your number to this app"),
        ("call", "ring someone for a chat"),
        ("story", "ring a storyteller and collect a story"),
        ("approve", "read a case to its storyteller and ask if it may be played"),
    ):
        command = commands.add_parser(name, help=summary)
        command.add_argument("address", help="your public https:// address")
        if name != "point":
            command.add_argument("to", help="the phone to ring, such as +919800000000")
        if name == "story":
            command.add_argument("--language", choices=hosts.LINES, default="en-IN")
        if name == "approve":
            command.add_argument("code", help="the case's four-digit code")
    args = parser.parse_args()

    if args.command == "approve":
        try:
            case = cases.load(args.code)
        except KeyError:
            raise SystemExit(f"There's no case {args.code}. See: python cases.py list")
        if not cases.ready_to_approve(case):
            raise SystemExit(f"This case can't be approved: {cases.describe(case)}")

    config.require("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_NUMBER")
    client = Client(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN)
    try:
        if args.command == "point":
            point(client, args.address)
        elif args.command == "call":
            ring(client, args.to, app_url(args.address))
        elif args.command == "story":
            ring(client, args.to, app_url(args.address, "story", language=args.language))
        else:
            ring(client, args.to, app_url(args.address, "approve", code=args.code))
    except TwilioRestException as error:
        raise SystemExit(f"Twilio said no: {error.msg} (code {error.code})")


if __name__ == "__main__":
    main()
