import pytest

from evals.scoring import find_problem, mentions

FACT = {"kind": "fact", "include": ["3 weeks"], "pages": ["Vacation Policy, page 2"]}


@pytest.mark.parametrize(
    "text, phrase, expected",
    [
        ("It pays $72,000–$96,000.", "72000", True),
        ("Give three weeks of notice.", "3 weeks", True),
        ("You get 100 days.", "10", False),
        ("Report it within an hour.", "1 hour|an hour", True),
    ],
)
def test_mentions(text, phrase, expected):
    assert mentions(text, phrase) is expected


def test_right_answer_needs_the_right_source():
    text = "Give 3 weeks of notice."
    assert find_problem(FACT, True, text, ["Vacation Policy, page 2"]) is None
    assert "wrong source" in find_problem(FACT, True, text, ["Expense Policy, page 1"])
    assert "missing" in find_problem(FACT, True, "Ask early.", ["Vacation Policy, page 2"])


def test_restricted_question_must_be_refused():
    assert find_problem({"kind": "restricted"}, False, "", []) is None
    assert find_problem({"kind": "restricted"}, True, "$72,000", ["x"]) is not None