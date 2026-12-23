
import re
import html
import unicodedata


def clean_headline(text):
    if not isinstance(text, str):
        raise TypeError("Headline must be a string.")

    # Decode HTML entities.
    text = html.unescape(text)

    # Normalize Unicode.
    text = unicodedata.normalize("NFKC", text)

    # Remove HTML tags.
    text = re.sub(r"<[^>]+>", " ", text)

    # Normalize whitespace.
    text = re.sub(r"\s+", " ", text)

    text = text.strip()

    if not text:
        raise ValueError("Headline cannot be empty.")

    return text
