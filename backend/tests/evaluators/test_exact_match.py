import pytest
from app.evaluators.exact_match import ExactMatchEvaluator


@pytest.mark.asyncio
async def test_exact_match_pass():
    ev = ExactMatchEvaluator()
    result = await ev.evaluate(
        input={"query": "What is 2+2?"},
        actual_output={"text": "4"},
        expected_output={"text": "4"},
    )
    assert result.score == 1.0
    assert result.passed is True


@pytest.mark.asyncio
async def test_exact_match_fail():
    ev = ExactMatchEvaluator()
    result = await ev.evaluate(
        input={"query": "What is 2+2?"},
        actual_output={"text": "5"},
        expected_output={"text": "4"},
    )
    assert result.score == 0.0
    assert result.passed is False


@pytest.mark.asyncio
async def test_exact_match_case_insensitive():
    ev = ExactMatchEvaluator(case_sensitive=False)
    result = await ev.evaluate(
        input={},
        actual_output={"text": "HELLO"},
        expected_output={"text": "hello"},
    )
    assert result.passed is True


@pytest.mark.asyncio
async def test_exact_match_strip_whitespace():
    ev = ExactMatchEvaluator()
    result = await ev.evaluate(
        input={},
        actual_output={"text": "  answer  "},
        expected_output={"text": "answer"},
    )
    assert result.passed is True


@pytest.mark.asyncio
async def test_exact_match_no_expected():
    ev = ExactMatchEvaluator()
    result = await ev.evaluate(input={}, actual_output={"text": "anything"})
    assert result.passed is False
    assert result.score == 0.0
