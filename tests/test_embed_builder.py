import os
import sys
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.models import Paper
from app.embed_builder import build_embed


def test_embed_structure():
    paper = Paper(
        arxiv_id="2505.12345v1",
        version="1",
        title="On the Cohomology of Moduli Spaces",
        authors="First Author, Second Author",
        summary="We study the cohomology of moduli spaces.",
        primary_category="math.AG",
        categories="math.AG, math.RT",
        published_at="2026-05-01",
        abstract_url="https://arxiv.org/abs/2505.12345",
        pdf_url="https://arxiv.org/pdf/2505.12345",
    )

    embed = build_embed(paper)

    assert embed["title"] == "On the Cohomology of Moduli Spaces"
    assert embed["url"] == "https://arxiv.org/abs/2505.12345"
    assert embed["color"] == 0x2ECC71
    assert "description" in embed
    assert "fields" in embed
    assert "footer" in embed
    assert embed["footer"]["text"] == "arXiv paper monitor"

    field_names = {f["name"] for f in embed["fields"]}
    assert "Authors" in field_names
    assert "Category" in field_names
    assert "arXiv" in field_names


def test_embed_long_abstract_truncation():
    long_abstract = "X" * 500
    paper = Paper(
        arxiv_id="2505.12345v1",
        title="Test Paper",
        authors="Author",
        summary=long_abstract,
        abstract_url="https://arxiv.org/abs/2505.12345",
    )

    embed = build_embed(paper)
    desc = embed["description"]
    assert len(desc) <= 300
    assert desc.endswith("...")


def test_embed_no_authors():
    paper = Paper(
        arxiv_id="2505.12345v1",
        title="Solo Paper",
        authors="",
        summary="Abstract",
        abstract_url="https://arxiv.org/abs/2505.12345",
    )

    embed = build_embed(paper)
    field_names = {f["name"] for f in embed["fields"]}
    assert "Authors" not in field_names


def test_embed_minimal():
    paper = Paper(
        arxiv_id="2505.12345v1",
        title="Minimal Paper",
        authors="Author Name",
        summary="Short abstract.",
        abstract_url="https://arxiv.org/abs/2505.12345",
    )

    embed = build_embed(paper)
    assert embed["title"] == "Minimal Paper"
    assert isinstance(embed["fields"], list)


def test_embed_json_serializable():
    paper = Paper(
        arxiv_id="2505.12345v1",
        title="Test",
        authors="Author",
        summary="Summary",
        abstract_url="https://arxiv.org/abs/2505.12345",
    )

    embed = build_embed(paper)
    payload = {"embeds": [embed]}
    json_str = json.dumps(payload)
    parsed = json.loads(json_str)
    assert parsed["embeds"][0]["title"] == "Test"


if __name__ == "__main__":
    test_embed_structure()
    print("PASS: test_embed_structure")

    test_embed_long_abstract_truncation()
    print("PASS: test_embed_long_abstract_truncation")

    test_embed_no_authors()
    print("PASS: test_embed_no_authors")

    test_embed_minimal()
    print("PASS: test_embed_minimal")

    test_embed_json_serializable()
    print("PASS: test_embed_json_serializable")

    print("\nAll embed builder tests passed.")
