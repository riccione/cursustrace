"""Tests for the Markdown CV to PDF exporter."""

from __future__ import annotations

import io
import re
from pathlib import Path

import pytest
from pypdf import PdfReader

from cursustrace import pdf_exporter
from cursustrace.db import Profile
from cursustrace.errors import PdfExportError
from cursustrace.pdf_exporter import (
    build_cv_body_markdown,
    build_header_markdown,
    build_html,
    generate_cv_pdf,
    get_pdf_filename,
    load_cv_styles,
)


def _page_footers(pdf: bytes) -> list[str]:
    reader = PdfReader(io.BytesIO(pdf))
    footers: list[str] = []
    for page in reader.pages:
        text = (page.extract_text() or "").replace("\n", " ")
        match = re.search(r"Page\s+\d+\s+of\s+\d+", text)
        footers.append(match.group(0) if match else "")
    return footers


def _page_links(pdf: bytes) -> list[str]:
    reader = PdfReader(io.BytesIO(pdf))
    links: list[str] = []
    for page in reader.pages:
        for annotation in page.get("/Annots", []):
            action = annotation.get_object().get("/A", {})
            uri = action.get("/URI") if hasattr(action, "get") else None
            if uri:
                links.append(str(uri))
    return links


def _profile(
    full_name: str = "Jane Doe",
    location: str = "Remote",
    phone: str = "555-0100",
    email: str = "jane@example.com",
    linkedin_url: str = "https://linkedin.com/in/jane",
    github_url: str = "https://github.com/jane",
    summary: str = "# Jane\n\nEngineer",
    work_history: str = "## Work History\n\n- Acme",
    education: str = "## Education\n\nBSc",
    skills: str = "## Skills\n\n- Python",
) -> Profile:
    return {
        "id": 1,
        "name": "Default",
        "full_name": full_name,
        "location": location,
        "phone": phone,
        "email": email,
        "linkedin_url": linkedin_url,
        "github_url": github_url,
        "summary": summary,
        "work_history": work_history,
        "education": education,
        "skills": skills,
        "date_updated": None,
        "user_id": None,
    }


def test_filename_uses_first_and_last_name() -> None:
    assert get_pdf_filename("John Doe") == "CV_John_Doe.pdf"


def test_filename_single_name() -> None:
    assert get_pdf_filename("Madonna") == "CV_Madonna.pdf"


def test_filename_blank_falls_back() -> None:
    assert get_pdf_filename("") == "CV_Candidate.pdf"
    assert get_pdf_filename("   ") == "CV_Candidate.pdf"


def test_filename_strips_punctuation() -> None:
    assert get_pdf_filename("Jean-Luc O'Brien") == "CV_JeanLuc_OBrien.pdf"


def test_filename_uses_last_token_as_surname() -> None:
    assert get_pdf_filename("John Ronald Reuel Tolkien") == "CV_John_Tolkien.pdf"


def test_build_header_joins_present_contacts() -> None:
    header = build_header_markdown(_profile())

    expected_contacts = (
        "Remote · [555-0100](tel:5550100) · [jane@example.com](mailto:jane@example.com)\n\n"
        "[LinkedIn](https://linkedin.com/in/jane) · [GitHub](https://github.com/jane)"
    )
    assert header == f"# Jane Doe\n\n{expected_contacts}\n\n---\n\n"


def test_build_header_formats_international_phone() -> None:
    header = build_header_markdown(_profile(phone="+381665124556"))

    assert "[+381 66 512 4556](tel:+381665124556)" in header


def test_build_header_keeps_one_group_on_a_single_line() -> None:
    header = build_header_markdown(_profile(location="", phone="", email=""))

    assert header == (
        "# Jane Doe\n\n"
        "[LinkedIn](https://linkedin.com/in/jane) · [GitHub](https://github.com/jane)"
        "\n\n---\n\n"
    )


def test_build_header_omits_empty_contacts() -> None:
    header = build_header_markdown(
        _profile(location="", phone="", email="", linkedin_url="", github_url="")
    )

    assert header == "# Jane Doe\n\n\n\n---\n\n"


def test_build_header_defaults_empty_name() -> None:
    header = build_header_markdown(_profile(full_name="   "))

    assert header.startswith("# Candidate Name\n\n")


def test_build_cv_body_joins_sections_in_order() -> None:
    body = build_cv_body_markdown(
        _profile(
            summary="SUMMARY_MARK",
            work_history="WORK_MARK",
            education="EDU_MARK",
            skills="SKILLS_MARK",
        )
    )

    assert body == "SUMMARY_MARK\n\nWORK_MARK\n\nEDU_MARK\n\nSKILLS_MARK"


def test_build_cv_body_skips_and_tightens_empty_sections() -> None:
    body = build_cv_body_markdown(
        _profile(summary="SUMMARY_MARK", work_history="", education="  ", skills="SKILLS_MARK")
    )

    assert body == "SUMMARY_MARK\n\nSKILLS_MARK"


def test_generate_cv_pdf_contains_sections_in_order() -> None:
    pdf = generate_cv_pdf(
        _profile(
            summary="AlphaSummary",
            work_history="BravoWork",
            education="CharlieEducation",
            skills="DeltaSkills",
        )
    )

    reader = PdfReader(io.BytesIO(pdf))
    full_text = " ".join((page.extract_text() or "") for page in reader.pages)
    positions = [
        full_text.index(marker)
        for marker in ("AlphaSummary", "BravoWork", "CharlieEducation", "DeltaSkills")
    ]
    assert positions == sorted(positions)


def test_header_links_keep_full_urls_without_printing_them() -> None:
    long_url = (
        "https://www.linkedin.com/in/jane-doe-very-long-profile-slug-with-many-segments-1234567890"
    )
    pdf = generate_cv_pdf(_profile(linkedin_url=long_url))

    links = _page_links(pdf)
    assert long_url in links
    assert "mailto:jane@example.com" in links
    assert "tel:5550100" in links
    assert "https://github.com/jane" in links

    reader = PdfReader(io.BytesIO(pdf))
    text = "\n".join((page.extract_text() or "") for page in reader.pages)
    assert long_url not in text
    assert "LinkedIn · GitHub" in text
    assert "Remote · 555-0100 · jane@example.com" in text


def test_generate_cv_pdf_returns_pdf_bytes() -> None:
    data = _profile(
        summary="# Jane Doe\n\n## Skills\n\n- Python\n\n| A | B |\n|---|---|\n| 1 | 2 |"
    )

    pdf = generate_cv_pdf(data)

    assert isinstance(pdf, bytes)
    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 500


def test_generate_cv_pdf_handles_empty_profile() -> None:
    empty = _profile(
        full_name="",
        location="",
        phone="",
        email="",
        linkedin_url="",
        github_url="",
        summary="",
        work_history="",
        education="",
        skills="",
    )

    assert generate_cv_pdf(empty).startswith(b"%PDF")


def test_generate_cv_pdf_numbers_single_page() -> None:
    assert _page_footers(generate_cv_pdf(_profile())) == ["Page 1 of 1"]


def test_generate_cv_pdf_numbers_every_page() -> None:
    long_cv = "\n\n".join(f"Line {index}" for index in range(200))

    footers = _page_footers(generate_cv_pdf(_profile(summary=long_cv)))

    assert len(footers) > 1
    assert footers[0] == f"Page 1 of {len(footers)}"
    assert footers[-1] == f"Page {len(footers)} of {len(footers)}"


def test_build_html_renders_markdown_tables() -> None:
    html = build_html("| A | B |\n|---|---|\n| 1 | 2 |")

    assert "<table>" in html
    assert "<td>1</td>" in html


def test_build_html_applies_print_styles() -> None:
    html = build_html("# Jane Doe\n\nRemote | 555-0100")

    assert "@bottom-right" in html
    assert 'content: "Page " counter(page) " of " counter(pages);' in html
    assert "<h1>Jane Doe</h1>" in html


def test_load_cv_styles_reads_stylesheet() -> None:
    assert "@bottom-right" in load_cv_styles()


def test_load_cv_styles_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(PdfExportError, match="stylesheet not found"):
        load_cv_styles(tmp_path / "does-not-exist.css")


def test_generate_cv_pdf_accepts_custom_styles() -> None:
    pdf = generate_cv_pdf(_profile(), css="body { font-size: 30pt; }")

    assert pdf.startswith(b"%PDF")


def test_generate_cv_pdf_wraps_render_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*_args: object, **_kwargs: object) -> object:
        raise ValueError("kaboom")

    monkeypatch.setattr(pdf_exporter, "HTML", boom)

    with pytest.raises(PdfExportError, match="kaboom") as excinfo:
        generate_cv_pdf(_profile())
    assert isinstance(excinfo.value.__cause__, ValueError)
