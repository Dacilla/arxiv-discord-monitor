import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.models import Paper
from app.arxiv_client import filter_math_papers


def test_filter_math_only():
    papers = [
        Paper(
            arxiv_id="2505.00001v1",
            title="Math Paper 1",
            authors="A",
            summary="...",
            primary_category="math.AG",
            categories="math.AG",
            abstract_url="https://arxiv.org/abs/2505.00001",
        ),
        Paper(
            arxiv_id="2505.00002v1",
            title="Physics Paper",
            authors="B",
            summary="...",
            primary_category="hep-th",
            categories="hep-th, gr-qc",
            abstract_url="https://arxiv.org/abs/2505.00002",
        ),
        Paper(
            arxiv_id="2505.00003v1",
            title="Math Paper 2",
            authors="C",
            summary="...",
            primary_category="math.NT",
            categories="math.NT",
            abstract_url="https://arxiv.org/abs/2505.00003",
        ),
        Paper(
            arxiv_id="2505.00004v1",
            title="CS Paper",
            authors="D",
            summary="...",
            primary_category="cs.AI",
            categories="cs.AI, stat.ML",
            abstract_url="https://arxiv.org/abs/2505.00004",
        ),
        Paper(
            arxiv_id="2505.00005v1",
            title="Math Physics",
            authors="E",
            summary="...",
            primary_category="math-ph",
            categories="math-ph, hep-th",
            abstract_url="https://arxiv.org/abs/2505.00005",
        ),
    ]

    result = filter_math_papers(papers)
    assert len(result) == 3, f"Expected 3 math papers, got {len(result)}"

    ids = {p.base_id for p in result}
    assert "2505.00001" in ids  # math.AG
    assert "2505.00003" in ids  # math.NT
    assert "2505.00005" in ids  # math-ph


def test_filter_empty_list():
    result = filter_math_papers([])
    assert result == []


def test_filter_all_non_math():
    papers = [
        Paper(
            arxiv_id="2505.00001v1",
            title="Physics",
            authors="X",
            summary="...",
            primary_category="hep-th",
            categories="hep-th",
            abstract_url="https://arxiv.org/abs/2505.00001",
        ),
        Paper(
            arxiv_id="2505.00002v1",
            title="CS",
            authors="Y",
            summary="...",
            primary_category="cs.AI",
            categories="cs.AI",
            abstract_url="https://arxiv.org/abs/2505.00002",
        ),
    ]

    result = filter_math_papers(papers)
    assert len(result) == 0


def test_filter_math_ph():
    """math-ph papers should pass the filter."""
    paper = Paper(
        arxiv_id="2505.12345v1",
        title="Math Physics Paper",
        authors="Author",
        summary="...",
        primary_category="math-ph",
        categories="math-ph",
        abstract_url="https://arxiv.org/abs/2505.12345",
    )

    result = filter_math_papers([paper])
    assert len(result) == 1


def test_filter_math_secondary_category():
    """A paper listed under hep-th but also math.AG in categories should match."""
    paper = Paper(
        arxiv_id="2505.12345v1",
        title="Cross-listed Paper",
        authors="Author",
        summary="...",
        primary_category="hep-th",
        categories="hep-th, math.AG",
        abstract_url="https://arxiv.org/abs/2505.12345",
    )

    result = filter_math_papers([paper])
    assert len(result) == 1


if __name__ == "__main__":
    test_filter_math_only()
    print("PASS: test_filter_math_only")

    test_filter_empty_list()
    print("PASS: test_filter_empty_list")

    test_filter_all_non_math()
    print("PASS: test_filter_all_non_math")

    test_filter_math_ph()
    print("PASS: test_filter_math_ph")

    test_filter_math_secondary_category()
    print("PASS: test_filter_math_secondary_category")

    print("\nAll math filter tests passed.")
