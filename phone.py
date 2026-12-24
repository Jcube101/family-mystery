"""Set up the Twilio number, or have it call you.

python phone.py point https://your-address.ngrok-free.app
python phone.py call https://your-address.ngrok-free.app +919800000000
"""

import argparse
from urllib.parse import urlsplit

from twilio.base.exceptions import TwilioRestException
from twilio.rest import Client

import config


def voice_url(address: str) -> str:
    parts = urlsplit(address)
    if parts.scheme != "https" or not parts.netloc:
        raise SystemExit("The address must start with https://")
    return f"https://{parts.netloc}/voice"


def point(client: Client, address: str) -> None:
    numbers = client.incoming_phone_numbers.list(phone_number=config.TWILIO_NUMBER, limit=1)
    if not numbers:
        raise SystemExit("TWILIO_NUMBER isn't on this Twilio account. Check it in .env.")
    numbers[0].update(voice_url=voice_url(address), voice_method="POST", voice_application_sid="")
    print("Done. Calls to your Twilio number now reach this app.")


def call(client: Client, address: str, to: str) -> None:
    client.calls.create(to=to, from_=config.TWILIO_NUMBER, url=voice_url(address))
    print("Calling now. Pick up.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Set up the Twilio number, or have it call you.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("point", "call"):
        command = commands.add_parser(name)
        command.add_argument("address", help="your public https:// address")
        if name == "call":
            command.add_argument("to", help="the phone to ring, such as +919800000000")
    args = parser.parse_args()

    config.require("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_NUMBER")
    client = Client(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN)
    try:
        if args.command == "point":
            point(client, args.address)
        else:
            call(client, args.address, args.to)
    except TwilioRestException as error:
        raise SystemExit(f"Twilio said no: {error.msg} (code {error.code})")


if __name__ == "__main__":
    main()
