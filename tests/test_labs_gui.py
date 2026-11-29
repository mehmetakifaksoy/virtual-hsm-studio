"""Lab UI behavior: saved checklists, real file checks and safe cancellation."""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtWidgets import QApplication, QMessageBox

from softhsm_studio.application.labs import LabService
from softhsm_studio.presentation.pages import labs as labs_module
from softhsm_studio.presentation.pages.labs import LabsPage


@pytest.fixture(scope="module", autouse=True)
def application():
    app = QApplication.instance() or QApplication([])
    yield app
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    app.processEvents()


@pytest.fixture
def page(tmp_path, application):
    widget = LabsPage(LabService(tmp_path / "progress.json"))
    widget.resize(900, 720)
    widget.show()
    application.processEvents()
    yield widget
    widget.close()
    widget.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    application.processEvents()


def test_lab_actions_and_step_navigation(page):
    assert page.lab_selector.count() == 6
    assert "self-reported" in page.complete_checkbox.text()
    destinations = []
    sign_requests = []
    page.navigate_requested.connect(destinations.append)
    page.sign_requested.connect(lambda: sign_requests.append(True))

    for lab_index, lab in enumerate(page.service.labs):
        page.lab_selector.setCurrentRow(lab_index)
        assert page.lab_title.text() == lab.title
        for index, step in enumerate(lab.steps):
            page.step_selector.setCurrentIndex(index)
            assert step.expected_result in page.expected_result.text()
            assert page.previous_button.isEnabled() == (index > 0)
            assert page.next_button.isEnabled() == (index < len(lab.steps) - 1)
            if step.action in {"providers", "slots", "keys"}:
                page.action_button.click()
                assert destinations[-1] == step.action
            elif step.action == "sign":
                page.action_button.click()
    assert sign_requests
    assert {"providers", "slots", "keys"} <= set(destinations)
    page.lab_selector.setCurrentRow(0)
    page.step_selector.setCurrentIndex(0)
    page.next_button.click()
    assert page.step_selector.currentIndex() == 1
    page.previous_button.click()
    assert page.step_selector.currentIndex() == 0


def test_checklist_survives_reopening_and_resumes_incomplete_step(page, tmp_path):
    first_lab = page.current_lab
    first_step = page.current_step
    page.complete_checkbox.click()
    assert page.service.completed_steps(first_lab.id) == frozenset({first_step.id})
    assert page.overall_progress.value() == 1

    reopened = LabsPage(LabService(tmp_path / "progress.json"))
    try:
        assert reopened.current_lab.id == first_lab.id
        assert reopened.step_selector.currentIndex() == 1
        reopened.step_selector.setCurrentIndex(0)
        assert reopened.complete_checkbox.isChecked()
        reopened.complete_checkbox.click()
        assert not reopened.service.completed_steps(first_lab.id)
    finally:
        reopened.close()
        reopened.deleteLater()


def test_reset_requires_confirmation_and_preserves_other_labs(page, monkeypatch):
    first = page.current_lab
    page.complete_checkbox.click()
    page.lab_selector.setCurrentRow(1)
    second = page.current_lab
    page.complete_checkbox.click()
    monkeypatch.setattr(
        labs_module.QMessageBox, "question", lambda *args: QMessageBox.StandardButton.No
    )
    page.reset_button.click()
    assert page.service.completed_steps(second.id)

    monkeypatch.setattr(
        labs_module.QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes
    )
    page.reset_button.click()
    assert not page.service.completed_steps(second.id)
    assert page.service.completed_steps(first.id)
    assert not page.complete_checkbox.isChecked()


def test_failed_save_does_not_show_completed(page, monkeypatch):
    def fail_save(*args):
        raise OSError("read-only test folder")

    monkeypatch.setattr(page.service, "set_step_completed", fail_save)
    page.complete_checkbox.click()
    assert not page.complete_checkbox.isChecked()
    assert page.overall_progress.value() == 0
    assert "could not be saved" in page.feedback.text()


def test_malformed_saved_progress_is_visible_and_preserved(tmp_path, application):
    path = tmp_path / "progress.json"
    path.write_text("{bad-json", encoding="utf-8")
    widget = LabsPage(LabService(path))
    try:
        assert not widget.storage_warning.isHidden()
        assert widget.storage_warning.text()
        widget.complete_checkbox.click()
        assert not widget.complete_checkbox.isChecked()
        assert path.read_text(encoding="utf-8") == "{bad-json"
    finally:
        widget.close()
        widget.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        application.processEvents()


def _signed_files(tmp_path: Path) -> tuple[Path, Path, Path]:
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    document, signature, public_key = (
        tmp_path / name for name in ("document.txt", "document.sig", "public.pem")
    )
    data = b"A disposable document for the GUI laboratory."
    document.write_bytes(data)
    signature.write_bytes(private.sign(data, padding.PKCS1v15(), hashes.SHA256()))
    public_key.write_bytes(
        private.public_key().public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        )
    )
    return document, signature, public_key


@pytest.mark.parametrize("case", ["valid", "invalid", "malformed"])
def test_verification_distinguishes_real_results_from_input_errors(
    page, tmp_path, monkeypatch, case
):
    files = _signed_files(tmp_path)
    if case == "invalid":
        files[0].write_bytes(b"Changed after signing")
    elif case == "malformed":
        files[2].write_text("This is not a PEM public key", encoding="utf-8")
    selected = iter(files)
    monkeypatch.setattr(
        labs_module.QFileDialog, "getOpenFileName", lambda *args: (str(next(selected)), "")
    )
    page.verify_button.click()
    expected = {
        "valid": "VALID —",
        "invalid": "INVALID —",
        "malformed": "Verification could not run.",
    }
    assert page.feedback.text().startswith(expected[case])
    assert page.overall_progress.value() == 0
    assert not page.complete_checkbox.isChecked()
    assert not (tmp_path / "progress.json").exists()


def test_cancelled_verification_is_not_a_result(page, monkeypatch):
    monkeypatch.setattr(labs_module.QFileDialog, "getOpenFileName", lambda *args: ("", ""))
    page.verify_button.click()
    assert page.feedback.text() == "Signature check cancelled."
    assert page.overall_progress.value() == 0


def test_sample_creation_never_overwrites_a_user_file(page, tmp_path, monkeypatch):
    sample = tmp_path / "sample.txt"
    monkeypatch.setattr(labs_module.QFileDialog, "getSaveFileName", lambda *args: (str(sample), ""))
    page.sample_button.click()
    assert b"disposable training data" in sample.read_bytes()
    sample.write_bytes(b"preserve this existing document")
    page.sample_button.click()
    assert sample.read_bytes() == b"preserve this existing document"
    assert "already exists" in page.feedback.text()
