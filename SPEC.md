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

## Languages (built, tried in English and Tamil)

- The caller's language is detected for each utterance. Mixed speech is written as spoken, with
  Tamil in Tamil script and English in Latin script.
- The AI is told to reply in the language just used, or a natural mix, in any of the 11 languages
  the voice speaks. A sudden, senseless change of language is treated as a mishearing.
- The voice's language is set per sentence from its script. Any Indian script beats English, so a
  Tamil sentence with English words is spoken as Tamil.
- **Planned:** one borrowed word or a one-word answer doesn't switch the conversation. If the voice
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

## Making a case (built, not tried with the real models)

- After a story call, the transcript becomes a title, a question, a scene, three characters and their clues.
- Each clue is marked as told or invented, and every invented detail is listed.
- Prism compares the case with the ending. If the case leaks it, the case is rewritten once. If it still
  leaks, it can't be approved.

## The approval call (built, not tried on a real call)

- The host reads the case to the storyteller in the language they mostly spoke, says the main invented
  details, and asks if the family may play it. The text is written without sight of the ending.
- Only a clear yes marks the case approved. Anything else leaves it closed.
- **Planned:** the storyteller can ask for a change on the call.

## The play call (planned)

1. The caller gives a case code.
2. A narrator sets the scene and names three characters, each with their own voice.
3. The caller questions one character at a time and says a name to switch.
4. The right question unlocks a clue. Characters say "I don't remember" rather than invent facts.
5. When the caller offers a theory, nobody confirms or denies it. The host sends them to the
   storyteller.

## Keeping the ending secret (partly built)

- **Built:** the ending is stored apart from the case. Characters must never be given it.
- It has two parts: the *answer*, which a clever child may work out, and the *heart*, which no clue
  points to. Even a right guess leaves a reason to call.
- Clues still held back stay out of a character's prompt until they are unlocked.
- A separate check scores each reply against the ending and swaps a risky one for a safe line. It
  is a backstop: the points above must hold without it.

## Not included

Accounts, a web or mobile app, and saving call audio without consent.
