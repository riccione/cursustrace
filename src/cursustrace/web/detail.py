"""Job detail page: full record, status controls, comments, history, and delete."""

from __future__ import annotations

from urllib.parse import quote

from nicegui import ui

from cursustrace import db, salary
from cursustrace.passwords import generate_password
from cursustrace.web.attention_ui import attention_reasons
from cursustrace.web.constants import APP_TITLE, STATUS_CHECKBOXES
from cursustrace.web.dialogs import _confirm_delete_dialog, _delete_job_from_detail
from cursustrace.web.header import app_header
from cursustrace.web.job_card import _deadline_text
from cursustrace.web.job_form import _job_form_dialog, _update_job_fields
from cursustrace.web.nav import app_footer, scroll_to_top_button
from cursustrace.web.profile import _render_profile_summary
from cursustrace.web.session import current_user_id
from cursustrace.web.state import _apply_dark_mode
from cursustrace.web.status_controls import _render_status_controls, _stage_comment


def _fact(icon: str, label: str, value: str) -> None:
    """Render one compact metadata block with a Material icon."""
    with ui.element("div").classes("ct-detail-fact"):
        ui.icon(icon).classes("ct-detail-fact__icon")
        with ui.column().classes("gap-0 min-w-0"):
            ui.label(label).classes("ct-detail-fact__label")
            ui.label(value).classes("ct-detail-fact__value")


def job_detail_page(job_id: int) -> None:
    ui.page_title(APP_TITLE)
    dark = _apply_dark_mode()
    with ui.column().classes("w-full max-w-4xl mx-auto p-4 gap-2"):

        @ui.refreshable
        def render_detail() -> None:
            job = db.get_job(job_id, user_id=current_user_id())
            with ui.row().classes("items-center gap-2"):
                ui.button("Back to list", icon="arrow_back", on_click=lambda: ui.navigate.to("/"))
                if job is not None:
                    edit_dialog = _job_form_dialog(
                        job,
                        lambda values: _update_job_fields(job["id"], values),
                        with_comments=True,
                    )
                    ui.button("Edit", icon="edit", on_click=edit_dialog.open).props(
                        "flat color=primary"
                    )
            if job is None:
                ui.label("Position not found.").classes("text-warning")
                return

            current = db.job_status(job)
            ui.label(job["title"] or "Untitled position").classes("text-h5")
            ui.markdown(f"**Company:** {job['company'] or 'Unknown company'}")
            salary_text = salary.format_salary(job)
            with (
                ui.row().classes("ct-detail-facts gap-2 flex-wrap items-stretch").mark("job-facts")
            ):
                _fact("place", "Location", job["location"] or "Not Specified")
                if salary_text:
                    _fact("payments", "Salary", salary_text)
                _fact("schedule", "Added", job["date_added"])
            detail_deadline_text = _deadline_text(job["deadline"])
            if detail_deadline_text is not None:
                ui.markdown(f"**Deadline:** {job['deadline']} {detail_deadline_text}").mark(
                    "deadline"
                )
            ui.markdown(f"**Status:** {current.title()}")
            reasons = attention_reasons(job)
            if reasons:
                with ui.row().classes("text-negative items-center gap-1"):
                    ui.icon("warning")
                    ui.label(f"Needs attention: {'; '.join(reasons)}").mark("attention-detail")
            _render_status_controls(job, current, refresh_detail)
            detail_tags = db.job_tags(job["id"])
            if detail_tags:
                with ui.row().classes("items-center gap-1").mark("job-tags"):
                    for name in detail_tags:
                        ui.chip(
                            name,
                            on_click=lambda tag=name: ui.navigate.to(f"/?tag={quote(tag)}"),
                        )
            if job["date_applied"]:
                ui.markdown(f"**Applied:** {job['date_applied']}")
            if job["date_interview"]:
                ui.markdown(f"**Interview:** {job['date_interview']}")
            if job["date_offer"]:
                ui.markdown(f"**Offer:** {job['date_offer']}")
            if job["date_rejected"]:
                ui.markdown(f"**Rejected:** {job['date_rejected']}")
            if job["date_outdated"]:
                ui.markdown(f"**Outdated:** {job['date_outdated']}")
            for stage, label in STATUS_CHECKBOXES:
                comment = _stage_comment(job, stage)
                if comment:
                    ui.markdown(f"**{label} comment:** {comment}")
            ui.link("Open original posting", job["job_url"], new_tab=True)

            ui.separator()
            ui.label("Job-site account").classes("text-h6")
            password = db.get_job_password(job["id"], user_id=current_user_id())
            if password is None:
                ui.label("No password stored for this position.").classes("text-caption")

                def generate() -> None:
                    db.set_job_password(job["id"], generate_password(), user_id=current_user_id())
                    ui.notify("Password generated.", type="positive")
                    refresh_detail()

                ui.button("Generate password", icon="key", on_click=generate).mark(
                    "generate-job-password"
                )
            else:

                def copy_password() -> None:
                    ui.clipboard.write(password)
                    ui.notify("Password copied!", type="positive")

                with ui.row().classes("w-full items-end gap-2"):
                    ui.input(
                        "Password",
                        value=password,
                        password=True,
                        password_toggle_button=True,
                    ).props('readonly autocomplete="new-password"').classes("flex-1").mark(
                        "job-password"
                    )
                    ui.button("Copy", icon="content_copy", on_click=copy_password).props(
                        "flat color=primary"
                    ).mark("copy-job-password")

            _render_profile_summary(job)

            events = db.get_events(job["id"])
            if events:
                ui.separator()
                ui.label("History").classes("text-h6")
                with ui.timeline(side="right"):
                    for event in events:
                        ui.timeline_entry(
                            title=event["status"].title(),
                            subtitle=event["created_at"],
                        )

            ui.separator()
            ui.label(job["description"] or "No description captured.").classes(
                "job-description w-full min-w-0"
            ).mark("job-description")

            delete_dialog = _confirm_delete_dialog(
                job, lambda dialog: _delete_job_from_detail(dialog, job["id"])
            )
            ui.button("Delete", icon="delete", on_click=delete_dialog.open).props(
                "flat color=negative"
            ).mark(f"delete-button-{job['id']}")

        def refresh_detail() -> None:
            render_detail.refresh()

        render_detail()
        scroll_to_top_button()

    app_header(refresh_detail, dark, tabs=False)
    app_footer()
