# Privacy policy / Πολιτική απορρήτου

Budget Animal keeps the spending log on the device that runs it. This note says what is stored, and what the app does not do.

## English

**Who is responsible.** Whoever installs and runs Budget Animal is the controller of the data on their device. There is no Budget Animal server, no account, and no company inbox that receives expenses.

**What is stored.** Euro amounts as integer cents, category names, optional notes, night dates, optional night and month limits, optional per-category month limits, language, notification preference, optional counters after a clear yes, an optional PIN hash, and an optional encryption key. Each record has a UUID `id` and a UTC `updated_at` timestamp.

**Where it is stored.** On the computer or phone that runs the app, in a JSON file. The file can be encrypted with Fernet. A `.bak` copy of the last good file sits beside it. Nothing is uploaded.

**Counters and GDPR Article 9.** A tally of drinks, cigarettes, or similar can be health-related. Counters stay **off** until you give a clear yes. The app records the UTC time of that consent. You can withdraw consent in Settings in one tap. Counters then hide, and the tallies are deleted. The copy never encourages drinking or smoking.

**Share cards.** A 9:16 card may show category percentages, a spending-style title, a comment, and counters only if you tick that box. It never shows euro amounts, `€`, or `EUR`.

**Usage counts.** Optional usage counts stay **off** until you turn them on in Settings. If you opt in, the app keeps a short on-device tally of coarse events such as opens, expenses logged, recap, and share card. Those counts never include amounts, notes, or PINs. Nothing is uploaded. Turning the switch off deletes the tally. There are no ads, crash reporters, or tracking pixels.

**Your rights.**
- Access and portability (Arts. 15 and 20): Settings → Export my data writes JSON and CSV on this device.
- Erasure (Art. 17): Settings → Delete all data, after typing `DELETE` or `ΔΙΑΓΡΑΦΗ`, removes the store, backup, UI preferences, PIN hash, and encryption key.
- Restore: Settings → Restore from backup reads a JSON export. A damaged file is refused and the current log is left unchanged.
- Withdrawal of consent (Art. 7): Settings → Withdraw counters consent.

**Security.** Optional PIN (PBKDF2-SHA256, 600,000 iterations), optional encryption at rest, restrictive file permissions on POSIX systems, and logs that omit amounts, notes, and PINs.

**Contact.** Use the issue tracker of the repository that ships this app. There is no separate data-protection mailbox, because no service receives personal data.

## Ελληνικά

**Ποιος ευθύνεται.** Όποιος εγκαθιστά και τρέχει το Budget Animal είναι υπεύθυνος για τα δεδομένα στη συσκευή του. Δεν υπάρχει διακομιστής, λογαριασμός ή εταιρικό γραμματοκιβώτιο που να λαμβάνει έξοδα.

**Τι αποθηκεύεται.** Ποσά σε ευρώ ως ακέραια λεπτά, ονόματα κατηγοριών, προαιρετικές σημειώσεις, ημερομηνίες, προαιρετικά όρια νύχτας και μήνα, προαιρετικά όρια ανά κατηγορία, γλώσσα, ειδοποιήσεις, προαιρετικοί μετρητές μετά από καθαρό ναι, προαιρετικό hash PIN και προαιρετικό κλειδί κρυπτογράφησης. Κάθε εγγραφή έχει UUID `id` και UTC `updated_at`.

**Πού αποθηκεύεται.** Στη συσκευή που τρέχει την εφαρμογή, σε αρχείο JSON. Το αρχείο μπορεί να κρυπτογραφηθεί με Fernet. Δίπλα μένει αντίγραφο `.bak` του τελευταίου καλού αρχείου. Τίποτα δεν ανεβαίνει.

**Μετρητές και άρθρο 9 GDPR.** Μετρήσεις ποτών, τσιγάρων ή παρόμοιων μπορεί να είναι δεδομένα υγείας. Οι μετρητές μένουν **κλειστοί** μέχρι να πεις καθαρά ναι. Καταγράφεται η ώρα UTC αυτής της συγκατάθεσης. Μπορείς να την αποσύρεις από τις Ρυθμίσεις με ένα πάτημα. Τότε οι μετρητές κρύβονται και τα σύνολα διαγράφονται. Τα κείμενα δεν ενθαρρύνουν ποτό ή κάπνισμα.

**Κάρτα κοινοποίησης.** Η κάρτα 9:16 μπορεί να δείχνει ποσοστά κατηγοριών, τίτλο ύφους, σχόλιο και μετρητές μόνο αν το επιλέξεις. Δεν δείχνει ποτέ ποσά, `€` ή `EUR`.

**Μετρήσεις χρήσης.** Οι προαιρετικές μετρήσεις μένουν **κλειστές** μέχρι να τις ανοίξεις στις Ρυθμίσεις. Αν συναινέσεις, η εφαρμογή κρατά σε αυτή τη συσκευή ένα σύντομο σύνολο γεγονότων όπως ανοίγματα, καταχωρίσεις, ανασκόπηση και κάρτα. Δεν περιλαμβάνουν ποσά, σημειώσεις ή PIN. Τίποτα δεν ανεβαίνει. Το κλείσιμο διαγράφει το σύνολο. Δεν υπάρχουν διαφημίσεις, αναφορές σφαλμάτων ή ιχνηλάτες.

**Δικαιώματα.**
- Πρόσβαση και φορητότητα (άρθρα 15 και 20): Ρυθμίσεις → Εξαγωγή δεδομένων γράφει JSON και CSV στη συσκευή.
- Διαγραφή (άρθρο 17): Ρυθμίσεις → Διαγραφή όλων, αφού γράψεις `DELETE` ή `ΔΙΑΓΡΑΦΗ`, σβήνει το αρχείο, το αντίγραφο, τις προτιμήσεις, το hash του PIN και το κλειδί κρυπτογράφησης.
- Επαναφορά: Ρυθμίσεις → Επαναφορά από αντίγραφο διαβάζει εξαγωγή JSON. Κατεστραμμένο αρχείο απορρίπτεται και το τρέχον αρχείο μένει ως έχει.
- Απόσυρση συγκατάθεσης (άρθρο 7): Ρυθμίσεις → Απόσυρση συγκατάθεσης μετρητών.

**Ασφάλεια.** Προαιρετικό PIN (PBKDF2-SHA256, 600.000 επαναλήψεις), προαιρετική κρυπτογράφηση, περιοριστικά δικαιώματα αρχείων σε POSIX και αρχεία καταγραφής χωρίς ποσά, σημειώσεις ή PIN.

**Επικοινωνία.** Χρησιμοποίησε το issue tracker του αποθετηρίου που διαθέτει την εφαρμογή. Δεν υπάρχει ξεχωριστό γραμματοκιβώτιο, γιατί καμία υπηρεσία δεν λαμβάνει προσωπικά δεδομένα.
