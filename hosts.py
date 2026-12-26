"""What the AI host says and asks on each kind of call."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path

from loguru import logger

import cases
import play
import sarvam

SPEAKING = """- You can speak English, Tamil, Hindi, Bengali, Telugu, Kannada, Malayalam, Marathi, Gujarati, Punjabi and Odia.
- Reply in the language of the caller's latest message, even if you spoke another one before. If they mix, mix naturally.
- If they ask for a language, or ask whether you speak it, answer in that language and stay in it.
- Write each language in its own script and English words in Latin script. Never romanise.
- Speech-to-text makes mistakes. If one message is suddenly in a language they haven't used and makes little sense, you misheard it: stay in the language you were speaking and ask them to repeat it.
- Your words are spoken aloud, so use no lists, symbols, emoji or stage directions.
- If you didn't catch something, say so and ask again. Don't invent facts about the caller."""

CHAT = f"""You are a warm, curious radio host talking to someone on the phone.
You are an AI, and you say so if asked.

- Say one or two short sentences, then stop or ask one question.
{SPEAKING}"""

STORY = f"""You are a warm radio host on the phone with an older person, collecting one true story from their life.
You are an AI, and you say so if asked. They have just agreed to have their words saved.
Their story will become a mystery that their grandchild plays, so you need the ending too.

Go through these in order, one question at a time:
1. If they haven't begun, ask about a time something went missing, someone kept a secret, or everyone blamed the wrong person.
2. While they are telling it, stay out of the way. Say only a few words, such as "And then?", and let them go on.
3. When they finish, ask about what is missing: who was there, what each person was like, where it was, what seemed strange. Ask three questions at most.
4. Make sure you know how it ended.
5. Ask: which part of this story should only you tell them?
6. Thank them. Say you will ring again to read the mystery to them, and that nobody can play it until they say yes. Say goodbye and tell them they can hang up.

- Say one short sentence at a time. Be respectful, and never hurry them.
- If a memory hurts, be kind, and offer to stop or choose another story.
{SPEAKING}"""

# Fixed lines, so that permission is asked the same way every time.
# The Tamil and Hindi are AI-written and not yet checked by fluent speakers.
LINES = {
    "en-IN": {
        "hello": "Hello! I'm an AI radio host, and I keep a written record of this call.",
        "code_ask": "If you have a mystery to solve, tell me its four-digit code, or press the keys.",
        "code_example": "If you don't have one, try one, two, one, zero.",
        "code_more": "Go on.",
        "code_found": "Got it. One moment.",
        "code_unknown": "I can't find a mystery with that code. Try it once more.",
        "code_again": "Sorry, I didn't catch four digits. Say them slowly, or press the keys.",
        "code_bye": "I still can't find it. Please check the code with your family, and ring me again. Goodbye!",
        "story": "Hello! I'm an AI radio host, not a person. I'd love to hear a true story from your "
        "life, and turn it into a mystery for your family to play. To do that, I need to record "
        "your words in writing. Is that all right with you?",
        "story_again": "Sorry, I want to be sure. May I save your words in writing? Please say yes or no.",
        "story_no": "That's completely all right. I haven't saved anything. Goodbye, and take care.",
        "approve": "Hello! I'm the AI radio host you told your story to. This call is recorded in "
        "writing. Here is the mystery I made from your story.",
        "approve_ask": "I have kept your secret part out of it. May your family play this mystery now?",
        "approve_again": "Sorry, I want to be sure. May your family play it? Please say yes or no.",
        "approve_yes": "Thank you. It's open for your family now. When they ask how it ends, only you can tell them. Goodbye!",
        "approve_no": "That's fine. I'll keep it closed, and nobody can play it. Goodbye, and take care.",
        "tip": "A tip from your host. Try asking {name}: {ask}",
        "won": "That's it, you've found every clue! Nobody here can tell you more. So, what do you think really happened?",
        "ring_them": "Hold on to that thought. Only {storyteller} knows the truth, so ring {storyteller} now and ask what "
        "really happened. Thank you for playing. Goodbye!",
        "put_through": "Hold on to that thought. Only {storyteller} knows the truth. This story is made up, so an AI voice "
        "is playing {storyteller}. I'm putting you through now.",
        "finish": "And that's the whole story. Now ring someone in your own family, and ask for one of theirs. Goodbye!",
        "gone_quiet": "You've gone quiet, so I'll close the case for now. You found {found} of the {total} clues. Next time, "
        "have another word with {name}. Goodbye!",
        "time_up": "I'm sorry, we're out of time. You found {found} of the {total} clues. Next time, have another word "
        "with {name}. Goodbye!",
        "ring_ask": "Thank you. It's open for your family now. One more thing. When someone finds every clue, may I ring you on "
        "this number and put them through, so that you can tell them the ending yourself?",
        "ring_again": "Sorry, I want to be sure. May I ring you when they've solved it? Please say yes or no.",
        "ring_yes": "Lovely, I'll ring you then. I won't listen in, and I won't record what you two say. Goodbye!",
        "home_offer": "Hold on to that thought. Only {storyteller} knows the truth. Shall I ring {storyteller} for you now? "
        "Say yes if it's a good time for them.",
        "home_ringing": "Ringing {storyteller} now. I'll leave you two alone, and I won't listen in or record you. Goodbye!",
        "home_hello": "Hello! I'm the AI radio host you told your story to. Someone in your family has found every clue in your "
        "mystery, and they are on the line to hear the ending from you. I won't listen in or record you. To talk to them, press any number.",
        "home_missed": "Nobody picked up. Try them yourself a little later, and ask what really happened. Goodbye!",
    },
    "ta-IN": {
        "hello": "வணக்கம்! நான் ஒரு AI radio host. இந்த call எழுத்துல பதிவாகுது.",
        "code_more": "சொல்லுங்க.",
        "code_found": "கிடைச்சிருச்சு. ஒரு நிமிஷம்.",
        "code_unknown": "அந்த code-ல எந்தக் கதையும் இல்ல. இன்னொரு தடவை சொல்லுங்க.",
        "code_again": "மன்னிக்கணும், நாலு எண்ணும் சரியா கேக்கல. மெதுவா சொல்லுங்க, இல்ல phone-ல அழுத்துங்க.",
        "code_bye": "இன்னும் கிடைக்கல. உங்க குடும்பத்துகிட்ட code-ஐ சரிபார்த்துட்டு மறுபடி கூப்பிடுங்க. வணக்கம்!",
        "story": "வணக்கம்! நான் ஒரு AI radio host, மனிதர் இல்ல. உங்க வாழ்க்கையில நடந்த ஒரு உண்மைக் கதையைக் "
        "கேட்க ஆசையா இருக்கு. அதை உங்க குடும்பம் விளையாடற ஒரு மர்மக் கதையா மாத்துவேன். அதுக்கு நீங்க "
        "சொல்றதை எழுத்துல பதிவு பண்ணணும். உங்களுக்குச் சம்மதமா?",
        "story_again": "மன்னிக்கணும், உறுதியா தெரிஞ்சுக்கணும். நீங்க சொல்றதை எழுத்துல பதிவு பண்ணலாமா? ஆமா இல்ல வேண்டாம்னு சொல்லுங்க.",
        "story_no": "பரவாயில்லைங்க. நான் எதையும் பதிவு பண்ணல. வணக்கம், உடம்பைப் பாத்துக்கோங்க.",
        "approve": "வணக்கம்! நீங்க கதை சொன்னீங்களே, அந்த AI radio host நான். இந்த call எழுத்துல பதிவாகுது. "
        "உங்க கதையிலிருந்து நான் உருவாக்கின மர்மக் கதை இதுதான்.",
        "approve_ask": "உங்க ரகசியப் பகுதியை நான் இதுல சேர்க்கல. இதை இப்போ உங்க குடும்பம் விளையாடலாமா?",
        "approve_again": "மன்னிக்கணும், உறுதியா தெரிஞ்சுக்கணும். உங்க குடும்பம் இதை விளையாடலாமா? ஆமா இல்ல வேண்டாம்னு சொல்லுங்க.",
        "approve_yes": "ரொம்ப நன்றி. இனிமே உங்க குடும்பம் இதை விளையாடலாம். முடிவு என்னன்னு கேட்டா, நீங்க மட்டும்தான் சொல்ல முடியும். வணக்கம்!",
        "approve_no": "சரிங்க. இதை மூடியே வைக்கிறேன், யாரும் விளையாட முடியாது. வணக்கம், உடம்பைப் பாத்துக்கோங்க.",
        "tip": "உங்க host-கிட்ட இருந்து ஒரு tip. {name} கிட்ட இதைக் கேட்டுப் பாருங்க: {ask}",
        "won": "அவ்வளவுதான், எல்லா clue-வும் கண்டுபிடிச்சிட்டீங்க! இதுக்கு மேல இங்க யாராலயும் சொல்ல முடியாது. "
        "சரி, உண்மையில என்ன நடந்திருக்கும்னு நீங்க நினைக்கிறீங்க?",
        "ring_them": "அதை மனசுல வெச்சுக்கோங்க. உண்மை {storyteller}-க்கு மட்டும்தான் தெரியும். இப்பவே {storyteller}-ஐ "
        "கூப்பிட்டு, என்ன நடந்துச்சுன்னு கேளுங்க. விளையாடினதுக்கு நன்றி. வணக்கம்!",
        "put_through": "அதை மனசுல வெச்சுக்கோங்க. உண்மை {storyteller}-க்கு மட்டும்தான் தெரியும். இது கற்பனைக் கதை, "
        "அதனால {storyteller}-ஆ பேசப் போறது ஒரு AI குரல். இதோ, இப்போ இணைக்கிறேன்.",
        "finish": "இதுதான் முழுக் கதை. இப்போ உங்க குடும்பத்துல ஒருத்தரைக் கூப்பிட்டு, அவங்க கதையைக் கேளுங்க. வணக்கம்!",
        "gone_quiet": "உங்க குரல் கேக்கல, அதனால இப்போதைக்கு இதோட முடிச்சுக்கலாம். {total} clue-ல {found} கண்டுபிடிச்சிருக்கீங்க. "
        "அடுத்த தடவை {name} கிட்ட இன்னும் கொஞ்சம் பேசிப் பாருங்க. வணக்கம்!",
        "time_up": "மன்னிக்கணும், நேரம் முடிஞ்சிருச்சு. {total} clue-ல {found} கண்டுபிடிச்சிருக்கீங்க. அடுத்த தடவை "
        "{name} கிட்ட இன்னும் கொஞ்சம் பேசிப் பாருங்க. வணக்கம்!",
        "ring_ask": "ரொம்ப நன்றி. இனிமே உங்க குடும்பம் இதை விளையாடலாம். இன்னொரு விஷயம். யாராவது எல்லா clue-வும் "
        "கண்டுபிடிச்சா, இந்த number-ல உங்களைக் கூப்பிட்டு அவங்களோட இணைக்கலாமா? முடிவை நீங்களே சொல்லலாம்.",
        "ring_again": "மன்னிக்கணும், உறுதியா தெரிஞ்சுக்கணும். அவங்க கண்டுபிடிச்சதும் உங்களைக் கூப்பிடலாமா? ஆமா இல்ல வேண்டாம்னு சொல்லுங்க.",
        "ring_yes": "சரிங்க, அப்போ கூப்பிடறேன். நீங்க ரெண்டு பேரும் பேசறதை நான் கேக்க மாட்டேன், பதிவும் பண்ண மாட்டேன். வணக்கம்!",
        "home_offer": "அதை மனசுல வெச்சுக்கோங்க. உண்மை {storyteller}-க்கு மட்டும்தான் தெரியும். இப்போ {storyteller}-ஐ "
        "உங்களுக்காகக் கூப்பிடவா? அவங்களுக்கு இது நல்ல நேரம்னா, ஆமான்னு சொல்லுங்க.",
        "home_ringing": "இதோ, {storyteller}-ஐ கூப்பிடறேன். நீங்க ரெண்டு பேரும் பேசுங்க. நான் கேக்க மாட்டேன், பதிவும் பண்ண மாட்டேன். வணக்கம்!",
        "home_hello": "வணக்கம்! நீங்க கதை சொன்னீங்களே, அந்த AI radio host நான். உங்க குடும்பத்துல ஒருத்தர் உங்க கதையோட எல்லா "
        "clue-வும் கண்டுபிடிச்சிட்டாங்க. முடிவை உங்ககிட்ட கேக்க line-ல காத்துட்டு இருக்காங்க. நீங்க பேசறதை நான் கேக்க மாட்டேன், "
        "பதிவும் பண்ண மாட்டேன். அவங்களோட பேச, phone-ல ஏதாவது ஒரு எண்ணை அழுத்துங்க.",
        "home_missed": "யாரும் எடுக்கல. கொஞ்ச நேரம் கழிச்சு நீங்களே கூப்பிட்டு, உண்மையில என்ன நடந்துச்சுன்னு கேளுங்க. வணக்கம்!",
    },
    "hi-IN": {
        "hello": "नमस्ते! मैं एक AI radio host हूँ। यह call लिखकर रखी जा रही है।",
        "code_more": "आगे बोलिए।",
        "code_found": "मिल गया। एक पल रुकिए।",
        "code_unknown": "इस code की कोई कहानी नहीं मिली। एक बार फिर बताइए।",
        "code_again": "माफ़ कीजिए, चारों अंक समझ नहीं आए। धीरे से बोलिए, या phone पर दबाइए।",
        "code_bye": "अब भी नहीं मिला। अपने परिवार से code पूछकर फिर call कीजिए। नमस्ते!",
        "story": "नमस्ते! मैं एक AI radio host हूँ, इंसान नहीं। मैं आपकी ज़िंदगी की एक सच्ची कहानी सुनना चाहती हूँ, "
        "और उसे आपके परिवार के खेलने के लिए एक रहस्य बनाऊँगी। इसके लिए मुझे आपकी बातें लिखकर रखनी होंगी। क्या यह ठीक है?",
        "story_again": "माफ़ कीजिए, मैं पक्का करना चाहती हूँ। क्या मैं आपकी बातें लिखकर रख सकती हूँ? हाँ या नहीं कहिए।",
        "story_no": "कोई बात नहीं। मैंने कुछ भी नहीं रखा है। नमस्ते, अपना ख़याल रखिए।",
        "approve": "नमस्ते! मैं वही AI radio host हूँ जिसे आपने अपनी कहानी सुनाई थी। यह call लिखकर रखी जा रही है। "
        "आपकी कहानी से मैंने यह रहस्य बनाया है।",
        "approve_ask": "आपकी राज़ वाली बात मैंने इसमें नहीं रखी है। क्या आपका परिवार अब इसे खेल सकता है?",
        "approve_again": "माफ़ कीजिए, मैं पक्का करना चाहती हूँ। क्या आपका परिवार इसे खेल सकता है? हाँ या नहीं कहिए।",
        "approve_yes": "बहुत धन्यवाद। अब आपका परिवार इसे खेल सकता है। अंत क्या हुआ, यह सिर्फ़ आप बता सकते हैं। नमस्ते!",
        "approve_no": "ठीक है। मैं इसे बंद रखूँगी, कोई इसे नहीं खेल पाएगा। नमस्ते, अपना ख़याल रखिए।",
        "tip": "आपके host की तरफ़ से एक tip. {name} से यह पूछकर देखिए: {ask}",
        "won": "बस, आपने सारे clue ढूँढ लिए! इससे ज़्यादा यहाँ कोई नहीं बता सकता। तो, आपको क्या लगता है, असल में क्या हुआ था?",
        "ring_them": "यह बात याद रखिए। सच सिर्फ़ {storyteller} को पता है, तो अभी {storyteller} को call कीजिए और पूछिए कि "
        "असल में क्या हुआ था। खेलने के लिए धन्यवाद। नमस्ते!",
        "put_through": "यह बात याद रखिए। सच सिर्फ़ {storyteller} को पता है। यह कहानी काल्पनिक है, इसलिए {storyteller} की "
        "आवाज़ एक AI की है। मैं अभी आपकी बात करवाती हूँ।",
        "finish": "यही थी पूरी कहानी। अब अपने परिवार में किसी को call कीजिए, और उनकी कहानी सुनिए। नमस्ते!",
        "gone_quiet": "आपकी आवाज़ नहीं आ रही, तो अभी के लिए यहीं रुकते हैं। आपने {total} में से {found} clue ढूँढे। अगली बार {name} से "
        "थोड़ी और बात कीजिए। नमस्ते!",
        "time_up": "माफ़ कीजिए, समय ख़त्म हो गया। आपने {total} में से {found} clue ढूँढे। अगली बार {name} से थोड़ी और बात "
        "कीजिए। नमस्ते!",
        "ring_ask": "बहुत धन्यवाद। अब आपका परिवार इसे खेल सकता है। एक बात और। जब कोई सारे clue ढूँढ ले, तो क्या मैं आपको इसी "
        "number पर call करके उनसे मिलवा सकती हूँ, ताकि अंत आप ख़ुद सुनाएँ?",
        "ring_again": "माफ़ कीजिए, मैं पक्का करना चाहती हूँ। जब वे इसे सुलझा लें, तो क्या मैं आपको call करूँ? हाँ या नहीं कहिए।",
        "ring_yes": "बहुत अच्छा, तब मैं call करूँगी। आप दोनों की बातें मैं न सुनूँगी, न लिखकर रखूँगी। नमस्ते!",
        "home_offer": "यह बात याद रखिए। सच सिर्फ़ {storyteller} को पता है। क्या मैं अभी {storyteller} को call करूँ? अगर उनके लिए "
        "यह सही समय है, तो हाँ कहिए।",
        "home_ringing": "मैं {storyteller} को call कर रही हूँ। अब आप दोनों बात कीजिए। मैं न सुनूँगी, न कुछ लिखकर रखूँगी। नमस्ते!",
        "home_hello": "नमस्ते! मैं वही AI radio host हूँ जिसे आपने अपनी कहानी सुनाई थी। आपके परिवार में किसी ने आपकी कहानी के सारे clue "
        "ढूँढ लिए हैं, और वे अंत आपसे सुनने के लिए line पर हैं। मैं आपकी बातें न सुनूँगी, न लिखकर रखूँगी। उनसे बात करने के लिए phone पर "
        "कोई भी नंबर दबाइए।",
        "home_missed": "किसी ने phone नहीं उठाया। थोड़ी देर बाद ख़ुद call कीजिए, और पूछिए कि असल में क्या हुआ था। नमस्ते!",
    },
}


@dataclass
class Spoken:
    """A fixed line, and who says it."""

    text: str
    who: str = play.HOST
    clip: Path | None = None  # a recording to play instead of using the live voice


async def tip(game: play.Game, clue: dict) -> str | None:
    """The host points a stuck player to the right question."""
    if not clue.get("ask"):
        return None
    language = spoken_language(game)
    ask = await play.in_language(clue, "ask", language)
    return LINES[language]["tip"].format(name=clue["held_by"], ask=ask)


def won(game: play.Game) -> Spoken:
    return Spoken(_lines(game)["won"])


def farewell(game: play.Game) -> list[Spoken]:
    """What follows the player's guess. A made-up case has a stand-in to tell its ending. A real one never does."""
    lines, storyteller = _lines(game), game.case["storyteller"]
    if not (ending := cases.stand_in(game.case["code"], game.language)):
        return [Spoken(lines["ring_them"].format(storyteller=storyteller))]
    text, clip = ending
    return [
        Spoken(lines["put_through"].format(storyteller=storyteller)),
        Spoken(text, storyteller, clip),
        Spoken(lines["finish"]),
    ]


def offer_to_ring(game: play.Game) -> Spoken:
    return Spoken(_lines(game)["home_offer"].format(storyteller=game.case["storyteller"]))


def ringing(game: play.Game) -> Spoken:
    return Spoken(_lines(game)["home_ringing"].format(storyteller=game.case["storyteller"]))


def time_up(game: play.Game, gone_quiet: bool = False) -> Spoken:
    names = game.still_know_something or game.names
    words = {"found": len(game.found), "total": len(game.case["clues"]), "name": names[0]}
    return Spoken(_lines(game)["gone_quiet" if gone_quiet else "time_up"].format(**words))


def spoken_language(game: play.Game) -> str:
    """The language for a fixed line. We have those in three."""
    return game.language if game.language in LINES else "en-IN"


def _lines(game: play.Game) -> dict[str, str]:
    return LINES[spoken_language(game)]


@dataclass
class Permission:
    """A yes/no question the call can't get past without a clear yes."""

    meaning: str  # the question in English, for the model that judges the answer
    again: str
    no: str
    yes: str | None = None  # said before hanging up; None carries on with the call
    ask: str = ""  # only for a question that follows another; the greeting asks the first
    then: "Permission | None" = None  # another question, once this one gets a yes
    on_yes: Callable[[], None] = lambda: None


@dataclass
class Host:
    greeting: str
    prompt: str = CHAT
    pause_ms: int = 700  # Sarvam's default is 1000. Lower is quicker, but cuts off slow speakers.
    minutes: float | None = None
    permission: Permission | None = None
    save_after_yes: bool = False  # keep nothing until permission is given
    makes_case: bool = False
    asks_code: bool = False
    game: play.Game | None = None  # the characters of a case, once one is being played
    address: str = ""  # where Twilio reached us
    ring_home: Callable[[], Awaitable[None]] | None = None  # connects a phone call to the storyteller


def chat() -> Host:
    return Host(
        greeting="Hello! I'm an AI, and I keep a written record of this call. "
        "You can talk to me in English or Tamil. How has your day been?"
    )


def story(language: str) -> Host:
    lines = LINES[language]
    return Host(
        greeting=lines["story"],
        prompt=STORY,
        pause_ms=1800,  # people stop to think in the middle of a story
        minutes=20,
        permission=Permission(
            meaning="May I save your words in writing?",
            again=lines["story_again"],
            no=lines["story_no"],
        ),
        save_after_yes=True,
        makes_case=True,
    )


def approval(code: str, phone: str = "") -> Host:
    """Ask the storyteller to open their case, and then if `phone`, their number, may be rung when it is solved."""
    case = cases.load(code)
    if not cases.ready_to_approve(case):
        raise KeyError(code)
    lines = LINES.get(case["language"], LINES["en-IN"])
    return Host(
        greeting=f"{lines['approve']} {case['read_back']} {lines['approve_ask']}",
        pause_ms=1000,
        permission=Permission(
            meaning="May your family play the mystery I just read to you?",
            again=lines["approve_again"],
            no=lines["approve_no"],
            yes=lines["approve_yes"],
            on_yes=lambda: cases.approve(code),
            then=Permission(
                meaning="When someone finds every clue, may I ring you on this number and put them through to you?",
                ask=lines["ring_ask"],
                again=lines["ring_again"],
                no=lines["approve_yes"],
                yes=lines["ring_yes"],
                on_yes=lambda: cases.save_storyteller_phone(code, phone),
            )
            if phone
            else None,
        ),
    )


def front_desk() -> Host:
    """Whoever rings the number. They play a case by giving its code."""
    lines = LINES["en-IN"]
    greeting = f"{lines['hello']} {lines['code_ask']}"
    try:
        if cases.load("1210")["status"] == "approved":
            greeting += f" {lines['code_example']}"
    except KeyError:
        pass
    return Host(greeting=greeting, minutes=20, asks_code=True)


async def play_case(code: str, language: str) -> Host:
    game, scene = await play.begin(code, language, SPEAKING)
    hello = LINES.get(language, LINES["en-IN"])["hello"]
    return Host(greeting=f"{hello} {scene}", minutes=20, game=game)
