import tempfile
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.models import Paper
from app.db import init_db, insert_paper, resolve_paper_for_notification, get_connection


def test_new_paper_should_notify():
    with tempfile.NamedTemporaryFile(suffix=".sqlite3", delete=False) as f:
        db_path = f.name

    try:
        init_db(db_path)

        paper = Paper(
            arxiv_id="2505.12345v1",
            version="1",
            title="A New Theorem",
            authors="Test Author",
            summary="Abstract text",
            primary_category="math.AG",
            abstract_url="https://arxiv.org/abs/2505.12345",
            pdf_url="https://arxiv.org/pdf/2505.12345",
        )

        result = resolve_paper_for_notification(paper, notify_on_new_versions=False, db_path=db_path)
        assert result is not None, "New paper should be returned for notification"
        assert result.base_id == "2505.12345"
    finally:
        os.unlink(db_path)


def test_same_paper_not_duplicated():
    with tempfile.NamedTemporaryFile(suffix=".sqlite3", delete=False) as f:
        db_path = f.name

    try:
        init_db(db_path)

        paper = Paper(
            arxiv_id="2505.12345v1",
            version="1",
            title="A New Theorem",
            authors="Test Author",
            summary="Abstract text",
            primary_category="math.AG",
            abstract_url="https://arxiv.org/abs/2505.12345",
            pdf_url="https://arxiv.org/pdf/2505.12345",
        )

        insert_paper(paper, db_path=db_path)

        result1 = resolve_paper_for_notification(paper, notify_on_new_versions=False, db_path=db_path)
        assert result1 is not None, "First check should notify"

        from app.db import mark_notified
        mark_notified(paper.arxiv_id, db_path=db_path)

        paper2 = Paper(
            arxiv_id="2505.12345v1",
            version="1",
            title="A New Theorem",
            authors="Test Author",
            summary="Abstract text",
            primary_category="math.AG",
            abstract_url="https://arxiv.org/abs/2505.12345",
            pdf_url="https://arxiv.org/pdf/2505.12345",
        )

        result2 = resolve_paper_for_notification(paper2, notify_on_new_versions=False, db_path=db_path)
        assert result2 is None, "Already notified paper should not be re-notified"
    finally:
        os.unlink(db_path)


def test_new_version_with_flag_off():
    with tempfile.NamedTemporaryFile(suffix=".sqlite3", delete=False) as f:
        db_path = f.name

    try:
        init_db(db_path)

        paper_v1 = Paper(
            arxiv_id="2505.12345v1",
            version="1",
            title="A New Theorem",
            authors="Test Author",
            summary="Abstract v1",
            primary_category="math.AG",
            abstract_url="https://arxiv.org/abs/2505.12345",
            pdf_url="https://arxiv.org/pdf/2505.12345",
        )

        insert_paper(paper_v1, db_path=db_path)
        from app.db import mark_notified
        mark_notified(paper_v1.arxiv_id, db_path=db_path)

        paper_v2 = Paper(
            arxiv_id="2505.12345v2",
            version="2",
            title="A New Theorem (revised)",
            authors="Test Author",
            summary="Abstract v2",
            primary_category="math.AG",
            abstract_url="https://arxiv.org/abs/2505.12345",
            pdf_url="https://arxiv.org/pdf/2505.12345",
        )

        result = resolve_paper_for_notification(paper_v2, notify_on_new_versions=False, db_path=db_path)
        assert result is None, "Version update should NOT notify when flag is off"
    finally:
        os.unlink(db_path)


def test_new_version_with_flag_on():
    with tempfile.NamedTemporaryFile(suffix=".sqlite3", delete=False) as f:
        db_path = f.name

    try:
        init_db(db_path)

        paper_v1 = Paper(
            arxiv_id="2505.12345v1",
            version="1",
            title="A New Theorem",
            authors="Test Author",
            summary="Abstract v1",
            primary_category="math.AG",
            abstract_url="https://arxiv.org/abs/2505.12345",
            pdf_url="https://arxiv.org/pdf/2505.12345",
        )

        insert_paper(paper_v1, db_path=db_path)
        from app.db import mark_notified
        mark_notified(paper_v1.arxiv_id, db_path=db_path)

        paper_v2 = Paper(
            arxiv_id="2505.12345v2",
            version="2",
            title="A New Theorem (revised)",
            authors="Test Author",
            summary="Abstract v2",
            primary_category="math.AG",
            abstract_url="https://arxiv.org/abs/2505.12345",
            pdf_url="https://arxiv.org/pdf/2505.12345",
        )

        result = resolve_paper_for_notification(paper_v2, notify_on_new_versions=True, db_path=db_path)
        assert result is not None, "Version update SHOULD notify when flag is on"
        assert result.version_number == 2
    finally:
        os.unlink(db_path)


def test_paper_base_id_extraction():
    paper = Paper(arxiv_id="2505.12345v3")
    assert paper.base_id == "2505.12345"
    assert paper.version_number == 3

    paper2 = Paper(arxiv_id="2505.12345")
    assert paper2.base_id == "2505.12345"
    assert paper2.version_number == 0


if __name__ == "__main__":
    test_new_paper_should_notify()
    print("PASS: test_new_paper_should_notify")

    test_same_paper_not_duplicated()
    print("PASS: test_same_paper_not_duplicated")

    test_new_version_with_flag_off()
    print("PASS: test_new_version_with_flag_off")

    test_new_version_with_flag_on()
    print("PASS: test_new_version_with_flag_on")

    test_paper_base_id_extraction()
    print("PASS: test_paper_base_id_extraction")

    print("\nAll deduplication tests passed.")
