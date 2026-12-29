# Record of processing activities (GDPR Art. 30 summary)

This is a short Art. 30-style record for a local-first app. It is not a filing with a supervisory authority.

| Field | Record |
| --- | --- |
| Controller | The natural person who runs Budget Animal on their device |
| Processor | None. No hosted backend processes the data |
| Purposes | Personal spending log, optional night/month limits, optional consented counters, optional share card without amounts |
| Categories of data subjects | The device owner |
| Categories of personal data | Expense amounts, categories, notes, dates, limits, language, optional health-related counters after Art. 9 consent, optional PIN hash |
| Special category data | Counter tallies, only after explicit consent; off by default |
| Recipients | None by default. A share card leaves the device only when the person shares it, and the card has no money amounts |
| Transfers outside the EEA | None. Data stays on the device |
| Retention | Until the person deletes a round, withdraws counter consent, or erases all data |
| Security measures | Atomic writes, `.bak` recovery, POSIX `0700`/`0600` where supported, optional Fernet encryption, optional PIN with lockout, input validation, no amount/note/PIN logging |
| Sub-processors | None |
| Automated decisions | None |
| Telemetry | Optional on-device usage counts, off by default. No upload. |

Greek summary: Τα δεδομένα μένουν στη συσκευή. Δεν υπάρχει εκτελών την επεξεργασία. Οι μετρητές είναι ειδική κατηγορία και ανοίγουν μόνο με ρητή συγκατάθεση. Η διαγραφή και η εξαγωγή γίνονται από τις Ρυθμίσεις.
