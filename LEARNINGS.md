# Learnings

Decisions with their reasons, and surprises worth not repeating.

## Decisions

- **Twilio Media Streams over Conversation Relay:** Relay's listed speech-to-text providers don't
  include Sarvam, and Indian languages are the point.
- **Sarvam decides when a turn ends,** using its own voice detection. Its Pipecat guide warns that
  a second detector making the same decision causes delays and false turns.
- **A 700 ms pause ends a turn,** down from Sarvam's default of 1000. Lower is quicker, but cuts
  off people who speak slowly. This is a starting guess and needs a real call.
- **The voice's language comes from the script of the reply,** not from the caller's detected
  language. Sarvam wants the code to match the text it is about to speak.
- **A one-time pass guards the audio stream.** Twilio signs the `/voice` request, so the pass
  ties each stream to a call Twilio vouched for.
- **The opening can't be interrupted,** so nobody misses that this is an AI keeping a record.

- **Sarvam Prism decides what counts as a yes,** not the host AI. It returns only a score, so the threshold
  is ours, and it can't be talked round. The 0.8 threshold is a guess: `check.py` prints scores for a few
  English and Tamil answers. Sarvam says Indian-language answers get high scores less often.
- **Prism also does the leak check,** because it can compare a case with the ending but can't repeat it.
- **The read-back is written from the public half of the case,** so it can't let the ending slip.
- **A story call waits 1800 ms before replying,** against 700 for a chat. Also a guess.

- **Prism directs the game.** One request before each reply decides who is being spoken to, whether a
  clue opens and whether this is a theory. The characters' AI never makes those choices.
- **Each character gets only their own part of the conversation,** so they can't repeat another's clue.
- **A clue is always spoken as the case has it.** Characters used to put it in their own words, with a check that they had.
  Over nine typed games with the real models they dodged it, denied it while telling it, or added things that weren't true,
  and the check let several through. The case's wording is plainer and always right.
- **Replies are cut to two sentences.** Asked for "one or two short sentences", characters still recited all their memories,
  and most of their contradictions came after the second sentence.
- **Case notes are in the first person.** With "He carried the tiffin", characters talked about themselves as
  someone else, or gave their own actions to another person.
- **A character sees only its last few lines.** With the whole conversation, it copied its old replies.
- **A line that can't be checked isn't spoken.** That costs a dull answer now and then, not a spoiler.

- **The player guesses before the ending, and nobody marks the guess.** Hearing the truth right after committing to an
  idea is the payoff. Judging it would let the host give the ending away.
- **Lines in different voices wait for silence between them.** We don't know if Sarvam finishes a sentence in the old
  voice when the voice changes halfway through, so the finish never asks it to.
- **A made-up case gets a stand-in for the storyteller, and says so.** Without one, a visitor who wins has nobody to ring.
  Its words sit in their own file, which is read only after the last clue.

- **The storyteller presses a key before being connected.** Otherwise a voicemail counts as an answer, and the player would be
  talking to a machine.
- **The call home leaves our app entirely.** Twilio connects the two phones, so the family's own talk never reaches the AI.

- **Keypad and voice both work for the code,** because digits are easy to mishear on a phone line. Keys
  arrive inside Twilio's audio stream, so no extra Twilio step is needed.

- **Browser calls go straight to our server, not through Twilio.** That costs nothing on Twilio, needs no extra keys,
  and gives Sarvam 16 kHz sound instead of the phone's 8.
- **The lines start closed, and a broken switch counts as closed,** because a mistake there costs a call, while the
  other way costs money.
- **While closed, an incoming call is rejected, not answered with a message.** Twilio charges for a message.
- **The page's look comes from the case:** station boards in India are yellow, with each name in three scripts, and
  steel tiffin boxes carry their owner's name pricked in dots. Each suspect is a box. The storyteller's won't open.
  The names began in Tamil only. A player pointed out that few people could read them, so they now follow the player's language.
- **Anek for type,** because one family covers Latin, Tamil and Devanagari, and its licence allows it in a public repo.

- **One script does every update, and Git is how code goes back.** Updates were done by hand, each leaving a dated copy of the private
  files behind, and nobody could tell which copies mattered. The script keeps three backups and deletes its own test folder.
- **The example case goes back from a backup, not from Git.** Its working files sit in `cases/`, which Git ignores, but they must match
  the code. Only that one case is put back, so a family's case made since is never lost.
- **Backups leave out `calls/`.** An update never touches it, and a copy would outlive a record that someone had deleted.

## Surprises

- **A new player didn't know when to speak.** They heard the whole opening, and the call ended with nothing heard from them.
- **Sarvam also drops the comma after a name in Tamil,** so Meenakshi was called and Murugan answered. A sentence that starts with a bare
  name in an Indian script now counts as calling them, because someone only being talked about usually has an ending on their name.
- **A model may read its own stage directions aloud.** Asked if he was hiding something, the boy said no, he just talks fast.
- **Naming a character for Sarvam to listen for can put the name in a player's mouth.** With the names sent as `keyterms`, a small noise
  came back as "Meenakshi Akka", and she kept taking over. In a test of 72 murmurs the list caused 8 false names, and none without it,
  while real names in English, Tamil and Hindi were heard 72 times out of 72 either way. So the list is gone. A turn also starts only once there is a word in it, her name lost its
  second half, and a lone name of whoever is already talking is ignored.
- **A "kids" voice may be a man reading to kids.** The boy's voice measured 117 Hz, and a boy of 10 is about 230 to 320. Voices for
  children are now picked by measured pitch.
- **Teasing reads as hedging.** Characters were told to hint that they were hiding something. Players found it tiresome.

- **Speech loses the comma after a name.** "Selvam, who gave you the sweet?" came back as "Selvam Who GAVE You The Sweet?", so the
  wrong person answered. A name followed straight away by a question now counts as calling them.
- **Spoken questions score lower than typed ones.** "Where did you get the sweet?" got 0.27 out loud, under the bar of 0.3. The bar
  is now 0.25, and 0.12 once the host has handed over the question.
- **Machine translation spoiled a clue.** In Tamil, the father himself seemed to say the repair shop was shut. The example case now has
  its own Tamil and Hindi clues. They are AI-written, and no fluent speaker has checked them.
- **A clue doesn't need the language model.** It was asked for a reply that was then thrown away. Clues and tips now skip it.

- **A character's own notes made her dodge her clue.** "Some things are not yours to tell" was meant as flavour, and she used it
  to refuse the right question.
- **Prism rarely takes a plain theory for one.** "I think he went to a college to enrol her" scored 0.38 and 0.51, below some
  ordinary questions. The words "I think" and "my guess" now count as well.
- **The same question can score very differently.** "Where was her father going?" got 0.53 for its clue in one game and 0.24 in
  the next, with only the character's last words changed. So a question that finds nothing lowers the bar for the next one.
- **Players were getting stuck at five clues out of six.** Nothing told them who still knew something, and finding all six
  did nothing at all.
- **A clue counted as found even if the player talked over it before it was said.** It now waits until it has been told.
- **Asking Prism about clues already found hid the new ones.** With them included, a direct question scored about 0.2
  for its clue instead of 0.5 to 0.75. It is now asked only about clues still waiting.
- **Naming the storyteller to the characters made them invent things about her.** One credited her with something
  their own father did, right after being told the correct fact. They no longer hear her name.
- **An instruction beside the player's words works better than one in the system prompt.** Told there to share a
  clue, characters often still said they didn't remember.
- **The server log broke our own promise.** Pipecat's debug log prints every word a caller says, so on a
  story call it held words from before they agreed. It is now off unless you ask for it.
- **Prism kept callers with the character they wanted to leave.** "I want to talk to Joe", said to the
  professor, scored 0.93 for the professor. Plain requests are now matched by name, before Prism's view.
- **Told to follow the caller's language, the AI still answered Hindi in Tamil.** Sarvam had heard the
  Hindi correctly, with full confidence. Each request now ends with a note naming the language.
- **The leak check earned its place on the first real case:** the first draft scored 0.84 for stating the
  answer. The rewrite scored 0.31.
- **Pipecat's delay timer stayed silent.** It needs voice-detection frames, and Pipecat switches
  its built-in detector off when Sarvam decides the turns. A separate `VADProcessor` now supplies
  the frames and does nothing else. Without it, no delays are recorded and nothing warns you.
- **Pipecat refuses Sarvam voice models it doesn't list.** Changing the model name in the settings
  isn't enough to try a new one.
- **The stand-ins answer faster than people do.** With a 100 ms pause, replies began before the
  delay timer had noticed the caller stop. Use a realistic pause when measuring delays.

- **Names are the weak spot on phone audio.** On the first real call, ordinary sentences came through
  correctly, but one name was misheard and "Taylor Swift" arrived as "Tailor Swift". The AI asked again
  and recovered. Character names matter here, so names were sent as `keyterms`. Later dropped, see above.
- **The language model is quick:** one reply on that call began 0.26 seconds after it was asked.
- **An English title in a Tamil chat came back as Marathi words** on the second real call: "Doomsday"
  turned into a Marathi phrase, so the words were wrong, not only the language. Titles and names are
  what `keyterms` are for, so each case should send Sarvam its character and place names. Each line's
  detected language and confidence are now saved, to see whether low confidence predicts this.
- **The AI refused Hindi, in Tamil, when asked in English.** Our own prompt named only English and
  Tamil. The prompt now lists all the languages the voice speaks.
- **Delays over 14 real turns:** 1.24 seconds in the middle, 1.11 to 1.61 overall. The 0.7 second
  pause that ends a turn is more than half of that, so it is the first thing to tune.

- **A suggested question sounds like a question.** Stuck players used to get one from the character ("What was inside the
  carrier?"), and the first outside player answered it. Only the host gives tips now, and says that they are tips.
- **People test the opening before they test the game.** It took 55 seconds, and nothing said during it is heard. It is now about a third shorter.
- **Sarvam can write a short first Tamil, Hindi or Telugu question in English letters.** Taken for English, it got an English
  answer. English letters now change the language only if the sentence has a plainly English word in it.
- **Half a remark looks like a question.** "Okay, that" cut a character off before "is good" arrived, so the game now waits for the rest.
- **"Only if" gets ignored.** A note saying "only if they ask whether you know more" went with every question, and characters
  dodged ordinary questions with it. Prism now judges whether they asked that, and the note goes only then.
- **Saying "AI" again and again breaks the spell.** Players are told once, where they can't miss it, and then left in the story.
- **A guess has pauses in it.** The first pause used to end it, mid-sentence.

- **A handsome first screen can hide the rest.** A new player never scrolled, so never saw the case or the suspects. It now has a button that leads there.
- **The train fell apart on phones,** because its coaches wrapped like a paragraph. There it is now seen from above, running down the page.
- **Voices paused mid-sentence even on a good connection.** The page held only 0.08 seconds of sound in reserve. It now holds 0.25, and
  0.5 after running dry inside a line, because one longer pause is easier to follow than several short ones.
- **The end screen came 12 seconds late.** The page waited for its connection to close, which happens only after each of ours to Sarvam has,
  and then asked whether the lines were open. The app now says the call is over, and the page asks about the lines afterwards.
- **A fix to the page didn't reach people who had already opened it.** Cloudflare replaced our "check every time"
  with "keep for four hours". The page's files now sit under a name that changes whenever they do.

- **"Whose story will you ask for next?" gave players nothing to do.** The solved screen now hands them one question, already written
  out for WhatsApp. It has no link to the game in it, so that it reads as a message from family and not as an advert.

- **An installed copy could bring the old-files problem back.** So its service worker keeps nothing but an offline page, and is itself fetched from the
  address that changes with every edit. It lives in `/web/` with a header that lets it look after `/`, so the tunnel needs no new route.
- **iPhones may ask for the microphone again each time an installed page is opened.** WebKit's bug 215884 has reports of it up to iOS 18.5. We haven't tried it.

- **Most of the test suite's time is waiting.** Run one after another on the Pi, the tests took 230 seconds. Three files at a time took 87.

## Still unknown

- Whether Prism scores a spoken Tamil yes above 0.8. Typed ones pass: "சரிம்மா, பண்ணிக்கோ" got 0.91 and
  "ஆமா" got 0.94, a refusal got 0.96 for no, and a question back got neither.
- Whether Sarvam 105B follows a JSON schema. Its docs don't say, so we also ask in words, check the
  result and try up to three times.
- How well cases turn out. One has been written so far, and its storyteller approved it.
- How much delay the two Prism checks add to each reply.
- How the characters' voices sound. They were picked from labels, and several are built for other
  languages. Sarvam advises listening before using a voice across languages.
- Whether the thresholds for opening a clue (0.4) and spotting a theory (0.8) are right.
- Whether Sarvam accepts a change of voice language partway through a reply. We send one when a
  reply switches language, and its docs don't say.
- How often detection gets Tamil and English in one sentence wrong. We have two calls so far.
- How older voices come through on phone audio.
