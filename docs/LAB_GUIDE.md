# HSM & PKCS#11 Labs — first learning path

This guide follows the six exercises in the **HSM & PKCS#11 Labs** page. Use
SoftHSM2 with disposable data to learn token preparation, RSA key generation,
detached signing and independent verification.

The Labs screen is development-branch functionality. Existing published alpha
installers do not include it automatically; run the updated branch from source
using [the README instructions](../README.md#run-from-source) until a corresponding
release is built and validated. The three existing applications remain Studio,
Key Manager and Sign & Verify.

## Prepare an isolated workspace

Use Windows x64, the supported source environment, and a separately installed
trusted x64 SoftHSM2 PKCS#11 module. A clean-machine version matrix is still a
pilot deliverable; no universal installation guarantee is implied.

**Virtual HSM is a metadata simulator and cannot sign.** Select the real SoftHSM
module for this path. Use newly chosen lab PINs and newly generated lab keys.
Keep production data and existing token stores outside the exercise.

For a dedicated token store, start a PowerShell session and create a fresh
workspace. Choose a new folder name for a new run; the script refuses reuse.

```powershell
$labRoot = Join-Path $env:LOCALAPPDATA "VirtualHsmStudio-LabKit\pilot-01"
if (Test-Path -LiteralPath $labRoot) {
    throw "This workspace already exists. Choose a new lab folder name."
}
$labTokens = Join-Path $labRoot "tokens"
New-Item -ItemType Directory -Path $labTokens -Force | Out-Null
$labConfig = Join-Path $labRoot "softhsm2.conf"
$labTokenPath = $labTokens.Replace('\', '/')
$labConfiguration = @"
directories.tokendir = $labTokenPath
objectstore.backend = file
log.level = ERROR
slots.removable = false
"@
[System.IO.File]::WriteAllText(
    $labConfig, $labConfiguration, [System.Text.UTF8Encoding]::new($false)
)
$env:SOFTHSM2_CONF = $labConfig
```

Launch Studio from this same shell so it inherits `SOFTHSM2_CONF`. Use the virtual
environment installed from this checkout. For example:

```powershell
Start-Process -FilePath "$env:USERPROFILE\hsm-env\Scripts\python.exe" `
    -ArgumentList @("-m", "softhsm_studio")
```

Launch any separately opened companion applications from the same prepared shell,
changing the module to `softhsm_studio.key_manager` or `softhsm_studio.sign_app`.
For a later session, set `SOFTHSM2_CONF` to the existing lab configuration before
launching; do not rerun the new-workspace script or initialize the token again.

## Use the Labs page

Select a lab, read its current step, perform the action and compare the result
with **Expected result**. Check **I completed this step (self-reported)** when
you have observed it. Progress records known lab/step IDs locally; it does not
store your PINs, keys, documents or selected file paths.

**Create sample file…** writes harmless exercise text to a new file of your
choice and refuses to overwrite an existing file. **Check signature…** performs
actual RSA signature verification using the three files you select. It does not
automatically certify or complete the checklist.

**Reset this lab…** resets only that lab's progress after confirmation. It does
not delete tokens, keys or exercise files. If progress cannot be saved, resolve
the visible storage issue before relying on it to survive an application restart.

On Windows the checklist is stored at
`%LOCALAPPDATA%\VirtualHsmStudio\labs\progress.json`; on Linux it is under
`~/.local/share/virtual-hsm-studio/labs/progress.json`. If an unreadable or newer
record is reported, close the app and preserve that file under a different name
before restarting to create fresh progress. Do not edit a token store to repair
a checklist issue.

## Lab 1 — connect a PKCS#11 provider

1. Open **Providers**, choose the module action and select your trusted SoftHSM2
   x64 DLL explicitly. Avoid **Start Demo** for the signing path.
2. Wait for connection to finish, then open **Slots/Tokens**.
3. Confirm that the provider is SoftHSM and inspect the available slots.

**Expected:** a connected PKCS#11 provider and a slot available for initialization.
You have loaded the software provider; no hardware protection boundary is claimed.

**If blocked:** check x64 compatibility, the provider installation and module path.
Close the apps and confirm they inherit the same `SOFTHSM2_CONF`. See
[Windows troubleshooting](WINDOWS_POC.md) before repeating connection attempts.

## Lab 2 — prepare a disposable token

1. Select an uninitialized slot in the dedicated lab store.
2. Choose **Initialize Token**, enter a recognizable lab label and choose SO/USER
   PINs for this exercise. Do not put PINs in labels or identifiers.
3. Refresh and identify the initialized token by its label. SoftHSM can reassign
   the slot ID after initialization.

**Expected:** the newly labeled token is initialized and selectable.
The SO PIN controls administration; the USER PIN is used for the key/signing steps.

**If blocked:** never reinitialize an existing token to fix a login problem. If
token creation succeeded but USER PIN setup failed, follow the displayed recovery
instruction with the SoftHSM administration utility. Avoid repeated PIN guesses.

## Lab 3 — generate and reopen an RSA key

1. Select the prepared token and open its key manager, or connect the standalone
   Key Manager to the same module and token.
2. Open **Generate Key**, choose **RSA-2048**, enter a new descriptive key label
   and your lab USER PIN, then generate once.
3. Enter the USER PIN again and choose **Login / Show Keys** when necessary.
4. Observe the public/private key objects and matching ID. Close and reopen the
   tool using the same lab configuration, reconnect and list the keys again.

**Expected:** the same key pair remains in the SoftHSM token after reopening.
The application requests sensitive, non-extractable private keys; this is a
provider policy, not evidence of physical hardware isolation.

**If blocked:** check the token label and configuration before creating another
key. Public-only visibility can mean the session has not authenticated.

## Lab 4 — create a detached signature

1. Use **Create sample file…** and save a new disposable text file.
2. Keep the SoftHSM provider connected in Studio and select the prepared token.
3. Choose **Open signing dialog** in Labs, enter USER PIN and **Load RSA Signing Keys**.
4. Select the key by label/ID, choose the sample document, enter USER PIN again
   and choose **Sign File**.
5. Save the matching public key as a new `.pem` file when prompted, then use
   **Save Signature…** to save the binary `.sig` file to a different destination.
   Save both outputs before closing the signing dialog; its transient result is
   discarded on close. If an output was missed, repeat the signing step.

**Expected:** the original document, its detached signature and its public key
are three separate files. Signing reports that the produced signature was checked.
Only public key material is exported. Keep the original document unchanged.

The standalone Sign & Verify application remains an alternative: connect it to
the same module/token and choose **Sign with Selected Token…**.

**If blocked:** the provider must advertise `SHA256_RSA_PKCS` and the private key
must permit signing. A key pair created in Virtual HSM mode is not usable here.

## Lab 5 — verify independently

1. Choose **Check signature…** in Labs, or **Verify File Signature…** in the
   standalone application. Verification requires no HSM connection or PIN.
2. Select the unchanged original document, its `.sig`, then its matching public `.pem`.
3. Read the result before marking the exercise complete.

**Expected:** **VALID**. The selected signature matches those document bytes and
that RSA public key. The result does not validate a person's identity, a certificate
chain, revocation or a timestamp. It is not a PDF/PAdES signature.

**If blocked:** **INVALID** means a cryptographic mismatch. **Verification could
not run** means the inputs could not be checked; correct the input problem first.
Check that the PEM contains an RSA public key and that the document is within 16 MiB.

## Lab 6 — observe a controlled failure

1. First obtain **VALID** for the original files from Lab 5.
2. Make a new copy of the document and change one character in the copy.
3. Check that changed copy with the original signature and public key.
4. Recheck the original document with the same signature and public key.

**Expected:** the changed copy is **INVALID**, while the original remains **VALID**.
This demonstrates that the signature is bound to the exact document bytes.
An input-read error is not a successful tamper-detection result.

For the final in-app step, generate a second lab RSA key pair and export its
public PEM using the signing dialog. Repeat verification of the original
document/signature with that other public key: it should produce **INVALID**.
Return to the original public key to restore **VALID**. Renaming an unchanged
public-key file does not change the key and should not cause failure.

## Record and repeat

Record which step failed and the non-sensitive error category when reporting a
problem. Use the disposable sample to reproduce it. Keep PINs, private material
and complete token stores out of screenshots and issue attachments.

To repeat the lessons with the same data, reset checklist progress and reconnect
to the existing token. To create an independent run, use a new workspace and new
labels. Preserve the previous workspace until you intentionally choose to remove it.

For algorithm and provider limitations, see [the signing guide](SIGNING_GUIDE.md)
and [the security model](../SECURITY.md). For release and commercial milestones,
see [the product plan](LAB_PRODUCT_PLAN.md).
