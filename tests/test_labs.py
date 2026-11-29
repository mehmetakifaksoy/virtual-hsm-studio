from __future__ import annotations

import json
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from softhsm_studio.application.labs import LAB_CATALOG, LabService
from softhsm_studio.infrastructure.lab_progress import MAX_PROGRESS_BYTES, ProgressStorageError


def test_progress_round_trip_and_reset_affects_only_selected_lab(tmp_path: Path) -> None:
    path = tmp_path / "learning" / "progress.json"
    first, second = LAB_CATALOG[:2]
    service = LabService(path)
    assert service.progress_warning == ""
    assert not path.exists()
    service.set_step_completed(first.id, first.steps[0].id, True)
    service.set_step_completed(second.id, second.steps[0].id, True)

    reopened = LabService(path)
    assert reopened.completed_steps(first.id) == {first.steps[0].id}
    assert reopened.completed_steps(second.id) == {second.steps[0].id}
    reopened.reset_lab(first.id)

    final = LabService(path)
    assert final.completed_steps(first.id) == frozenset()
    assert final.completed_steps(second.id) == {second.steps[0].id}
    record = json.loads(path.read_text(encoding="utf-8"))
    assert record == {
        "schema_version": 1,
        "completed_steps": {second.id: [second.steps[0].id]},
    }


def test_unchecking_a_step_is_persisted(tmp_path: Path) -> None:
    path = tmp_path / "progress.json"
    lab = LAB_CATALOG[0]
    service = LabService(path)
    service.set_step_completed(lab.id, lab.steps[0].id, True)
    service.set_step_completed(lab.id, lab.steps[0].id, False)
    assert not LabService(path).completed_steps(lab.id)


@pytest.mark.parametrize(
    ("lab_id", "step_id", "value"),
    [
        ("unknown", "prepare-workspace", True),
        ("provider-setup", "unknown", True),
        ("provider-setup", "prepare-workspace", "yes"),
    ],
)
def test_unknown_identifiers_and_non_boolean_progress_are_rejected(
    tmp_path: Path, lab_id: str, step_id: str, value: object,
) -> None:
    path = tmp_path / "progress.json"
    service = LabService(path)
    with pytest.raises(ValueError):
        service.set_step_completed(lab_id, step_id, value)
    assert not path.exists()
    assert not service.completed_steps("provider-setup")


@pytest.mark.parametrize(
    "raw",
    [
        b"{not-json",
        b'{"schema_version": 2, "completed_steps": {}}',
        b'{"schema_version": true, "completed_steps": {}}',
        b'{"schema_version": 1, "completed_steps": {}, "pin": "do-not-import"}',
        b'{"schema_version": 1, "completed_steps": {"unknown-lab": []}}',
        b'{"schema_version": 1, "completed_steps": {"provider-setup": ["unknown-step"]}}',
        b'{"schema_version": 1, "schema_version": 1, "completed_steps": {}}',
        b" " * (MAX_PROGRESS_BYTES + 1),
    ],
)
def test_invalid_or_newer_progress_is_preserved_and_never_silently_overwritten(
    tmp_path: Path, raw: bytes,
) -> None:
    path = tmp_path / "progress.json"
    path.write_bytes(raw)
    service = LabService(path)
    lab = LAB_CATALOG[0]
    assert service.progress_warning
    assert not service.completed_steps(lab.id)
    with pytest.raises(ProgressStorageError):
        service.set_step_completed(lab.id, lab.steps[0].id, True)
    with pytest.raises(ProgressStorageError):
        service.reset_lab(lab.id)
    assert not service.completed_steps(lab.id)
    assert path.read_bytes() == raw


def test_failed_atomic_save_preserves_disk_and_memory_progress(tmp_path: Path, monkeypatch) -> None:
    path = tmp_path / "progress.json"
    lab = LAB_CATALOG[0]
    service = LabService(path)
    service.set_step_completed(lab.id, lab.steps[0].id, True)
    before = path.read_bytes()

    def fail_replace(source, destination):
        raise PermissionError("test failure")

    monkeypatch.setattr("softhsm_studio.infrastructure.lab_progress.os.replace", fail_replace)
    with pytest.raises(ProgressStorageError, match="could not be saved"):
        service.set_step_completed(lab.id, lab.steps[1].id, True)
    assert service.completed_steps(lab.id) == {lab.steps[0].id}
    assert path.read_bytes() == before
    assert sorted(item.name for item in tmp_path.iterdir()) == ["progress.json"]


def test_sample_creation_never_overwrites_existing_data(tmp_path: Path) -> None:
    path = tmp_path / "sample.txt"
    assert LabService.create_sample(path) == path
    data = path.read_bytes()
    assert b"disposable training data" in data
    with pytest.raises(FileExistsError):
        LabService.create_sample(path)
    assert path.read_bytes() == data


@pytest.fixture
def signed_files(tmp_path: Path) -> tuple[Path, Path, Path]:
    # A local test key tests the independent verifier; it does not simulate an HSM operation.
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    document = tmp_path / "document.txt"
    signature = tmp_path / "document.sig"
    public = tmp_path / "public.pem"
    document.write_bytes(b"Laboratory verification example")
    signature.write_bytes(private.sign(document.read_bytes(), padding.PKCS1v15(), hashes.SHA256()))
    public.write_bytes(private.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo,
    ))
    return document, signature, public


def test_signature_check_is_real_and_does_not_mark_learning_progress(
    tmp_path: Path, signed_files: tuple[Path, Path, Path],
) -> None:
    progress = tmp_path / "progress.json"
    service = LabService(progress)
    assert service.verify_signature(*signed_files) is True
    document, signature, public = signed_files
    document.write_bytes(b"Changed laboratory document")
    assert service.verify_signature(document, signature, public) is False
    assert not progress.exists()
    assert all(not service.completed_steps(lab.id) for lab in LAB_CATALOG)


def test_wrong_rsa_public_key_and_modified_signature_report_invalid(
    signed_files: tuple[Path, Path, Path],
) -> None:
    document, signature, public = signed_files
    original_public = public.read_bytes()
    other = rsa.generate_private_key(public_exponent=65537, key_size=2048).public_key()
    public.write_bytes(other.public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo,
    ))
    assert LabService.verify_signature(document, signature, public) is False
    public.write_bytes(original_public)
    signature.write_bytes(b"A deliberately changed signature")
    assert LabService.verify_signature(document, signature, public) is False


def test_unreadable_or_invalid_inputs_are_errors_not_tamper_results(
    signed_files: tuple[Path, Path, Path],
) -> None:
    document, signature, public = signed_files
    public.write_text("This is not a public-key PEM", encoding="utf-8")
    with pytest.raises(ValueError):
        LabService.verify_signature(document, signature, public)
    with pytest.raises(FileNotFoundError):
        LabService.verify_signature(document.with_name("missing.txt"), signature, public)
    with pytest.raises(ValueError, match="regular document"):
        LabService.verify_signature(document.parent, signature, public)


@pytest.mark.parametrize("index,limit", [(0, 16 * 1024 * 1024), (1, 16 * 1024), (2, 64 * 1024)])
def test_signature_check_rejects_oversized_inputs_before_parsing(
    signed_files: tuple[Path, Path, Path], index: int, limit: int,
) -> None:
    with signed_files[index].open("wb") as stream:
        stream.truncate(limit + 1)
    with pytest.raises(ValueError, match="size limit"):
        LabService.verify_signature(*signed_files)
