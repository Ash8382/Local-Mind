from app.eval import evaluate_case


def test_min_sources_failure():
    failures = evaluate_case(
        {"min_sources": 1}, {"answer": "x", "sources": [], "rewritten_query": None}
    )
    assert len(failures) == 1
    assert "min_sources" in failures[0]


def test_max_sources_enforces_no_citation():
    failures = evaluate_case(
        {"max_sources": 0},
        {"answer": "x", "sources": [{}], "rewritten_query": "y"},
    )
    assert len(failures) == 1


def test_rewritten_expectation():
    assert evaluate_case(
        {"rewritten": True},
        {"answer": "x", "sources": [], "rewritten_query": "new q"},
    ) == []
    failures = evaluate_case(
        {"rewritten": True},
        {"answer": "x", "sources": [], "rewritten_query": None},
    )
    assert len(failures) == 1
    assert "rewritten" in failures[0]


def test_answer_contains():
    failures = evaluate_case(
        {"answer_contains": ["마감"]},
        {"answer": "일정이 없습니다", "sources": []},
    )
    assert len(failures) == 1
    assert evaluate_case(
        {"answer_contains": ["없습니다"]},
        {"answer": "일정이 없습니다", "sources": []},
    ) == []


def test_passing_case_returns_empty():
    failures = evaluate_case(
        {"min_sources": 1, "rewritten": False},
        {"answer": "답", "sources": [{"id": 1}], "rewritten_query": None},
    )
    assert failures == []
