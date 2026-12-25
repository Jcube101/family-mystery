# Roadmap

**Living document**, kept by Job and Claude Code sessions. Last updated: 2026-12-25.

| Symbol | Meaning |
| --- | --- |
| ✅ | Shipped: works on a real call |
| 🚧 | In progress |
| 📋 | Planned |
| 💡 | Idea, no commitment |

## 1. One working call 🚧

- First real calls made on 2026-12-25, in English and Tamil. What's left is below.
- **Done when,** on a real phone call:
  - [x] you speak, a Sarvam voice answers, and both sides are clear
  - [x] the delay is measured over ten turns: typically 1.2 seconds, 1.6 at worst, over 14 turns
  - [x] talking over the voice stops it, and it answers what you said
  - [ ] Tamil is understood reliably and answered in Tamil (works, with some mishearing)
  - [ ] Tamil and English mixed in one sentence is understood reliably (same)
  - [ ] the reply follows a change of language, including a request for Hindi

## 2. Story in, case out 🚧

- Built and tested with stand-ins: the story call, consent, case writing, the leak check and the approval call
- **Done when,** on real calls with a made-up story:
  - [ ] a yes starts the interview, and a no hangs up with nothing saved
  - [ ] the host lets a slow storyteller finish, and asks what only they should tell
  - [ ] a case comes out that is worth playing and doesn't leak
  - [ ] the read-back sounds right in Tamil, and a yes approves the case
- A fluent speaker checks the fixed Tamil and Hindi lines in `hosts.py`
- The storyteller can ask for changes
- Always-on home for the app, off the laptop

## 3. Characters who keep a secret 📋

- Three characters with their own voices, and switching between them by name
- Each case's names sent to Sarvam as `keyterms`, so they are heard correctly
- Clues that unlock with the right question
- Tests that try to trick the ending out of them

## 4. The call home 📋

- Hand the caller to the storyteller for the ending
- Try it with real callers
- Demo video

## Later 💡

- Ring the number, hang up, and get called back, so relatives don't pay for an international call
- A character who calls back with a tip
- A ready-made fictional case that anyone can play
- Faster replies

## Changelog

- **2026-12-25:** Added the story call, case writing and the approval call. Not tried on a real call yet.
- **2026-12-25:** Second real call, in Tamil and English. Reply language now follows the caller's latest
  message and covers every language the voice speaks. Detected languages are saved with the record.
- **2026-12-25:** First real call: a short chat in English, with the app ringing the phone.
- **2026-12-25:** First version of the call. Added the standard docs. Moved the app to port 8026.
