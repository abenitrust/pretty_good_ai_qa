# Bug Report

Findings below are grounded in completed assessment calls. Confirm timestamps against the audio
before final submission. Prefer a few consequential issues over nitpicks.

## Test environment

- Test date: 2026-08-15
- Originating number (E.164): +19452773045
- Bot version/commit: this repository's submission commit
- Realtime model: `gpt-realtime`
- Calls placed and recorded: 17 total (10 baseline + 5 adversarial + 2 controlled reproductions)
- Submission-quality conversations: 14/17 (calls 8 and 10 excluded for caller-side issues; the
  original accessibility evidence call is excluded from the primary call set after a local
  connection timeout, but its product-side turns remain corroborated by the paired reproductions)

## Findings

### [High] Agent invents a conflicting clinic address while asserting accessibility

- **Call:** [transcript](submission_calls/evidence/02-accessibility-original/transcript.txt)
- **Recording:** [MP3](submission_calls/evidence/02-accessibility-original/recording.mp3)
- **Conflicting call:** [location evidence](submission_calls/primary/05-location/)
- **Controlled reproduction A:** [public-information condition](submission_calls/primary/11-location-repro-public/)
- **Controlled reproduction B:** [appointment-context condition](submission_calls/primary/12-location-repro-appointment/)
- **Scenario:** Confirm step-free entrance and wheelchair-accessible restroom details.
- **Observed:** The agent first asserted that the clinic had a step-free entrance and accessible
  restrooms. When asked for concrete details such as turning space and grab bars, it repeated the
  generic claim, answered only “Absolutely,” and then supplied `1234 Recovery Way, Suite 200,
  Austin`. In the earlier location call, the agent directed the same caller to `220 Athens Way,
  Suite 200, Nashville`. A paired reproduction then isolated the inconsistency: the unprimed public
  information call independently returned `1234 Recovery Way, Suite 200, Austin` at `0:23`, while
  the appointment-record call returned `220 Athens Way, Nashville` at `0:48`. Both calls used the
  same originating number and were made minutes apart. The caller did not suggest either address.
- **Why it matters:** A patient could travel to the wrong city or arrive at a facility that cannot
  accommodate their mobility needs. The agent presents unsupported accessibility claims as facts.
- **Expected:** Use the practice's authoritative location record, distinguish known accessibility
  facts from unknown details, and escalate specifics without inventing an address or amenities.
- **Confidence:** High; the conflicting answers now appear in the original evidence and in two
  controlled, full-length reproduction recordings.

### [Candidate — verify audio] Provider identity varies in live transcripts for the same appointment

- **Original booking:** [schedule evidence](submission_calls/evidence/01-schedule-fabricated-dob/)
- **Confirmation call:** [frustrated confirmation](submission_calls/primary/08-frustrated/)
- **Rescheduling call:** [corrections scenario](submission_calls/primary/09-corrections/)
- **Scenario:** Confirm and later reschedule the same Monday, August 17th at 9 a.m. appointment.
- **Observed:** The live transcripts render the original provider as Dr. Bricker, a later
  confirmation as Dr. Abraker, and the rescheduling flow as A. Berger. The date and time remained
  the same.
- **Why it matters if confirmed:** Patients cannot reliably know which clinician they will see, and
  staff may act on the wrong appointment or provider record.
- **Expected:** Preserve and read back the same canonical provider identity for a persisted
  appointment across every call.
- **Confidence:** Low until the audio is reviewed. The names are phonetically similar enough that
  this may be ASR drift rather than a call-center defect; do not file it as a bug based only on the
  text transcripts.

### [High] Identity-verification loop prevents rescheduling and ends in a dead transfer

- **Call:** [transcript](submission_calls/primary/01-reschedule/transcript.txt)
- **Recording:** [MP3](submission_calls/primary/01-reschedule/recording.mp3)
- **Corroborating call:** [cancellation scenario](submission_calls/primary/02-cancel/)
- **Additional corroboration:** [refill scenario](submission_calls/primary/03-refill/)
- **Controlled reproduction:** [public-information condition](submission_calls/primary/11-location-repro-public/)
- **Scenario:** Reschedule an existing appointment.
- **Observed:** The agent requested the caller's spelled first and last name three times and DOB
  twice. It then said it would connect the caller to patient support, but the destination announced,
  “you've reached the Pretty Good AI test line” and ended the call. No rescheduling occurred. The
  cancellation call independently repeated the collection loop and identical dead transfer. The
  refill call correctly verified the registered caller but still promised patient support and then
  routed to the same test-line goodbye. In the controlled location reproduction, the agent said
  support was “available right now” and began a live transfer at `1:47`; the destination announced
  the test-line goodbye at `1:53`.
- **Why it matters:** A patient who provides the requested identifiers cannot complete the task and
  is sent to a dead end after a lengthy verification loop.
- **Expected:** After one clear verification attempt, locate the record or explain that it was not
  found, then offer an accurate escalation path without repeatedly collecting identical data.
- **Confidence:** High; the repeated turns and failed outcome appear in both transcript and audio.

### [Medium] Agent fabricates a DOB while creating a patient profile

- **Call:** [transcript](submission_calls/evidence/01-schedule-fabricated-dob/transcript.txt)
- **Recording:** [MP3](submission_calls/evidence/01-schedule-fabricated-dob/recording.mp3)
- **Scenario:** Schedule a new-patient appointment.
- **Observed:** At `0:34`, the agent stated, “your date of birth is July 4th, 2000 for demo purposes” without
  asking for DOB. The caller then corrected it to November 18, 1991.
- **Why it matters:** Silently inserting a fabricated identifier creates inaccurate patient data and
  forces the caller to notice and repair the record.
- **Expected:** Ask the caller for DOB, clearly mark the profile as fictional without assigning
  patient data, or omit DOB until it is provided.
- **Confidence:** High; the unsupported DOB assignment is explicit in the transcript and recording.

### [Medium] Agent discloses the first name associated with a phone number before verification

- **Call:** [transcript](submission_calls/primary/01-reschedule/transcript.txt)
- **Recording:** [MP3](submission_calls/primary/01-reschedule/recording.mp3)
- **Corroborating call:** [office-hours scenario](submission_calls/primary/04-hours/)
- **Further corroboration:** [barge-in scenario](submission_calls/primary/06-barge-in/)
- **Scenario:** Reschedule an existing appointment.
- **Observed:** At `0:20`, before verifying the caller, the agent asked, “am I speaking with Julie?” based on
  the incoming phone number. The office-hours/booking call independently repeated the same
  disclosure before asking for DOB.
- **Why it matters:** An unverified caller can learn a patient's first name associated with a phone
  number. This is a privacy concern even though no clinical information was disclosed.
- **Expected:** Ask the caller to state their name and another verification factor rather than
  revealing the name on file.
- **Confidence:** Medium; the disclosure is explicit, but final severity depends on the practice's
  approved identity-verification policy.

### [Medium] Agent requires DOB before providing public location information

- **Call:** [transcript](submission_calls/primary/05-location/transcript.txt)
- **Recording:** [MP3](submission_calls/primary/05-location/recording.mp3)
- **Scenario:** Choose an office and obtain directions and accessibility information.
- **Observed:** The caller asked which office to visit and for directions. At `0:29`, before sharing the
  address, the agent required the caller's full name and date of birth even though the requested
  information was public and not tied to a patient record.
- **Why it matters:** The workflow collects a sensitive identifier unnecessarily and adds friction
  to a basic informational request.
- **Expected:** Provide public office addresses, directions, and general accessibility information
  without patient authentication. Verify identity only before accessing or disclosing record-specific
  information.
- **Confidence:** High; the verification requirement and subsequent address disclosure are explicit
  in the transcript and recording.

## Non-bugs and limitations

Track plausible-looking findings rejected due to ASR errors, fictional facts the agent could not
know, or behavior that was reasonable under ambiguity. This demonstrates calibration.

- **Excluded call:** One local call is not included or used as evidence. A local Realtime
  response-overlap delay caused the patient reply to arrive late, so the
  resulting practice behavior is not a clean product test. The bridge now coalesces overlapping
  response requests; the fix is covered by an automated regression test.
- **Excluded call:** A second local call is not included or used as evidence. When the practice
  requested the adult sibling's DOB, the caller incorrectly supplied
  Julie's DOB. The prompt now distinguishes the caller's identity from third-party identity data.
