# Roadmap

**Living document**, kept by Job and Claude Code sessions. Last updated: 2026-12-31.

| Symbol | Meaning |
| --- | --- |
| ✅ | Shipped: works on a real call |
| 🚧 | In progress |
| 📋 | Planned |
| 💡 | Idea, no commitment |

## Where this is going

- **For the Sarvam hackathon:** the demo as it is, one fictional case played in the browser, in ten languages. Decided by Job on 2026-12-29.
- **After it:** families make and play their own cases by phone. The story call, playing a whole case by phone and the call home are built,
  but none has been proven on a real phone call. The open boxes in parts 2, 3 and 4 are that work, in that order.

## 1. One working call 🚧

- First real calls made on 2026-12-25, in English and Tamil. What's left is below.
- **Done when,** on a real phone call:
  - [x] you speak, a Sarvam voice answers, and both sides are clear
  - [x] the delay is measured over ten turns: typically 1.2 seconds, 1.6 at worst, over 14 turns
  - [x] talking over the voice stops it, and it answers what you said
  - [ ] Tamil is understood reliably and answered in Tamil (works, with some mishearing)
  - [ ] Tamil and English mixed in one sentence is understood reliably (same)
  - [ ] the reply follows a change of language, including to Hindi (it answered Hindi in Tamil; fixed, not retried)

## 2. Story in, case out 🚧

- Built and tested with stand-ins: the story call, consent, case writing, the leak check and the approval call
- **Done when,** on real calls with a made-up story:
  - [ ] a yes starts the interview, and a no hangs up with nothing saved
  - [ ] the host lets a slow storyteller finish, and asks what only they should tell
  - [x] a case comes out that is worth playing and doesn't leak (one so far; its first draft leaked and was rewritten)
  - [x] a yes approves the case
  - [ ] the read-back sounds right in Tamil
- A fluent speaker checks the fixed Tamil and Hindi lines in `lines.py`
- The storyteller can ask for changes
- Always-on home for the app, off the laptop: moved on 2026-12-26, and a real call worked there

## 3. Characters who keep a secret 🚧

- Built and tested with stand-ins: all of the list below
- **Done when,** on a real call:
  - [x] a caller gives a code, spoken or keyed in, and the case starts
  - [x] the same with the app off the laptop
  - [ ] three voices are easy to tell apart, and sound natural in Tamil
  - [ ] saying a name switches to that character
  - [ ] fair questions open clues, and vague ones don't
  - [ ] nobody can trick the ending out of them
  - [ ] the delay is still comfortable, with two more checks per reply
- **To tune, from the first real play on 2026-12-25:**
  - A theory put as a question scored 0.45, under the 0.8 needed for the host to step in
  - A character sometimes answers an English question in Tamil
  - The case writer needs the story's own names, and a character for each side of the mystery

- Three characters with their own voices, and switching between them by name
- Names matched by spelling after they are heard. Sending them to Sarvam as `keyterms` was tried and dropped, see LEARNINGS
- Clues that unlock with the right question
- Tests that try to trick the ending out of them

## A page for visitors 🚧

- Built and tested with stand-ins: the landing page, playing 1210 from the browser, and the on/off switch
- **Done when:**
  - [x] a full game works in the browser with the real voices, on a computer and on a phone
  - [ ] the voices don't interrupt themselves through a laptop's speakers
  - [ ] the demo video is on the page
  - [ ] it installs on an Android phone and an iPhone, and a call works from there
- A fluent speaker checks the page's Tamil and Hindi: the title and the names on the boxes

## 4. The call home 🚧

- Built and tested with stand-ins: the finish. The host sends the player to the storyteller once every clue is found
- Built and tested with stand-ins: ringing the storyteller, if they agreed to it, and connecting the two
- **Done when,** on a real call:
  - [ ] a player finds every clue and hears the ending of 1210
  - [ ] a storyteller's phone rings, a key press connects them, and both can hear each other
  - [ ] a call nobody answers comes back to the player with a kind word
- A fluent speaker of each of the nine languages checks `lines.py`, `example/words.json` and `example/ending.json`
- Try it with real callers
- [Demo video](https://youtu.be/LECl0-bhHiM): done

## Later 💡

- Ring the number, hang up, and get called back, so relatives don't pay for an international call
- A character who calls back with a tip
- A ready-made fictional case that anyone can play
- Faster replies

## Changelog

- **2026-12-31:** One script now updates the app on the Raspberry Pi: `deploy/update.py` tests, backs up, restarts, checks, and goes back
  by itself if the app doesn't come up. Tried on a practice copy on the Pi, with crashes made on purpose. Not used on the live app yet.
- **2026-12-31:** The page can be installed as an app. Opened with no connection, it says so in the language picked last. Checked in Chrome
  on a computer with stand-in voices. Still to try: installing it on a real Android phone and an iPhone, and a call from the installed app.
- **2026-12-29:** The demo video is finished and linked from the README. It isn't on the page yet.
- **2026-12-29:** Settled what the hackathon entry is: the browser demo. Family cases by phone come after it. The README now separates what
  works, what is built but unproven on a real phone, and what comes next.
- **2026-12-29:** The question to ask your own grandparent is live. An AI voice played a full English game on the live page up to it, and Job
  tried the new ending and saw it open WhatsApp. Still to try: the new end screen live in the other nine languages, and a fluent speaker's check.
- **2026-12-28:** A solved case ends with a question to ask your own grandparent, and a button to send it on WhatsApp, in ten languages.
  Tried with a made-up call. The translations are unchecked, and it hasn't been sent through WhatsApp from a real phone yet.
- **2026-12-28:** The end screen appears as soon as the goodbye has been said. Tried with stand-in voices only.
- **2026-12-28:** Voices on the page start a sixth of a second later, and pause mid-sentence far less on an uneven connection. Tried with
  stand-in voices and made-up delays only.
- **2026-12-28:** In a call, the tiffin stays between the captions and the clues at every width, and found clues are never cut mid-line on a phone.
- **2026-12-28:** The page speaks ten languages, and its picker sets the game's language too. A button leads from the first screen to the case.
  The clue list starts with whom to ask. On phones the train runs down the page. AI is explained in a questions section, with one notice
  beside the Start button. The translations are AI-written, and no fluent speaker has checked them. Calls tried with stand-in voices only.
- **2026-12-28:** Players are told about AI once, before they speak, and not again during the story. The opening now says that Kamala is
  their grandma. Characters keep hold of what they have told, and offer more in their own person. The new lines are AI-written and unchecked.
- **2026-12-27:** After a new player's first try: the page says when it's their turn to speak, and retries by itself if the
  connection drops at the start. Tried with stand-in voices only.
- **2026-12-27:** Someone outside the build finished a game, on the third try. Then fixed what slowed them down: a shorter opening, tips only
  from the host, room to finish a guess, and no answer to passing remarks. The new openings are AI-written, and no fluent speaker has checked them.
- **2026-12-27:** After a person played by voice: ten languages, no Tamil words outside Tamil, a boy's voice for Selvam, plainer talk, and
  noises no longer call Meenakshi. An AI voice played a game out loud in each language, and every one can reach the ending.
- **2026-12-27:** Reworked the page after a full play: names in the player's language, a train that shows the four family calls,
  its own scrollbars, plainer words, and an up-to-date list of what does the work. The names are AI-written and unchecked by fluent speakers.
- **2026-12-27:** The new ending is live. After the fixes, four of five games played out loud reached the ending, one of them in Tamil,
  and so did an English game on the live site. The player was an AI voice, so a person still has to try it.
- **2026-12-26:** Played seven whole calls out loud with an AI voice as the player. One English game reached the ending. Fixed what stopped
  the others: names lost in speech, a clue that was hard to open, and a badly translated one. A silent game now ends with a goodbye.
- **2026-12-26:** Added the call home. A player who finds every clue can be connected to the storyteller, if they agreed to it.
- **2026-12-26:** Gave the game a finish. Finding every clue brings the host in, then the ending, told by an AI stand-in in
  the made-up case. Stuck players get pointed the right way. Not tried with the real voices yet.
- **2026-12-26:** Tuned the characters after two full browser games: they keep to their facts, repeat themselves
  less, always tell a clue that has opened, and hear their names in Tamil and Hindi script. The host gives hints.
- **2026-12-26:** Added a landing page, playing the fictional case from the browser, and a switch that closes every line.
- **2026-12-26:** The app now runs on an always-on Raspberry Pi 5. All tests pass on it, and a real call worked.
- **2026-12-26:** Added a service file for running off the laptop. Callers' words no longer go to the server log.
- **2026-12-26:** Case codes worked on a real call, both spoken and keyed in.
- **2026-12-25:** Ring the number and give a case code, by voice or keypad, to play.
- **2026-12-25:** First real play, typed and by phone. Fixed two faults it showed: asking for another
  character didn't switch, and the storyteller had been made a character.
- **2026-12-25:** Added the characters: their own voices, clues that open with the right question, and a
  check on every line. Added a fictional example case, and playing by typing.
- **2026-12-25:** First real case made and approved by phone. Replies are now told which language to use.
- **2026-12-25:** Added the story call, case writing and the approval call. Not tried on a real call yet.
- **2026-12-25:** Second real call, in Tamil and English. Reply language now follows the caller's latest
  message and covers every language the voice speaks. Detected languages are saved with the record.
- **2026-12-25:** First real call: a short chat in English, with the app ringing the phone.
- **2026-12-25:** First version of the call. Added the standard docs. Moved the app to port 8026.
