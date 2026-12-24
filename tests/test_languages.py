import pytest
from pipecat.transcriptions.language import Language

from languages import language_of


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
