# Spec

**Goal:** give families a reason to call. A grandparent tells a true story on a phone call, it
becomes a mystery, and a grandchild has to ring the grandparent to learn how it ends.

Each part is marked **built** or **planned**. Built parts have passed the tests here. Real calls
have worked in English and Tamil. The roadmap lists what still needs trying on a real call.

## A phone call (built)

- A person rings the number, or the app rings them.
- The AI speaks first. It says it is an AI and that it keeps a written record. The caller can't
  interrupt that opening.
- The caller speaks, and the AI replies in one or two short sentences.
- If the caller talks over the AI, it stops and answers what they said.
- A turn ends after 700 ms of quiet.
- A call ends after 10 minutes, or after 90 seconds with nobody speaking.

## Languages (built; a person has played in English, and the new seven are untried)

- The example case can be played in ten: English, Tamil, Hindi, Bengali, Telugu, Kannada, Malayalam, Gujarati, Punjabi and Odia.
  Its opening, clues, tips and ending are written out in each. Marathi is left out because it shares Hindi's script, which is how
  the game tells languages apart. A real family's case is translated when it is played.
- Nobody hears a word from a language they didn't choose. The storyteller is "Grandma" in English, and each language's own word elsewhere.
- Permission is asked in English, Tamil or Hindi only.

- The caller's language is detected for each utterance. Mixed speech is written as spoken, with
  Tamil in Tamil script and English in Latin script.
- Each request to the AI names the language to reply in, worked out from the script of the caller's
  words. Fewer than three words don't change it, nor does a borrowed word or two.
- The AI can reply in any of the 11 languages the voice speaks. A sudden, senseless change of language is treated as a mishearing.
- The voice's language is set per sentence from its script. Any Indian script beats English, so a
  Tamil sentence with English words is spoken as Tamil.
- **Planned:** if the voice
  can't speak a caller's language, the host says so and offers English or Tamil.

## Security and privacy (built)

- Requests Twilio didn't sign are refused. A stream needs a one-time pass from a signed call, and
  the pass expires after 60 seconds.
- The server listens on this computer only. A tunnel makes it public.
- The words, detected languages and reply delays go to `calls/`, which Git ignores. The app doesn't save call audio.

## The story call (built, not tried on a real call)

1. The host says it is an AI and asks to save the caller's words. Until there is a clear yes, nothing
   is written to disk and the caller doesn't reach the AI that holds the conversation.
2. The host asks for one story, then about the people, the place, what felt strange and how it ended.
3. The host asks which part only the storyteller should tell. That becomes the heart of the ending.
4. A turn ends after 1800 ms of quiet, so that people can stop to think. The call can last 20 minutes.

## A clear yes (built)

- Sarvam Prism scores each answer for yes and for no. A yes needs at least 0.8 for yes and under 0.5 for no.
- An unclear answer is asked again. After three, or if Prism can't be reached, it counts as a no.
- A no is final for that call: the host says goodbye and hangs up.

## Making a case (built, tried once with the real models)

- After a story call, the transcript becomes a title, a question, a scene, three characters and their clues.
- Each clue is marked as told or invented, and every invented detail is listed.
- Prism compares the case with the ending. If the case leaks it, the case is rewritten once. If it still
  leaks, it can't be approved.

## The approval call (built, tried once on a real call)

- The host reads the case to the storyteller in the language they mostly spoke, says the main invented
  details, and asks if the family may play it. The text is written without sight of the ending.
- Only a clear yes marks the case approved. Anything else leaves it closed.
- After a yes, the host asks a second question: may it ring this number when someone finds every clue? A no leaves the
  case open and saves no number.
- **Planned:** the storyteller can ask for a change on the call.

## The play call (built, not tried on a real call)

1. Whoever rings the number is asked for a four-digit code, spoken or keyed in. Digits may come over
   several turns, in English, Tamil or Hindi. Saying it in Tamil or Hindi gets the scene in that language.
   After three misses the host says goodbye. The app can also ring a player straight into a case.
   Only an approved case can be played, and an unapproved one sounds the same as a wrong code.
2. The host sets the scene and names three characters. Each has their own voice.
3. The caller questions one character at a time and says a name to switch. A name said plainly is matched
   by spelling, allowing for mishearing and for Tamil or Hindi script. Prism decides the rest. Calling two
   names in a row means the second. Asking for the storyteller brings the host.
4. The right question, put to the right character, opens a clue. Characters say they don't remember
   rather than invent facts. The clue is spoken in the
   case's own words, one clue at a time, so a clue marked as found has always been said, and said right.
5. When the caller offers a theory or asks for the ending, the host answers. The host never says if a
   theory is right, and sends them to the storyteller. Asked for a clue, the host suggests who to ask about what.
6. A character remembers only their own part of the conversation. Characters talk plainly: they don't hint at secrets or tease.
   A sound with no words in it, or a lone name of whoever is already talking, gets no answer and interrupts nobody.
   Neither does a passing remark such as "okay, that is good".
7. A player who asks the wrong person is told who to ask. After a question that finds nothing, clues open more
   easily until one is found. After two, the host gives them a question to ask, and that clue then opens more easily still. A clue's own question, as the host and the
   page offer it, always opens it when put to the right person. Asking anyone for a clue brings the host.

## The finish (tried out loud in English with an AI player; not by a person or by phone)

1. A clue counts as found once it has been told, so talking over it means asking again.
2. When the last clue has been told, the host says so and asks what the player thinks happened. The host never says
   if they are right. After 12 seconds of silence it carries on without a guess,
   and a guess is over after about 3 seconds of quiet.
3. In a real family's case, the host then offers the call home, below, or if it can't, tells the player to ring the
   storyteller, and hangs up. The app never tells a real ending.
4. A made-up case has nobody to ring, so an AI plays the storyteller, and the host puts the player
   through. The hello has already said that every voice is AI, so it isn't said again here. The stand-in tells the ending, from a recording if there is one.
5. After 20 minutes, or a minute in which nobody talks, the host says how many clues were found and who to talk to next time. A finish that has begun
   gets up to 3 more minutes.
6. The web page shows who still knows something, and has its own closing words for a full, partial or empty game.

## The call home (built, not tried on a real call)

1. It is offered only on a phone call, and only if the storyteller agreed to be rung. The host asks the player, and says to
   check it's a good time for them. Anything but a clear yes rings nobody.
2. Twilio takes the player's call away from the AI and rings the storyteller for 30 seconds.
3. The storyteller hears who is calling and why, and presses any key to be connected. Without a key, as with a voicemail, the
   call ends and the player is told to try later.
4. The app doesn't hear or record the two of them. Their call can last an hour.
5. Closing the lines stops a call home that hasn't been answered, but doesn't cut off two people who are talking.

## Playing from the web page (built, one scripted exchange tried live with the real voices)

- The page at `/` explains the idea and plays one case, the fictional 1210. No other case can be reached from it.
- The page says beside the button that starts a call that the voices are AI and that a written record is kept. The host doesn't repeat it
  there. On a phone call nobody has seen the page, so the host says it, once, in the hello.
- That notice is there in every language, visible without scrolling or opening anything, and a test fails if it goes missing.
  The rest about AI is in the page's questions section, not in the story.
- The first screen has a button to the case below it, and each suspect has one to the next.
- The story, the suspects and the call are written in every language, from `web/words.json`. The sections after them are in English.
- Until the first clue is found, the clue list shows whom to ask, and what. On a phone in a call it then shows the newest clue,
  and its heading opens the rest.
- The end screen appears as soon as the last words have been heard, whatever is still closing down.
- A player who heard the ending gets one question to ask an older relative of their own, and a button that opens WhatsApp with it written out.
  They pick who gets it and can change the words first. The page sends nothing itself, and never learns whom they chose.
- A visitor picks a language, on the first screen or before a call, from those `/lines` lists. The names on the tiffin, the captions and the clues follow it,
  from `web/names.json`. After that the game is the same as on the phone.
- The page says the host is still talking, then says plainly when it's the player's turn: after about a second of quiet.
- A connection that drops while a call is starting is tried twice more before the page gives up. Each try asks for a new pass.
- A long caption scrolls by itself, until the reader scrolls it. It stays still for people who ask for less motion.
- The page shows who is speaking, their words, the visitor's words and the clues found. A line reaches the page
  only after the check against the ending.
- Only our own page can ask for a call, and each pass works once. At most 5 browser calls run at a time.
- The page can be installed as an app. It opens in its own window at the same page, and plays only with a connection. Without one it shows a page
  that says so, in the language picked last, and goes back to the game by itself once the connection returns.
- The service worker keeps only that offline page. It never answers for the game's own files, so an installed copy can't get stuck on an old version.
- The browser's offer to install becomes a button at the foot of the page, so that it can't appear during a call.

## The switch (built)

- One switch covers calls in, calls out and browser calls. It starts closed, and an unreadable state counts as closed.
- Closing it stops new calls before Sarvam is used, and ends calls in progress within a few seconds.
- An incoming phone call is rejected with a busy tone rather than answered.
- It is changed with `switch.py`, or at `/switch` with a password. Without a password of 12 characters or more,
  that page doesn't exist.

## Keeping the ending secret (built)

- The ending is stored apart from the case, and no character or host is ever given it.
- It has two parts: the *answer*, which a clever child may work out, and the *heart*, which no clue
  points to. Even a right guess leaves a reason to call.
- Clues still held back stay out of a character's prompt until they are opened. The character knows
  only that there is more to ask.
- Prism compares every improvised reply with the ending before it is spoken. Clues and fixed lines were checked when the case
  was made. A line that would spoil it, or that
  can't be checked within 2.5 seconds, is swapped for a safe one. This is a backstop: the points above
  must hold without it.

## Not included

Accounts, an app in the app stores, telling a story from the web page, and saving call audio without consent.
