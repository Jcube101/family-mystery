"""Set up the Twilio number, or have it call you.

python phone.py point https://your-address.ngrok-free.app
python phone.py call https://your-address.ngrok-free.app +919800000000
python phone.py chat https://your-address.ngrok-free.app +919800000000
python phone.py story https://your-address.ngrok-free.app +919800000000 --language ta-IN
python phone.py approve https://your-address.ngrok-free.app +919800000000 1210
python phone.py play https://your-address.ngrok-free.app +919800000000 1210 --language ta-IN
"""

import argparse
import asyncio
import json
from urllib.error import URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

from twilio.base.exceptions import TwilioRestException
from twilio.rest import Client

import cases
import config
import hosts
import play
from languages import NAMES, code_of
from lines import PERMISSION_LANGUAGES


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


def check_lines(address: str) -> None:
    """Stop before ringing anyone if the app would only hang up on them."""
    request = Request(app_url(address, "lines"), headers={"User-Agent": "family-mystery"})
    try:
        with urlopen(request, timeout=15) as reply:
            is_open = json.load(reply)["open"]
    except (URLError, TimeoutError, ValueError, KeyError) as error:
        raise SystemExit(f"The app doesn't answer at that address, so nobody was rung: {error}")
    if not is_open:
        raise SystemExit("The lines are closed, so nobody was rung. Open them first: python switch.py on")


def main() -> None:
    parser = argparse.ArgumentParser(description="Set up the Twilio number, or have it call you.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, summary in (
        ("point", "send calls to your number to this app"),
        ("call", "ring someone as if they had rung your number"),
        ("chat", "ring someone for a plain chat, to test the line"),
        ("story", "ring a storyteller and collect a story"),
        ("approve", "read a case to its storyteller and ask if it may be played"),
        ("play", "ring someone to play an approved case"),
    ):
        command = commands.add_parser(name, help=summary)
        command.add_argument("address", help="your public https:// address")
        if name != "point":
            command.add_argument("to", help="the phone to ring, such as +919800000000")
        if name == "story":
            command.add_argument("--language", choices=PERMISSION_LANGUAGES, default="en-IN")
        if name == "play":
            command.add_argument("--language", choices=[code_of(n) for n in NAMES], default="en-IN")
        if name in ("approve", "play"):
            command.add_argument("code", help="the case's four-digit code")
    args = parser.parse_args()

    if args.command in ("approve", "play"):
        try:
            case = cases.load(args.code)
        except KeyError:
            raise SystemExit(f"There's no case {args.code}. See: python cases.py list")
        if args.command == "approve" and not cases.ready_to_approve(case):
            raise SystemExit(f"This case can't be approved: {cases.describe(case)}")
        if args.command == "play" and case["status"] != "approved":
            raise SystemExit(f"Its storyteller hasn't approved this case: {cases.describe(case)}")

    config.require("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_NUMBER")
    if args.command != "point":
        check_lines(args.address)
    client = Client(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN)
    try:
        if args.command == "point":
            point(client, args.address)
        elif args.command == "call":
            ring(client, args.to, app_url(args.address))
        elif args.command == "chat":
            ring(client, args.to, app_url(args.address, "chat"))
        elif args.command == "story":
            ring(client, args.to, app_url(args.address, "story", language=args.language))
        elif args.command == "approve":
            ring(client, args.to, app_url(args.address, "approve", code=args.code))
        else:
            print("Casting the voices and writing the opening.")
            asyncio.run(play.prepare(args.code, args.language))
            url = app_url(args.address, "play", code=args.code, language=args.language)
            ring(client, args.to, url)
    except TwilioRestException as error:
        raise SystemExit(f"Twilio said no: {error.msg} (code {error.code})")


if __name__ == "__main__":
    main()
