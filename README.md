# Family mystery line (working title)

A grandparent tells a true story on a phone call. It becomes a radio mystery with a
voice cast. A grandchild calls in and questions the characters, who can't reveal the
ending. Only the grandparent can, so the game ends in a real family call.

Built for the Sarvam Year-End Hackathon, in the Call Family More track.

## Where it is now

**Working:** a real phone call with an AI host in a Sarvam voice, in English and Tamil. It stops when
you talk over it, and typically replies in about 1.2 seconds.

**Being improved:** Tamil and mixed speech are sometimes misheard.

**Built, not tried on a real call yet:** a storyteller tells a story, the app turns it into a case, and
the storyteller approves it.

**Not built yet:** the characters, and playing the mystery.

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
| `call.py` | One conversation, from hearing to speaking. Holds the gate that waits for a yes. |
| `hosts.py` | What the host says on a chat, a story call and an approval call |
| `cases.py` | Turns a story into a case, with its ending in a separate file |
| `sarvam.py` | Sarvam's yes/no decisions (Prism) and case writing (105B) |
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

## Make a case

Use a made-up story while testing. Leave `server.py` and ngrok running, as above.

1. Ring the storyteller. Use `ta-IN` for a Tamil opening, `hi-IN` for Hindi, or leave it out for English:
   ```powershell
   .venv\Scripts\python phone.py story https://your-address.ngrok-free.app +919800000000 --language ta-IN
   ```
   The host asks for permission first. Without a clear yes it saves nothing and hangs up.
2. After the call, the server window says `Case ready` with a four-digit code. If it says there is no case
   yet, it gives you the command to try again.
3. Read `cases/<code>/case.json`. The ending is in `sealed.json` beside it.
4. Ring the storyteller to read it back and ask if the family may play it:
   ```powershell
   .venv\Scripts\python phone.py approve https://your-address.ngrok-free.app +919800000000 1210
   ```
5. See which cases are approved:
   ```powershell
   .venv\Scripts\python cases.py list
   ```

On a Mac or Linux, use `python3 -m venv .venv`, `.venv/bin/python` and `cp`.

## Privacy

- The AI says it is an AI, and that it keeps a written record, before the caller can speak.
- That record is the words, the detected languages and the reply delays, in `calls/` on your computer. Git ignores
  the folder. Call audio isn't saved. Delete the files when you don't need them.
- On a story call, nothing is saved until the caller clearly says yes. After that, the case and its ending go
  to `cases/`, which Git also ignores.
- A case stays closed until its storyteller says yes to it on an approval call.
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
