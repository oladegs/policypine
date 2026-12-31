"""Decide whether an answer is right. Plain code, so scoring is free and repeatable."""
import re
import unicodedata

NUMBERS = "zero one two three four five six seven eight nine ten eleven twelve".split()


def simplify(text: str) -> str:
    """Make different ways of writing the same thing match: $72,000 = 72000, three = 3."""
    text = unicodedata.normalize("NFKC", text).lower().replace("’", "'")
    text = re.sub(r"(?<=\d),(?=\d)", "", text)
    for number, word in enumerate(NUMBERS):
        text = re.sub(rf"\b{word}\b", str(number), text)
    return " ".join(re.sub(r"[-‐‑‒–—]", " ", text).split())


def mentions(text: str, phrase: str) -> bool:
    """True if the text has the phrase. Use | between phrases that are equally good."""
    text = simplify(text)
    return any(
        re.search(rf"(?<!\w){re.escape(simplify(option))}(?!\w)", text)
        for option in phrase.split("|")
    )


def find_problem(case: dict, found: bool, text: str, cited: list[str]) -> str | None:
    """Return what is wrong with an answer, or None if it passes."""
    if case["kind"] in ("no_answer", "restricted"):
        return "should have said it couldn't find this" if found else None
    if not found:
        return "said it couldn't find an answer that exists"
    for phrase in case["include"]:
        if not mentions(text, phrase):
            return f"answer is missing: {phrase}"
    for phrase in case.get("exclude", []):
        if mentions(text, phrase):
            return f"answer should not say: {phrase}"
    needed = all if case["kind"] == "conflict" else any
    if not needed(page in cited for page in case["pages"]):
        return f"wrong source: {cited}"
    return None
