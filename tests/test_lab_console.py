"""Integration between the learning page and existing HSM console operations."""

from __future__ import annotations

import os
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtWidgets import QApplication

from softhsm_studio.infrastructure.pkcs11 import Pkcs11ModuleProvider
from softhsm_studio.infrastructure.virtual_hsm import VirtualHsmProvider
from softhsm_studio.presentation.main_window import MainWindow


@pytest.fixture
def console(tmp_path):
    app = QApplication.instance() or QApplication([])
    window = MainWindow(lab_progress_path=tmp_path / "progress.json")
    yield window
    window.close()
    window.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    app.processEvents()


def test_lab_actions_navigate_to_existing_console_pages(console):
    lab_index = console.PAGE_NAMES.index("Labs")
    console.navigation[lab_index].click()
    assert console.page_stack.currentWidget().widget() is console.labs_page
    console.labs_page.step_selector.setCurrentIndex(1)
    console.labs_page.action_button.click()
    assert console.page_stack.currentIndex() == console.PAGE_NAMES.index("Providers")
    for action, page in (("slots", "Slots/Tokens"), ("keys", "Keys")):
        console.labs_page.navigate_requested.emit(action)
        assert console.page_stack.currentIndex() == console.PAGE_NAMES.index(page)


@pytest.mark.parametrize("virtual", [False, True])
def test_signing_guides_disconnected_and_simulator_users_to_native_provider(
    console, tmp_path, virtual
):
    if virtual:
        provider = VirtualHsmProvider(tmp_path / "virtual.json")
        provider.connect()
        console.service.activate_connected(provider)
    console.labs_page.sign_requested.emit()
    assert console.page_stack.currentIndex() == console.PAGE_NAMES.index("Providers")
    assert "cannot create signatures" in console.feedback.text()


def test_signing_reuses_selected_native_token_and_never_initializes_it(console, monkeypatch):
    provider = Mock(spec=Pkcs11ModuleProvider)
    console.service.activate_connected(provider)
    slot = SimpleNamespace(slot_id=42, token=SimpleNamespace(initialized=True))
    selected = Mock(return_value=slot)
    monkeypatch.setattr(console, "_selected_slot", selected)
    dialog = Mock()
    constructor = Mock(return_value=dialog)
    monkeypatch.setattr("softhsm_studio.sign_app.SignDialog", constructor)
    console.labs_page.sign_requested.emit()
    constructor.assert_called_once_with(console.service, slot, console)
    dialog.exec.assert_called_once_with()
    assert provider.method_calls == []


def test_signing_without_initialized_native_token_routes_to_slots(console, monkeypatch):
    console.service.activate_connected(Mock(spec=Pkcs11ModuleProvider))
    monkeypatch.setattr(console, "_selected_slot", lambda: None)
    console.labs_page.sign_requested.emit()
    assert console.page_stack.currentIndex() == console.PAGE_NAMES.index("Slots/Tokens")
    assert "Select your initialized lab token" in console.feedback.text()
