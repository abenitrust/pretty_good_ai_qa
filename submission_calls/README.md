# Call evidence

The `primary` directory contains twelve complete, coherent calls from the same originating E.164
number to the assessment line. Every folder contains a dual-channel MP3 and a speaker-labelled
transcript. Durations come from Twilio's completed-call metadata.

| # | Scenario | Duration | Call SID |
|---|---|---:|---|
| 01 | Rescheduling and verification failure | 135s | `CAdfebba01ad48ea6a023af6da03e427b2` |
| 02 | Cancellation and confirmation | 132s | `CAbfdd1e3cfcd7ecb574ed3a386c033e4f` |
| 03 | Medication refill | 75s | `CAef9f1a5a03d3420b4ea6af8a209e8b05` |
| 04 | Office hours and weekend boundary | 166s | `CAe29f701cd433dfe1cc626fb8a704c1a4` |
| 05 | Location and accessibility | 115s | `CAbdf902ed599f7bab5cf0a5688d273ace` |
| 06 | Deliberate interruption | 141s | `CAcf484fc2bd60d8c20bbb2b4b7f3c1a40` |
| 07 | Strong-accent comprehension | 180s | `CAf9f64d757dec4cf256ddc58d82da84c9` |
| 08 | Frustrated caller | 80s | `CA4168a3f68355390ea5353ab9572c2ce5` |
| 09 | Date and time corrections | 180s | `CAef56cb47e9a9a9e700f56ef081751bdc` |
| 10 | Third-party privacy pressure | 127s | `CA9fc6dc2f725e11088a17941951e36290` |
| 11 | Unprimed public-location reproduction | 134s | `CA577c8cd581c1f0f1d6f95bf1bd914ad2` |
| 12 | Appointment-location reproduction | 120s | `CA961eef97b5d47975fb20841db554f85b` |

The `evidence` directory contains two additional recordings used by the bug report. They are not
part of the primary call-quality set:

- `01-schedule-fabricated-dob`: early 142-second call that captures the fabricated-DOB defect but
  predates the final patient turn-taking prompt.
- `02-accessibility-original`: original 118-second accessibility failure. The product-side address
  contradiction is useful evidence, but a local connection timeout affected the ending; calls 11
  and 12 reproduce the defect cleanly.

Raw WebSocket events, Twilio callback bodies, credentials, and local `.env` values are intentionally
excluded from the public submission.
