import pytest

from phone import voice_url


def test_voice_url():
    assert voice_url("https://a.ngrok-free.app") == "https://a.ngrok-free.app/voice"
    assert voice_url("https://a.ngrok-free.app/") == "https://a.ngrok-free.app/voice"


@pytest.mark.parametrize("address", ["http://a.ngrok-free.app", "a.ngrok-free.app", ""])
def test_voice_url_needs_https(address):
    with pytest.raises(SystemExit):
        voice_url(address)
