# Family Mystery

A grandparent tells a true story on a phone call. It becomes a radio mystery with a
voice cast. A grandchild calls in and questions the characters, who can't reveal the
ending. Only the grandparent can, so the game ends in a real family call.

Built for the Sarvam Year-End Hackathon, in the Call Family More track.

**[Watch the demo video](https://youtu.be/LECl0-bhHiM)** (under 2 minutes), then play it yourself at [mystery.job-joseph.com](https://mystery.job-joseph.com).

## Where it is now

The demo is one fictional case, played by voice at [mystery.job-joseph.com](https://mystery.job-joseph.com). Families making their own
cases by phone comes next. Most of that is built, but it isn't ready for real families yet.

**Works today, in the browser**
- The whole case, from the first question to the grandmother's ending. People have finished it, on a phone too.
- Ten languages: English, Tamil, Hindi, Bengali, Telugu, Kannada, Malayalam, Gujarati, Punjabi and Odia. The words in all but English are
  AI-written and unchecked by fluent speakers. Tamil and mixed speech are sometimes misheard.
- Installing the page as an app, from Chrome's own prompt or a button at the foot of the page, or with Add to Home Screen on an iPhone. It still needs
  the internet to play. Checked in Chrome on a computer only, not yet on a real phone.
- A solved case ends with one question to ask your own grandparent, and a button that opens WhatsApp with it written out.

**Works on a real phone call**
- Talking with the AI host in English and Tamil. It stops when you talk over it, and typically replied in about 1.2 seconds.
- Ringing the number and giving a case's code, which starts the case.
- A storyteller approving their case. The app had written that case from an ordinary chat call.

**Built, but not proven on a real phone call**
- The story call, where the host asks permission and then interviews a grandparent
- A whole game by phone, up to the ending
- The call home, which rings the storyteller once their mystery is solved and connects the two

**Next**
- Try those three on real phones with made-up stories, and only then with a real family.
- Let a storyteller ask for changes to a case. The full list is in the [roadmap](ROADMAP.md).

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
| `lines.py` | Every fixed line, in ten languages |
| `cases.py` | Turns a story into a case, with its ending in a separate file |
| `play.py` | The characters: who answers, what they know, and which clues are open |
| `ending.py` | How a game finishes, and the host's tips when a player is stuck |
| `home.py` | Rings the storyteller and connects them to the player who solved their mystery |
| `yes.py` | Decides if an answer was a clear yes |
| `sarvam.py` | Sarvam's decisions (Prism), case writing (105B), translation (Mayura) and names in other scripts (transliteration) |
| `example/` | A fictional case that is ready to play. Its ending is in there too, so no peeking. |
| `languages.py` | Picks the voice's language from the script of each sentence |
| `digits.py` | Finds a case code in speech, in English, Tamil and Hindi |
| `web/` | The page, in ten languages: a 3D tiffin carrier whose boxes are the suspects, and the browser's end of a call |
| `browser.py` | Our end of a browser call: raw sound both ways, plus captions and clues |
| `switch.py` | Opens and closes every line |
| `phone.py` | Points your Twilio number at the app, or has it call you |
| `rehearse.py` | Plays the web page's case out loud with an AI voice as the player, to test a whole call |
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
3. Open the lines, which start closed, then start the app and leave it running:
   ```powershell
   .venv\Scripts\python switch.py on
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
6. Have it ring you for a plain chat, to test the line:
   ```powershell
   .venv\Scripts\python phone.py chat https://your-address.ngrok-free.app +919800000000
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

## Play a case

`python cases.py example` adds a fictional case, 1210. Or use an approved case of your own.

1. Listen to the characters' voices. This saves a short clip of each in `calls/`:
   ```powershell
   .venv\Scripts\python check.py voices
   ```
   To change one, edit `CAST_VOICES` in `config.py`.
2. Try a case by typing, without a phone call:
   ```powershell
   .venv\Scripts\python play.py 1210
   ```
   Add `--questions example/questions.txt` to have a list of questions asked for you, which is handy after changing a prompt.
3. Ring your Twilio number and say the code, or press the keys. Calling a US number from India costs
   you an international call, so to have it ring you instead:
   ```powershell
   .venv\Scripts\python phone.py call https://your-address.ngrok-free.app +919800000000
   ```
4. Or ring someone and go straight to a case. Add `--language ta-IN` for a Tamil opening:
   ```powershell
   .venv\Scripts\python phone.py play https://your-address.ngrok-free.app +919800000000 1210
   ```
   Say a character's name to talk to them. They answer in the language you use.

5. Or open http://localhost:8026 and play 1210 from your browser. No phone needed.

On a Mac or Linux, use `python3 -m venv .venv`, `.venv/bin/python` and `cp`.

## Open and close the lines

Every call spends Sarvam credit, and phone calls spend Twilio credit too. Close the lines when you aren't using them:

```powershell
.venv\Scripts\python switch.py off
```

`on` opens them again, and `status` tells you which it is. No restart is needed. While they are closed:

- nobody can start a call by phone or browser, and calls in progress end within a few seconds
- people who ring get a busy tone, which Twilio doesn't charge for
- `phone.py` won't ring anyone
- the web page stays up and says the lines are closed

To do it from your phone, set `SWITCH_PASSWORD` in `.env` to at least 12 characters, restart the app, and open
`/switch` on your address. It keeps you signed in for 30 days.

## Keep it running

On a Linux machine that is always on, such as a Raspberry Pi 5 with a 64-bit system, clone the repo to
`~/projects/family-mystery`, install it as above, and then:

```
chmod 600 .env
mkdir -p ~/.config/systemd/user && cp deploy/family-mystery.service ~/.config/systemd/user/
systemctl --user daemon-reload && systemctl --user enable --now family-mystery
curl http://127.0.0.1:8026/health
```

The app listens on that machine only. Put a tunnel in front of it and let through only `/voice`, `/ws`,
`/chat`, `/story`, `/approve` and `/play`, plus `/`, `/web/`, `/lines`, `/talk`, `/browser` and `/switch` for the
web page. Don't add a login page in front of them: Twilio can't sign in,
and the app checks Twilio's signature itself. Then run `phone.py point` with the new address.

### Update it

On that machine, in the app's folder:

```
python3 deploy/update.py          # go to the newest main
python3 deploy/update.py --try    # only test the newest main
python3 deploy/update.py --back   # return to the version before the last update
```

An update tests the new version in a separate folder, which it then deletes. It backs up `.env`, `switch.json` and `cases/`, restarts
the app and checks it. If the app doesn't come up properly, it goes back by itself. It won't start while someone may be on a call.

The last three backups are in `~/backups/family-mystery`. They hold your keys and every case, so a case you delete stays in them until
three more updates have passed. Delete it there too if it must go now. The backups are on the same machine, so they don't protect you
if its disk fails.

## Privacy

- Before anyone can speak, they are told that the voices are AI and that a written record is kept: by the host on the phone, and by
  the page in the browser.
- That record is the words, the detected languages and the reply delays, in `calls/` on your computer. Git ignores
  the folder. Call audio isn't saved. Delete the files when you don't need them.
- On an always-on machine, `deploy/update.py` keeps copies of your cases. See "Update it" above.
- On a story call, nothing is saved until the caller clearly says yes. After that, the case and its ending go
  to `cases/`, which Git also ignores.
- Anyone who rings and gives an approved case's four-digit code can play it. A call ends after three wrong
  codes, but codes can still be guessed, so don't approve a story you wouldn't want a stranger to hear.
- The web page can play only the fictional case, 1210. It shows your Twilio number while the lines are open,
  unless you set `SHOW_NUMBER=no`.
- On the approval call, the storyteller is asked if they may be rung when someone solves their mystery. Only after a yes is
  their number kept, in the case's own folder. The app doesn't hear or record what the two of them then say.
- A case stays closed until its storyteller says yes to it on an approval call.
- The server window doesn't show what callers say unless you set `LOG_LEVEL=DEBUG`.
- Audio and text pass through Sarvam to make a call work, and through Twilio on a phone call.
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
