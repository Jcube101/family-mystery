import pytest

from phone import app_url


def test_app_url():
    assert app_url("https://a.ngrok-free.app") == "https://a.ngrok-free.app/voice"
    assert app_url("https://a.ngrok-free.app/") == "https://a.ngrok-free.app/voice"


@pytest.mark.parametrize("address", ["http://a.ngrok-free.app", "a.ngrok-free.app", ""])
def test_app_url_needs_https(address):
    with pytest.raises(SystemExit):
        app_url(address)


def test_app_url_carries_details():
    url = app_url("https://a.ngrok-free.app", "story", language="ta-IN")
    assert url == "https://a.ngrok-free.app/story?language=ta-IN"
