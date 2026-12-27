import pytest
from pipecat.transcriptions.language import Language

from languages import language_of, language_to_follow, with_language_note


@pytest.mark.parametrize(
    "text, expected",
    [
        ("How was your day?", Language.EN_IN),
        ("சாப்பிட்டீங்களா?", Language.TA_IN),
        ("Selvam, அந்த carrier-ல என்ன இருந்துச்சு?", Language.TA_IN),
        ("आप कैसे हैं?", Language.HI_IN),
        ("1974", Language.EN_IN),
    ],
)
def test_language_follows_the_script(text, expected):
    assert language_of(text) == expected


def test_which_language_to_follow():
    tamil, hindi = "அப்பா அந்த wedding-க்கு போனாரா?", "हाँ अभी भी मैं समझकर काम करता हूँ।"
    assert language_to_follow([tamil, "Where did he go?"]) == Language.EN_IN
    assert language_to_follow([tamil, hindi]) == Language.HI_IN
    assert language_to_follow([tamil, "Okay."]) == Language.TA_IN
    assert language_to_follow(["Selvam, அந்த carrier-ல என்ன இருந்துச்சு? Why?"]) == Language.TA_IN
    assert language_to_follow(["My Paati சொன்னாங்க he went to town."]) == Language.EN_IN


def test_it_starts_in_the_language_they_picked():
    assert language_to_follow(["Murugan"], "bn-IN") == Language.BN_IN
    assert language_to_follow(["Murugan"], "od-IN") == Language.OR_IN
    assert language_to_follow(["முருகன்"], "en-IN") == Language.TA_IN
    assert language_to_follow(["Who took the lunch?"], "bn-IN") == Language.EN_IN


def test_tamil_in_english_letters_is_not_english():
    assert language_to_follow(["Saappaattai yaarkitta koduttheenga?"], "ta-IN") == Language.TA_IN
    assert language_to_follow(["Khana kisko diya the?"], "hi-IN") == Language.HI_IN
    assert language_to_follow(["Can we speak English?"], "ta-IN") == Language.EN_IN


def test_the_note_goes_on_a_copy():
    messages = [{"role": "user", "content": "हाँ, मैं आ रहा हूँ।"}]
    assert "Reply in Hindi" in with_language_note(messages)[-1]["content"]
    assert "Reply" not in messages[0]["content"]
