"""Guided labs with local, explicitly self-reported learning progress."""

from __future__ import annotations

from pathlib import Path
from textwrap import fill

from cryptography.exceptions import UnsupportedAlgorithm
from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from softhsm_studio.application.labs import LabService


class LabsPage(QWidget):
    """Display lab instructions; operational actions remain explicit user choices."""

    navigate_requested = Signal(str)
    sign_requested = Signal()

    ACTION_LABELS = {
        "providers": "Open Providers",
        "slots": "Open Slots / Tokens",
        "keys": "Open Keys",
        "sign": "Open signing dialog",
        "sample": "Create sample file…",
        "verify": "Check signature…",
    }

    def __init__(self, service: LabService, parent=None):
        super().__init__(parent)
        self.service = service
        self.setObjectName("LabsPage")
        self.setStyleSheet("""
            QListWidget#LabCatalog {
                background: white; border: 1px solid #dce4ee;
                border-radius: 10px; padding: 5px; outline: none;
            }
            QListWidget#LabCatalog::item {
                padding: 11px 8px; border-radius: 7px; color: #304863;
            }
            QListWidget#LabCatalog::item:selected {
                background: #eaf0ff; color: #204cad;
            }
            QFrame#LabDetail {
                background: white; border: 1px solid #dce4ee; border-radius: 12px;
            }
            QLabel#LabExpected {
                background: #edf7f2; color: #245b43; border: 1px solid #cce4d6;
                border-radius: 8px; padding: 12px;
            }
            QLabel#LabWarning {
                background: #fff5df; color: #795514; border: 1px solid #ecd6a3;
                border-radius: 8px; padding: 10px;
            }
            QLabel#LabResult {
                background: #eef3fb; color: #294a75; border: 1px solid #d4e0f0;
                border-radius: 8px; padding: 10px;
            }
            QProgressBar#LabProgress {
                border: none; background: #e1e8f2; border-radius: 5px;
                min-height: 9px; max-height: 9px;
            }
            QProgressBar#LabProgress::chunk {
                background: #285bcc; border-radius: 5px;
            }
            QCheckBox::indicator {
                width: 16px; height: 16px; border: 1px solid #8fa5c4;
                border-radius: 3px; background: white;
            }
            QCheckBox::indicator:checked {
                background: #285bcc; border-color: #285bcc;
            }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        eyebrow = self._label("LEARNING WORKSPACE", "Eyebrow")
        layout.addWidget(eyebrow)
        layout.addWidget(self._label("HSM & PKCS#11 Labs", "PageTitle"))
        layout.addWidget(
            self._label(
                "Build a token, create an RSA key and verify your first signature with SoftHSM. "
                "Use a dedicated lab token and disposable files.",
                "Muted",
            )
        )

        self.progress_label = self._label("", "SectionTitle")
        layout.addWidget(self.progress_label)
        self.overall_progress = QProgressBar()
        self.overall_progress.setObjectName("LabProgress")
        self.overall_progress.setTextVisible(False)
        layout.addWidget(self.overall_progress)

        self.storage_warning = self._label("", "LabWarning")
        layout.addWidget(self.storage_warning)

        body = QHBoxLayout()
        body.setSpacing(16)
        catalog_layout = QVBoxLayout()
        catalog_layout.setSpacing(10)
        catalog_layout.addWidget(self._label("YOUR LABS", "Eyebrow"))
        self.lab_selector = QListWidget()
        self.lab_selector.setObjectName("LabCatalog")
        self.lab_selector.setMinimumWidth(195)
        self.lab_selector.setMaximumWidth(240)
        self.lab_selector.setMinimumHeight(360)
        # Explicit short lines keep the catalog readable at the console's minimum width.
        self.lab_selector.setWordWrap(False)
        self.lab_selector.setTextElideMode(Qt.TextElideMode.ElideNone)
        self.lab_selector.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.lab_selector.setSpacing(3)
        for lab in self.service.labs:
            self.lab_selector.addItem(lab.title)
        catalog_layout.addWidget(self.lab_selector)
        catalog_layout.addWidget(
            self._label(
                "Progress is a personal checklist. Signature checks report the actual "
                "result for the files you select.",
                "Muted",
            )
        )
        catalog_layout.addStretch(1)
        body.addLayout(catalog_layout, 1)

        detail = QFrame()
        detail.setObjectName("LabDetail")
        detail.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        detail_layout = QVBoxLayout(detail)
        detail_layout.setContentsMargins(20, 20, 20, 20)
        detail_layout.setSpacing(12)
        self.lab_title = self._label("", "CardTitle")
        self.lab_summary = self._label("", "Muted")
        detail_layout.addWidget(self.lab_title)
        detail_layout.addWidget(self.lab_summary)
        self.step_label = self._label("", "Eyebrow")
        detail_layout.addWidget(self.step_label)
        self.step_selector = QComboBox()
        self.step_selector.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self.step_selector.setMinimumContentsLength(15)
        detail_layout.addWidget(self.step_selector)
        self.instructions = self._label("")
        self.instructions.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        detail_layout.addWidget(self.instructions)
        self.expected_result = self._label("", "LabExpected")
        detail_layout.addWidget(self.expected_result)
        self.action_button = QPushButton()
        self.action_button.setObjectName("PrimaryButton")
        self.action_button.clicked.connect(self._run_step_action)
        detail_layout.addWidget(self.action_button, alignment=Qt.AlignmentFlag.AlignLeft)
        self.complete_checkbox = QCheckBox("I completed this step (self-reported)")
        self.complete_checkbox.toggled.connect(self._set_completed)
        detail_layout.addWidget(self.complete_checkbox)

        step_navigation = QHBoxLayout()
        self.previous_button = QPushButton("Previous step")
        self.previous_button.clicked.connect(lambda: self._move_step(-1))
        self.next_button = QPushButton("Next step")
        self.next_button.clicked.connect(lambda: self._move_step(1))
        step_navigation.addWidget(self.previous_button)
        step_navigation.addWidget(self.next_button)
        step_navigation.addStretch(1)
        detail_layout.addLayout(step_navigation)
        self.feedback = self._label("", "LabResult")
        self.feedback.hide()
        detail_layout.addWidget(self.feedback)
        detail_layout.addStretch(1)
        body.addWidget(detail, 3)
        layout.addLayout(body)

        tools = QHBoxLayout()
        self.sample_button = QPushButton("Create sample file…")
        self.sample_button.clicked.connect(self._create_sample)
        self.verify_button = QPushButton("Check signature…")
        self.verify_button.clicked.connect(self._verify_signature)
        self.reset_button = QPushButton("Reset this lab…")
        self.reset_button.clicked.connect(self._reset_lab)
        tools.addWidget(self.sample_button)
        tools.addWidget(self.verify_button)
        tools.addStretch(1)
        tools.addWidget(self.reset_button)
        layout.addLayout(tools)
        layout.addStretch(1)

        self.lab_selector.currentRowChanged.connect(self._select_lab)
        self.step_selector.currentIndexChanged.connect(self._select_step)
        self._update_progress()
        first_lab = next(
            (
                index
                for index, lab in enumerate(self.service.labs)
                if len(self.service.completed_steps(lab.id)) < len(lab.steps)
            ),
            0,
        )
        self.lab_selector.setCurrentRow(first_lab)

    @staticmethod
    def _label(text: str, name: str = "") -> QLabel:
        label = QLabel(text)
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setWordWrap(True)
        if name:
            label.setObjectName(name)
        return label

    @property
    def current_lab(self):
        return self.service.labs[self.lab_selector.currentRow()]

    @property
    def current_step(self):
        return self.current_lab.steps[self.step_selector.currentIndex()]

    def _select_lab(self, row: int) -> None:
        if row < 0:
            return
        lab = self.current_lab
        self.lab_title.setText(lab.title)
        self.lab_summary.setText(f"{lab.summary}\nAbout {lab.duration_minutes} minutes")
        completed = self.service.completed_steps(lab.id)
        self.step_selector.blockSignals(True)
        self.step_selector.clear()
        for index, step in enumerate(lab.steps):
            self.step_selector.addItem(f"{index + 1}. {step.title}")
        next_step = next(
            (index for index, step in enumerate(lab.steps) if step.id not in completed), 0
        )
        self.step_selector.setCurrentIndex(next_step)
        self.step_selector.blockSignals(False)
        self._select_step(next_step)

    def _select_step(self, index: int) -> None:
        if index < 0:
            return
        step = self.current_step
        self.step_label.setText(f"STEP {index + 1} OF {len(self.current_lab.steps)}")
        self.instructions.setText(
            "\n\n".join(
                f"{number}. {instruction}"
                for number, instruction in enumerate(step.instructions, 1)
            )
        )
        self.expected_result.setText(f"EXPECTED RESULT\n{step.expected_result}")
        self.action_button.setText(self.ACTION_LABELS.get(step.action, ""))
        self.action_button.setVisible(step.action in self.ACTION_LABELS)
        self.complete_checkbox.blockSignals(True)
        self.complete_checkbox.setChecked(
            step.id in self.service.completed_steps(self.current_lab.id)
        )
        self.complete_checkbox.blockSignals(False)
        self.previous_button.setEnabled(index > 0)
        self.next_button.setEnabled(index < len(self.current_lab.steps) - 1)
        self.feedback.hide()

    def _move_step(self, offset: int) -> None:
        target = self.step_selector.currentIndex() + offset
        if 0 <= target < self.step_selector.count():
            self.step_selector.setCurrentIndex(target)

    def _update_progress(self) -> None:
        total = completed = complete_labs = 0
        catalog_height = 18
        for index, lab in enumerate(self.service.labs):
            count = len(self.service.completed_steps(lab.id))
            total += len(lab.steps)
            completed += count
            complete_labs += count == len(lab.steps)
            title = fill(f"{index + 1:02d}  {lab.title}", width=22)
            text = f"{title}\n{count}/{len(lab.steps)} steps · {lab.duration_minutes} min"
            item = self.lab_selector.item(index)
            item.setText(text)
            # Leave room for the styled item padding and font descent on Windows/Qt.
            height = self.lab_selector.fontMetrics().lineSpacing() * (text.count("\n") + 1) + 46
            item.setSizeHint(QSize(0, height))
            catalog_height += height + 2 * self.lab_selector.spacing()
        self.lab_selector.setMinimumHeight(catalog_height)
        self.overall_progress.setRange(0, total)
        self.overall_progress.setValue(completed)
        self.progress_label.setText(
            f"{completed} of {total} steps checked · "
            f"{complete_labs} of {len(self.service.labs)} labs complete"
        )
        self.storage_warning.setText(self.service.progress_warning)
        self.storage_warning.setVisible(bool(self.service.progress_warning))

    def _set_completed(self, completed: bool) -> None:
        lab_id, step_id = self.current_lab.id, self.current_step.id
        try:
            self.service.set_step_completed(lab_id, step_id, completed)
        except (OSError, ValueError):
            self.complete_checkbox.blockSignals(True)
            self.complete_checkbox.setChecked(step_id in self.service.completed_steps(lab_id))
            self.complete_checkbox.blockSignals(False)
            self._show_feedback(
                "Progress could not be saved. Check the storage warning or folder permissions."
            )
        else:
            self._show_feedback("Checklist saved on this computer. Completion is self-reported.")
        self._update_progress()

    def _show_feedback(self, message: str) -> None:
        self.feedback.setText(message)
        self.feedback.show()

    def _run_step_action(self) -> None:
        action = self.current_step.action
        if action in {"providers", "slots", "keys"}:
            self.navigate_requested.emit(action)
        elif action == "sign":
            self.sign_requested.emit()
        elif action == "sample":
            self._create_sample()
        elif action == "verify":
            self._verify_signature()

    def _create_sample(self) -> None:
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Create a disposable lab document",
            "hsm-lab-sample.txt",
            "Text document (*.txt)",
        )
        if not filename:
            return
        try:
            self.service.create_sample(Path(filename))
        except FileExistsError:
            self._show_feedback(
                "That file already exists. Choose a new filename; the existing file was preserved."
            )
        except (OSError, ValueError):
            self._show_feedback(
                "Could not create the sample. Choose a new filename in a writable folder."
            )
        else:
            self._show_feedback(
                "Sample created. Use this document for signing, then make a separate copy "
                "for the tamper exercise."
            )

    def _verify_signature(self) -> None:
        selected = []
        for title, pattern in (
            ("Select document to verify", "All files (*)"),
            ("Select detached signature", "Signature (*.sig);;All files (*)"),
            ("Select RSA public key", "Public key (*.pem);;All files (*)"),
        ):
            filename, _ = QFileDialog.getOpenFileName(self, title, "", pattern)
            if not filename:
                self._show_feedback("Signature check cancelled.")
                return
            selected.append(Path(filename))
        try:
            valid = self.service.verify_signature(*selected)
        except (OSError, ValueError, TypeError, UnsupportedAlgorithm):
            self._show_feedback(
                "Verification could not run. Check that all three files are readable, "
                "the document is within 16 MiB and the key is an RSA public-key PEM. "
                "This is not an INVALID signature result."
            )
        else:
            self._show_feedback(
                "VALID — The signature matches the selected document and public key. "
                "This checks integrity, not certificate identity or trust."
                if valid
                else "INVALID — The selected document, signature and public key do not match. "
                "For the tamper lab, first confirm that the original document verifies as VALID."
            )

    def _reset_lab(self) -> None:
        answer = QMessageBox.question(
            self,
            "Reset lab checklist?",
            f"Clear saved checklist progress for '{self.current_lab.title}'?\n"
            "Your keys, tokens and files are not changed.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.service.reset_lab(self.current_lab.id)
        except (OSError, ValueError):
            self._show_feedback(
                "Progress could not be reset. Check the storage warning or folder permissions."
            )
        else:
            self._select_lab(self.lab_selector.currentRow())
            self._show_feedback("Checklist reset for this lab.")
        self._update_progress()
