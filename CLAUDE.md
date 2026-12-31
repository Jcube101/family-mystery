# CLAUDE.md

Working guide for Claude Code sessions in this repo.

**Living document**, kept by Job and Claude Code sessions. Last updated: 2026-12-31.

## This repo is public: read first

- **No real family material:** no recordings, transcripts, names or stories. Examples are fictional.
- **No secrets:** no API keys, phone numbers or account IDs. Keys live in `.env`, which Git ignores.
- **No private details** in files, comments or commit messages: tunnel addresses, home-folder
  paths, usernames, other projects, or the names and links of unreleased models.
- Host-specific notes go in `CLAUDE.local.md`, which Git ignores.
- Before every push, read the diff for all of the above.

## Locked decisions

These are Job's calls. Don't change them without asking.

- The characters can't reveal the ending. Only the storyteller can.
- Callers are told they are talking to an AI and being recorded, before they can speak.
- The storyteller approves a case before anyone plays it.
- Any language in, and the reply follows the speaker's language. Tamil and English come first.
- Get one call working before adding features.

## The code

- `server.py`: answers Twilio. `/voice` (the front desk), `/chat`, `/story`, `/approve` and `/play` check Twilio's signature and issue a one-time pass, and
  `/ws` accepts only a stream carrying that pass. Don't add a way around either check. `/talk` and `/browser` do the same for the web page.
- `call.py`: the Pipecat pipeline for one call.
- `hosts.py`: the host's words and the plan for each kind of call. Permission lines are fixed, not improvised.
- `lines.py`: every fixed line, by language. A new language needs lines here, and words in `example/words.json`, `example/ending.json`
  `web/names.json` and `web/words.json`. `GET /lines` offers it to the page as soon as it is in `lines.py`.
- `cases.py`: writes, checks and approves cases. Only `cases.approve` may open one.
  `sealed.json` holds the ending: never load it into anything that runs a character.
- `play.py`: the game, with no phone code in it. `Game` must never see `sealed.json`. The only code that
  opens it during a game is `cases.spoils`, which returns only yes or no.
- `ending.py`: what happens once every clue is found, or time runs out, and the host's tips. Only a made-up case may
  have `ending.json`, a stand-in's telling of the ending. `cases.stand_in` reads it, after the last clue and never before.
- `home.py`: the call home. Nobody is rung unless `cases.storyteller_phone` has their number, which is saved only after they
  say yes on the approval call. Never log or print that number.
- `yes.py`: whether an answer was a clear yes.
- `sarvam.py`: Prism decisions, case writing, translation and transliteration.
- After changing a character's prompt, run `play.py 1210 --questions example/questions.txt` twice. Tests can't judge how characters talk.
- `switch.py`: whether any call may happen. Every new way to start a call must check it.
- `browser.py`: the server's end of a browser call. Captions come after `Censor`, never before it.
- `web/words.json`: the page's own words, by language. Its `notice` is the only place a browser player is told about the AI and the record
  before speaking, so it stays beside the Start button.
- `web/`: the page, in plain HTML, CSS and JavaScript with no build step. Only `config.BROWSER_CASE` may be played from it.
  `vendor/` is three.js cut down to the parts `tiffin.js` imports. To use another part, bundle it again with esbuild.
  `names.json` is what everyone is called in each language. The `fonts/*-title.woff2` files hold only the letters in it, and in the page's titles, so remake them when a name or a title changes.
  `app.webmanifest` and `service-worker.js` make the page installable. The service worker keeps only the offline page. Don't have it keep the game's files:
  an old copy would hide fixes. The `icon-*.png` files are drawn from `icon.svg`, so remake them when it changes.
- `digits.py`: finds a spoken case code.
- `languages.py`: picks the voice's language from a sentence's script.
- `phone.py`, `check.py` and `rehearse.py`: command-line helpers. `rehearse.py` plays a whole call out loud, so run it before going live.
- `deploy/update.py`: the only way to update the always-on machine. It uses only Python's standard library, because it runs outside the app.
- `config.py`: every setting. Nothing else reads the environment.

## Rules

- **Check current docs first.** Read Sarvam's, Twilio's and Pipecat's live docs before changing
  integration code. Model names and limits change often.
- **Pipecat is pinned to 1.19.0,** which pins `sarvamai` 0.1.28. It refuses Sarvam voice models it
  doesn't list. Don't upgrade either one in passing.
- **Never copy the app's folder to back it up or test it** on the always-on machine. Use `deploy/update.py`. If it can't do what you need,
  change it.
- **The app uses port 8026.** Don't move it without checking Job's port registry.
- **Tamil goes in Tamil script,** never romanised. AI-written Tamil is unchecked until a fluent
  speaker has read it, so say so.
- **Say what is untested.** Passing tests here means the wiring works, not that a real call does.
- Run `python -m pytest` before every push.

## Keeping the docs current

Update these in the same commit as the change they describe. Add and correct, but don't delete or
reorder Job's decisions without asking.

| File | Holds |
| --- | --- |
| `README.md` | What it is, what works now, how to run it |
| `SPEC.md` | How it must behave |
| `ROADMAP.md` | Status, build order and changelog |
| `LEARNINGS.md` | Decisions with reasons, and surprises worth not repeating |
| `CONTRIBUTING.md` | How someone else can help |
