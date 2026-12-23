
import pytest

from src.preprocessing.preprocess import clean_headline


def test_remove_extra_whitespace():

    result = clean_headline(
        "  The company   reported   profits.  "
    )

    assert result == "The company reported profits."


def test_decode_html_entities():

    result = clean_headline(
        "Revenue &amp; profits increased."
    )

    assert result == "Revenue & profits increased."


def test_preserve_financial_information():

    headline = (
        "Revenue increased by 25%, "
        "but profit was not stable."
    )

    result = clean_headline(headline)

    assert "25%" in result
    assert "not stable" in result


def test_remove_html_tags():

    result = clean_headline(
        "<p>Company reported strong earnings.</p>"
    )

    assert result == "Company reported strong earnings."


def test_empty_headline():

    with pytest.raises(ValueError):
        clean_headline("   ")


def test_non_string_input():

    with pytest.raises(TypeError):
        clean_headline(None)
