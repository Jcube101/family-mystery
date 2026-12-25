"""Find a spoken number's digits, in English, Tamil or Hindi."""

import re

WORDS = {
    "0": "zero oh nought பூஜ்யம் பூஜ்ஜியம் சைபர் ஜீரோ शून्य ज़ीरो जीरो",
    "1": "one ஒன்று ஒன்னு ஒண்ணு வன் एक वन",
    "2": "two இரண்டு ரெண்டு டூ दो टू",
    "3": "three மூன்று மூணு த்ரீ तीन थ्री",
    "4": "four நான்கு நாலு ஃபோர் चार फोर",
    "5": "five ஐந்து அஞ்சு ஃபைவ் पांच पाँच फाइव",
    "6": "six ஆறு சிக்ஸ் छह छः छे सिक्स",
    "7": "seven ஏழு செவன் सात सेवन",
    "8": "eight எட்டு எயிட் आठ एट",
    "9": "nine ஒன்பது ஒம்போது ஒம்பது நைன் नौ नाइन",
    "10": "ten", "11": "eleven", "12": "twelve", "13": "thirteen", "14": "fourteen",
    "15": "fifteen", "16": "sixteen", "17": "seventeen", "18": "eighteen", "19": "nineteen",
    "20": "twenty", "30": "thirty", "40": "forty", "50": "fifty",
    "60": "sixty", "70": "seventy", "80": "eighty", "90": "ninety",
}
DIGITS = {word: digits for digits, words in WORDS.items() for word in words.split()}


def digits_in(text: str) -> str:
    """The digits in the order they were said: "twelve ten" and "1, 2, 1, 0" are both 1210."""
    found = []
    words = re.sub(r"[^\w\s\u0900-\u0d7f]", " ", text.lower()).split()
    for word in words:
        # int() reads the digits of every script.
        digits = str(int(word)).zfill(len(word)) if word.isdecimal() else DIGITS.get(word, "")
        if not digits:
            continue
        if found and word in DIGITS and len(digits) == 1 and digits != "0" and found[-1] in TENS:
            found[-1] = found[-1][0] + digits  # "forty two"
        else:
            found.append(digits)
    digits = "".join(found)
    # "I don't have one" and "Oh, hello" aren't giving a code.
    return "" if len(digits) == 1 and len(words) > 1 else digits


TENS = {f"{n}0" for n in range(2, 10)}
