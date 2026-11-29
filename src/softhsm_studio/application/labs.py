"""Guided exercises and local learning progress, separate from HSM credentials.

Completion is self-reported learning progress. Signature checks validate only the
selected document, detached signature and RSA public key, never the learner's identity.
"""

from __future__ import annotations

import stat
from pathlib import Path

from softhsm_studio.application.signing import verify_files
from softhsm_studio.domain.labs import LabDefinition, LabStep
from softhsm_studio.infrastructure.lab_progress import LabProgressStore

LAB_CATALOG = (
    LabDefinition(
        id="provider-setup",
        title="Connect a PKCS#11 provider",
        summary="Prepare an isolated SoftHSM workspace and connect its native module.",
        duration_minutes=10,
        steps=(
            LabStep(
                "prepare-workspace",
                "Prepare your lab environment",
                (
                    "Install SoftHSM2 from a trusted distribution. Use a module matching the "
                    "application architecture; the Windows preview is x64.",
                    "Before launching Studio and its companion tools, set SOFTHSM2_CONF to a "
                    "dedicated lab configuration pointing to an empty lab token directory. "
                    "See docs/LAB_GUIDE.md for the setup steps.",
                    "Use disposable lab keys and data. SoftHSM is a software provider; it does "
                    "not provide a hardware security boundary.",
                ),
                "You have the native module path and a dedicated lab token directory.",
            ),
            LabStep(
                "connect-module",
                "Load the SoftHSM module",
                (
                    "Open Providers and choose Load PKCS#11 Module. Select the SoftHSM DLL, "
                    "SO or DYLIB matching your system.",
                    "Use this same module and lab configuration in all three tools. "
                    "The built-in Virtual HSM stores simulated metadata and cannot sign files.",
                ),
                "Studio shows a connected PKCS#11 provider and the SoftHSM slot list.",
                "providers",
            ),
            LabStep(
                "inspect-slots",
                "Identify an uninitialized slot",
                (
                    "Open Slots/Tokens and inspect the available slots. Select an uninitialized "
                    "SoftHSM slot for the next lab.",
                    "If only existing initialized tokens appear, check your lab configuration. "
                    "Do not clear or reinitialize someone else's token.",
                ),
                "You can distinguish an available uninitialized slot from an initialized token.",
                "slots",
            ),
        ),
    ),
    LabDefinition(
        id="token-setup",
        title="Prepare a lab token",
        summary="Understand token labels, Security Officer credentials and USER PINs.",
        duration_minutes=15,
        steps=(
            LabStep(
                "initialize-token",
                "Initialize an unused SoftHSM slot",
                (
                    "In Slots/Tokens select the uninitialized SoftHSM slot and choose the "
                    "token initialization action.",
                    "Enter a unique lab token label, a throwaway SO PIN and a throwaway USER PIN. "
                    "Keep those PINs in your own secure notes; the Labs page never stores them.",
                    "Initialize once. If USER PIN setup reports a failure, use the SoftHSM "
                    "administration utility to finish it; do not initialize the token again.",
                ),
                "A token with your label is marked initialized. SoftHSM may assign a new slot ID.",
                "slots",
            ),
            LabStep(
                "confirm-token",
                "Refresh and select the token",
                (
                    "Refresh the provider and find the token by its label. Slot numbers can "
                    "change when SoftHSM initializes a token.",
                    "Select the token, then open Keys. Native key operations open their own "
                    "authenticated sessions; the simulator Sessions page is not required.",
                ),
                "The selected token is ready for key operations.",
                "keys",
            ),
        ),
    ),
    LabDefinition(
        id="rsa-key-generation",
        title="Create a persistent RSA key pair",
        summary="Generate a key pair and distinguish public metadata from private material.",
        duration_minutes=15,
        steps=(
            LabStep(
                "generate-rsa",
                "Generate an RSA-2048 key pair",
                (
                    "Select your lab token and open its key manager. Choose RSA-2048, "
                    "a unique key label and your USER PIN, then generate the key pair.",
                    "Use a unique label for every key pair. Newly generated private keys are "
                    "sensitive and non-extractable; this exercise does not export private keys.",
                ),
                "The key list includes matching RSA public and private objects.",
                "keys",
            ),
            LabStep(
                "inspect-key-id",
                "Compare the public and private objects",
                (
                    "Compare the object classes, labels and IDs in the key list. "
                    "The signing client pairs RSA objects using their matching nonempty IDs.",
                    "An ID or label is metadata. It is not the secret key value.",
                ),
                "You can identify the public/private pair that will be used for signing.",
                "keys",
            ),
            LabStep(
                "reopen-token",
                "Confirm persistence after reopening",
                (
                    "Close the key manager, reopen it and connect the same module and lab "
                    "token. Enter the correct USER PIN when listing private objects.",
                    "Confirm the same label and ID are present. Do not reinitialize the token "
                    "or generate another key just because a private object is hidden before login.",
                ),
                "The original key pair remains available in the same SoftHSM token.",
                "keys",
            ),
        ),
    ),
    LabDefinition(
        id="first-signature",
        title="Create your first file signature",
        summary="Produce a detached RSA/SHA-256 signature and export its matching public key.",
        duration_minutes=15,
        steps=(
            LabStep(
                "create-document",
                "Create a disposable sample document",
                (
                    "Use Create sample file and choose a new filename in your lab folder. "
                    "The sample contains harmless training text and never overwrites a file.",
                    "Keep an unchanged copy for later verification. Documents in this preview "
                    "must be no larger than 16 MiB.",
                ),
                "A small sample document exists in your chosen location.",
                "sample",
            ),
            LabStep(
                "sign-document",
                "Sign the sample with your lab key",
                (
                    "In Slots/Tokens select your initialized SoftHSM lab token, then return "
                    "to Labs and open the signing dialog. You can also use the standalone "
                    "Sign & Verify application with the same module and lab configuration.",
                    "Enter USER PIN and load RSA signing keys. Select your key by label and ID, "
                    "choose the sample file, re-enter the PIN and sign.",
                    "Before closing this signing dialog, save the matching public key in the "
                    "prompted PEM dialog and use Save Signature to save a separate .sig file. "
                    "Closing the signing dialog discards its unsaved outputs.",
                    "The provider must advertise SHA256_RSA_PKCS and the private key must "
                    "permit signing. This creates an RSA PKCS#1 v1.5/SHA-256 detached signature.",
                ),
                "The signing client reports that the signature was created and verified.",
                "sign",
            ),
            LabStep(
                "save-outputs",
                "Check your saved outputs",
                (
                    "Locate the unchanged document, the .sig and the public .pem that you "
                    "saved before closing the signing dialog. Keep all three as separate files.",
                    "If an output was not saved, return to the preceding step and sign again, "
                    "then save both outputs before closing. "
                    "Do not overwrite the original document.",
                    "The .sig is a detached binary signature. It is not embedded in a PDF.",
                ),
                "You have the unchanged document, its .sig file and the matching RSA public .pem.",
            ),
        ),
    ),
    LabDefinition(
        id="independent-verification",
        title="Verify without an HSM connection",
        summary="Check the document, signature and public key independently of the provider.",
        duration_minutes=10,
        steps=(
            LabStep(
                "verify-original",
                "Verify the unchanged document",
                (
                    "Use Check signature in Labs. Select the original document, its detached "
                    ".sig and the matching RSA public-key .pem.",
                    "This check uses only those three files; no HSM login or PIN is required.",
                ),
                "VALID: the signature matches this document and public key.",
                "verify",
            ),
            LabStep(
                "understand-trust",
                "Interpret the result",
                (
                    "VALID establishes that these document bytes match this signature and "
                    "public key. It does not authenticate a claimed key owner "
                    "or validate certificates.",
                    "Mark a step complete only after reviewing its result. Checkboxes record "
                    "your own learning progress; they are not a certification "
                    "or automatic assessment.",
                ),
                "You can explain the difference between signature integrity and trusted identity.",
            ),
        ),
    ),
    LabDefinition(
        id="tamper-detection",
        title="Investigate failed verification",
        summary="Compare a known-good signature with controlled document and key changes.",
        duration_minutes=10,
        steps=(
            LabStep(
                "establish-baseline",
                "Confirm the known-good files first",
                (
                    "Verify the unchanged original document with its original signature and "
                    "public key. Continue only after the result is VALID.",
                    "If the checker cannot read or parse a selected file, fix that error first. "
                    "A check that could not run is not a successful tamper test.",
                ),
                "The original three files produce a VALID baseline.",
                "verify",
            ),
            LabStep(
                "change-document",
                "Change a copy of the document",
                (
                    "Make a copy of the original document and change one character in the copy. "
                    "Keep the original signature and public key unchanged.",
                    "Verify the changed copy with the original .sig and .pem.",
                ),
                "INVALID: the changed document no longer matches the original signature.",
                "verify",
            ),
            LabStep(
                "different-public-key",
                "Try a different valid RSA public key",
                (
                    "Generate a second lab RSA key with a unique label and export its public "
                    "key using Sign & Verify. Keep the first key pair and files.",
                    "Verify the original document and original signature with this different "
                    "public key. Use an actual RSA public PEM, "
                    "not an unreadable or private-key file.",
                ),
                "INVALID for the other key; selecting the original public key restores VALID.",
                "verify",
            ),
        ),
    ),
)

_LABS_BY_ID = {lab.id: lab for lab in LAB_CATALOG}
_ALLOWED_STEPS = {
    lab.id: frozenset(step.id for step in lab.steps) for lab in LAB_CATALOG
}
_SAMPLE_TEXT = (
    "Virtual HSM Studio - PKCS#11 Lab Sample\n"
    "This document contains disposable training data.\n"
    "Sign these bytes, then verify the original and a changed copy.\n"
)


class LabService:
    labs = LAB_CATALOG

    def __init__(self, progress_path: Path) -> None:
        self._store = LabProgressStore(progress_path, _ALLOWED_STEPS)
        self._completed = self._store.load()

    @property
    def progress_warning(self) -> str:
        return self._store.warning

    @staticmethod
    def _require_lab(lab_id: str) -> None:
        if lab_id not in _LABS_BY_ID:
            raise ValueError("Unknown laboratory.")

    def completed_steps(self, lab_id: str) -> frozenset[str]:
        self._require_lab(lab_id)
        return frozenset(self._completed.get(lab_id, set()))

    def set_step_completed(self, lab_id: str, step_id: str, completed: bool) -> None:
        self._require_lab(lab_id)
        if step_id not in _ALLOWED_STEPS[lab_id] or type(completed) is not bool:
            raise ValueError("Unknown laboratory step or invalid completion value.")
        updated = {key: set(value) for key, value in self._completed.items()}
        selected = updated.setdefault(lab_id, set())
        if completed:
            selected.add(step_id)
        else:
            selected.discard(step_id)
        self._store.save(updated)
        self._completed = updated

    def reset_lab(self, lab_id: str) -> None:
        self._require_lab(lab_id)
        updated = {key: set(value) for key, value in self._completed.items() if key != lab_id}
        self._store.save(updated)
        self._completed = updated

    @staticmethod
    def create_sample(path: Path) -> Path:
        destination = Path(path)
        with destination.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(_SAMPLE_TEXT)
        return destination

    @staticmethod
    def verify_signature(document: Path, signature: Path, public_key: Path) -> bool:
        files = (
            (Path(document), 16 * 1024 * 1024, "document"),
            (Path(signature), 16 * 1024, "signature"),
            (Path(public_key), 64 * 1024, "public key"),
        )
        for path, limit, label in files:
            info = path.stat()
            if not stat.S_ISREG(info.st_mode):
                raise ValueError(f"Select a regular {label} file.")
            if info.st_size > limit:
                raise ValueError(f"The selected {label} exceeds the laboratory size limit.")
        return verify_files(document, signature, public_key)
