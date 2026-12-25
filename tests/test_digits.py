import pytest

from digits import digits_in


@pytest.mark.parametrize(
    "text, expected",
    [
        ("1210", "1210"),
        ("It's 1, 2, 1, 0.", "1210"),
        ("Twelve ten.", "1210"),
        ("one two one oh", "1210"),
        ("seventy three ninety one", "7391"),
        ("forty, twenty", "4020"),
        ("ஒன்னு ரெண்டு ஒன்னு பூஜ்யம்", "1210"),
        ("एक दो एक शून्य", "1210"),
        ("१२१०", "1210"),
        ("0042", "0042"),
        ("Hello?", ""),
        ("I don't have one.", ""),
        ("Oh, hello.", ""),
        ("One.", "1"),
    ],
)
def test_digits_in(text, expected):
    assert digits_in(text) == expected
