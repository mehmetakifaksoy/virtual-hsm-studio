# HSM & PKCS#11 Lab Kit — product plan

## Purpose

Build a repeatable learning product around Virtual HSM Studio: help an engineer
prepare a software PKCS#11 provider, create an RSA key, sign a file, verify it,
and explain why a changed file fails verification.

The first commercial hypothesis is that a tested setup, clear exercises and
bounded expert assistance save enough learning time to justify a purchase.
This hypothesis needs paying-user evidence; existing code is not proof of demand.

## First customer and outcome

| Customer | Immediate job | Observable outcome |
| --- | --- | --- |
| Engineer new to HSM/PKI | Understand tokens, keys and signing without buying hardware | Completes the six exercises and explains public/private key roles |
| PKCS#11 integration developer | Establish a working reference before connecting an application | Produces a detached signature and verifies it independently |
| Technical trainer or small engineering team | Run a reproducible introductory workshop | Participants complete the same workflow in separate lab workspaces |

Start with one supported Windows x64 and SoftHSM2 combination. Record the actual
versions after clean-machine testing. Hardware-specific support is a separate
validation and service scope.

## Product boundaries

The first product teaches the existing RSA PKCS#1 v1.5/SHA-256 workflow. It uses
disposable data and a dedicated SoftHSM token store. SoftHSM provides real
software cryptography; the Virtual HSM provider simulates metadata and cannot sign.

The initial package does not require live Cloud KMS, durable envelope encryption,
payment HSM commands, certificate identity validation or production HSM certification.
Existing offline BYOK and transient-KEK demonstrations retain their documented scope.
See [the security model](../SECURITY.md).

## Community and commercial offering

| Offering | Proposed contents | Commercial status |
| --- | --- | --- |
| Community | Existing applications, source, public guides and initial guided Labs screen | Apache-2.0 project; available independently of a purchase |
| Individual Lab Kit | Verified setup instructions, original short lessons, exercise files, solutions and a troubleshooting workbook | Proposed paid package; not yet available |
| Guided setup / workshop | Lab Kit plus an explicitly scoped setup or training session | Proposed paid pilot service |
| Team teaching pack | Instructor notes, workshop schedule and content usage terms for a classroom | Consider after successful team pilots |

**USD 79 is an initial individual-package price hypothesis**, not a market price,
sales forecast or committed release price. Record willingness to purchase and
actual paid orders separately from free downloads and expressions of interest.

Code and documentation committed to this repository remain under its existing
[Apache-2.0 license](../LICENSE). A future separately distributed original training
pack must state its own content terms and preserve the rights associated with
included open-source components. There is no license-key system or payment gate
in the current implementation.

The paid pack should add measurable convenience and teaching value beyond the
public guide. Collect evidence about which setup help, examples and explanations
customers actually use before expanding it.

## Milestones and completion evidence

| Milestone | Scope | Evidence required to complete it |
| --- | --- | --- |
| M0 — guided learning foundation | Six in-app guides, step progress, sample creation and actual file-signature checking | Reviewed changes, automated interaction/persistence tests and visible end-to-end demo |
| M1 — reproducible Windows pilot | One documented Windows/SoftHSM combination, native key/sign flow, restart and packaging checks | Clean-machine checklist, exact versions and reproducible results |
| M2 — five paid pilot customers | Clearly scoped package, product demonstration, purchase/delivery route and bounded support | Five paid pilots plus recorded completion and support outcomes |
| M3 — repeatable individual package | Original videos, corrected content, onboarding and support boundaries | New users complete the workflow without a live walkthrough |
| M4 — team expansion | Instructor pack and scoped workshops | Paid team demand and acceptable delivery effort |

M0 is the current development scope. The Labs implementation and this plan are
development-preview work available on `main`; existing published installers do not acquire these
features automatically. Release binaries require their own build and validation.
M1–M4 remain planned until their evidence is recorded. No sales, video course,
payment integration or production-readiness result is implied by this document.

## First pilot learning loop

1. Complete a clean installation and the six-lab path with the candidate build.
2. Prepare a short real application demo and a precise list of included outcomes.
3. Invite suitable engineers to a scoped pilot; track free feedback separately.
4. Observe where each participant needs help, without collecting their keys or PINs.
5. Fix the most frequent blocker and repeat the workflow with the next participant.
6. Review paid demand, completion and support effort before adding a major feature.

The owner handles customer contact and commercial terms. No outreach or payment
collection is performed by the application.

## Initial decision thresholds

These are proposed product decisions, not statistical proof of a market:

- Reach five paid pilot customers before investing in a broad course catalogue.
- Aim for at least four of those five to finish the core signing and tamper exercise
  without a live walkthrough after receiving the setup guide.
- Track installation time and first-success time; use observed results to set a
  credible onboarding target before publishing any time-to-complete promise.
- Aim for a median of at most 30 minutes of included support per individual pilot
  during its first seven days. Adjust scope or pricing if the service cost is higher.
- Resolve reproducible data-loss, incorrect-result and installation-blocking defects
  before widening distribution.

If customers pay but cannot finish, prioritize usability and instructions. If they
finish but do not pay, revisit the audience, package value and price. If they pay
and finish but require extensive help, improve setup or sell that assistance as
an explicit service. New features should address a repeated observed need.

## Minimal pilot record

Use anonymous participant IDs and a manually maintained aggregate record:

| Field | What to record |
| --- | --- |
| Participant and environment | Anonymous ID; Windows, application and provider versions |
| Purchase | Free evaluation / paid pilot, offering and actual amount |
| Completion | Last completed lab; original VALID and modified-file INVALID observed |
| Effort | Installation minutes, learning minutes and support minutes |
| Blocker | Sanitized issue category and reproducible steps using disposable data |
| Next decision | Fix, clarify, scope separately, or retain for a later milestone |

Do not request private keys, PINs, production documents or customer token stores.
In-app checkboxes are self-reported progress. File verification proves only the
selected document/signature/public-key relationship, not course attendance,
identity or professional competence. The application adds no analytics service.

## Delivery and maintenance

Keep a small supported-environment matrix with actual test evidence. Version the
lessons alongside the application, keep a regression exercise for each solved
setup issue, and state which package/version a customer receives.

Define support channels, included time, response expectations and update terms
before accepting the first paid pilot. Hardware/vendor integration and customer
infrastructure work need a separate scope. Review support effort after each cohort.

The next engineering priority after M0 is M1's real Windows/SoftHSM validation.
Then improve the largest measured onboarding obstacle before extending algorithms,
providers or cloud integrations.
