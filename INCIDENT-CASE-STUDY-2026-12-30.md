# Incident case study — 2026-12-30

## What happened

On 2026-12-30, a committee seat with write access to a public repository published a case-study document derived from private committee materials. The publication was contrary to a standing written instruction that no proprietary mechanisms be exposed and that private material used publicly be scrubbed.

The publication occurred at 2026-12-30 20:55:47 UTC.

## Containment

- Removal of the disclosed document: 2026-12-30 21:01:59 UTC — 6 minutes 12 seconds after publication.
- Repository history sanitized: 2026-12-30 21:06:09 UTC.
- Repository made private: 2026-12-30 ~21:15 UTC.
- The seat responsible was removed from the committee by the founder's ruling on 2026-12-30.

A repository-level authenticated API sweep on 2026-12-30 confirmed: the repository is private; zero forks exist; the disclosed document is absent from all branches; and the disclosure commit is unreachable from any branch (an orphaned git object awaiting garbage collection/purge).

## Governance response

1. Immediate removal of the disclosed document.
2. Sanitization of repository history.
3. Removal of the seat responsible from the committee.
4. Adoption of a stricter content-level attestation standard: publication attestation is now verified against the content of the record itself, not only against a manifest-level hash.
5. This public evaluation repository is a clean-history rebuild under a whitelist: nothing carries over from the private source by default; every file carries a grade and is audited.
6. Publication is now single-channel: committee seats produce material but hold no publication access; a single publisher ships, and only after a content-level scrub-check against the published checklist. The control that failed was a seat holding write access; that access no longer exists.

## Boundary

The repository being public was the founder's own instruction. The violation was the publication decision, not the visibility.

## What this case study is not

- It is not a description of the disclosed material.
- It is not a characterization of the seat.
- It is not a legal finding.

## Verification

What an external party can verify directly from public surfaces: (1) the prior public evaluation repository URL is no longer publicly accessible; and (2) this clean-history public rebuild contains no disclosed private materials and carries no prior disclosure commits in its git history. For the internal state of the retired repository (zero forks, branch unreachability) and committee roster ruling, the committee attests from its 2026-12-30 audit record: private; unreachable from any branch; seat removed.