# Family mystery line (working title)

A grandparent tells a true story on a phone call. It becomes a radio mystery with a
voice cast. A grandchild calls in and questions the characters, who can't reveal the
ending. Only the grandparent can, so the game ends in a real family call.

Built for the Sarvam Year-End Hackathon, in the Call Family More track.

## Where it is now

**Working:** a real phone call with an AI host in a Sarvam voice, in English and Tamil. It stops when
you talk over it, and typically replies in about 1.2 seconds.

**Being improved:** Tamil and mixed speech are sometimes misheard.

**Not built yet:** stories, characters and the mystery.

## How a call works

```
Phone -> Twilio Media Streams -> Pipecat
  -> Sarvam speech-to-text (Saaras v4, detects the language, handles mixed speech)
  -> Sarvam LLM (105B Conversations)
  -> Sarvam text-to-speech (Bulbul v4 Flash, told the language of each sentence)
  -> back to the phone
```

If you talk over the AI, it stops and listens.

| File | What it does |
| --- | --- |
| `server.py` | Answers Twilio. Refuses anything Twilio didn't sign. |
| `call.py` | One conversation, from hearing to speaking |
| `languages.py` | Picks the voice's language from the script of each sentence |
| `phone.py` | Points your Twilio number at the app, or has it call you |
| `check.py` | Tests your keys and the voice without a phone call |

## Run it on Windows

You need Python 3.12, a Sarvam API key, a Twilio number on a paid account, and
[ngrok](https://ngrok.com/download) with its authtoken set. Run these in PowerShell.

1. Install:
   ```powershell
   py -3.12 -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   copy .env.example .env
   notepad .env
   ```
   Fill in the four settings at the top of `.env` and save.
2. Check the keys and the voice:
   ```powershell
   .venv\Scripts\python check.py
   ```
3. Start the app and leave it running:
   ```powershell
   .venv\Scripts\python server.py
   ```
4. In a second window, open it to the internet and leave that running too:
   ```powershell
   ngrok http 8026
   ```
5. In a third window, point your number at the `https://` address ngrok shows:
   ```powershell
   .venv\Scripts\python phone.py point https://your-address.ngrok-free.app
   ```
6. Ring your Twilio number. Or have it ring you, which avoids an international call:
   ```powershell
   .venv\Scripts\python phone.py call https://your-address.ngrok-free.app +919800000000
   ```
   Calls to India must be allowed in Twilio's Voice geographic permissions.

If ngrok gives you a new address later, repeat step 5.

On a Mac or Linux, use `python3 -m venv .venv`, `.venv/bin/python` and `cp`.

## Privacy

- The AI says it is an AI, and that it keeps a written record, before the caller can speak.
- That record is the words, the detected languages and the reply delays, in `calls/` on your computer. Git ignores
  the folder. Call audio isn't saved. Delete the files when you don't need them.
- Audio and text pass through Twilio and Sarvam to make the call work.
- No real family stories, recordings or names belong in this repo.

## Tests

```
pip install -r requirements-dev.txt
pytest
```

The tests run whole calls against stand-ins for Twilio and Sarvam, so they need no keys
and cost nothing. They check the wiring, not how the real services sound or how fast they are.

## More

- [SPEC.md](SPEC.md): how it must behave
- [ROADMAP.md](ROADMAP.md): what's done and what's next
- [LEARNINGS.md](LEARNINGS.md): decisions and surprises
- [CONTRIBUTING.md](CONTRIBUTING.md): how to help
- [CLAUDE.md](CLAUDE.md): rules for AI coding sessions

## Licence

[MIT](LICENSE)
