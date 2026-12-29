# Privacy policy / Πολιτική απορρήτου

Budget Animal keeps the spending log on the device that runs it. This note says what is stored, and what the app does not do.

## English

**Who is responsible.** Whoever installs and runs Budget Animal is the controller of the data on their device. The default app has no account. Optional cloud sync, when the person who hosts the app turns it on, stores one copy per signed-in account.

**What is stored.** Euro amounts as integer cents, category names, optional notes, night dates, optional night and month limits, optional per-category month limits, language, notification preference, optional counters after a clear yes, an optional PIN hash, and an optional encryption key. Each record has a UUID `id` and a UTC `updated_at` timestamp. If cloud sync is used, the account email is handled by Supabase Auth.

**Where it is stored.** On the computer or phone that runs the app, in a JSON file. The file can be encrypted with Fernet. A `.bak` copy of the last good file sits beside it. A hosted web session keeps a separate file per browser on the machine that runs the Python process. Optional cloud sync uploads that JSON document to the configured Supabase project.

**Counters and GDPR Article 9.** A tally of drinks, cigarettes, or similar can be health-related. Counters stay **off** until you give a clear yes. The app records the UTC time of that consent. You can withdraw consent in Settings in one tap. Counters then hide, and the tallies are deleted. The copy never encourages drinking or smoking.

**Share cards.** A 9:16 card may show category percentages, a spending-style title, a comment, and counters only if you tick that box. It never shows euro amounts, `€`, or `EUR`.

**No telemetry.** The app does not include analytics, ads, remote crash reporters, or tracking pixels. An uncaught error can write a local crash log beside the store. Amounts, PINs, and similar values are stripped from that log.

**Your rights.**
- Access and portability (Arts. 15 and 20): Settings → Export my data writes JSON and CSV on this device.
- Erasure (Art. 17): Settings → Delete all data, after typing `DELETE` or `ΔΙΑΓΡΑΦΗ`, removes the store, backup, exports, share cards, UI preferences, PIN hash, encryption key, crash log, and, if cloud sync is signed in, the cloud copy.
- Restore: Settings → Restore from backup reads a JSON export. A damaged file is refused and the current log is left unchanged.
- Withdrawal of consent (Art. 7): Settings → Withdraw counters consent.

**Security.** Optional PIN (PBKDF2-SHA256, 600,000 iterations), optional encryption at rest, restrictive file permissions on POSIX systems, and logs that omit amounts, notes, and PINs.

**Contact.** Use the issue tracker of the repository that ships this app. There is no separate data-protection mailbox, because no service receives personal data.

## Ελληνικά

**Ποιος ευθύνεται.** Όποιος εγκαθιστά και τρέχει το Budget Animal είναι υπεύθυνος για τα δεδομένα στη συσκευή του. Η προεπιλογή δεν έχει λογαριασμό. Ο προαιρετικός συγχρονισμός, αν τον ανοίξει όποιος φιλοξενεί την εφαρμογή, κρατά ένα αντίγραφο ανά συνδεδεμένο λογαριασμό.

**Τι αποθηκεύεται.** Ποσά σε ευρώ ως ακέραια λεπτά, ονόματα κατηγοριών, προαιρετικές σημειώσεις, ημερομηνίες, προαιρετικά όρια νύχτας και μήνα, προαιρετικά όρια ανά κατηγορία, γλώσσα, ειδοποιήσεις, προαιρετικοί μετρητές μετά από καθαρό ναι, προαιρετικό hash PIN και προαιρετικό κλειδί κρυπτογράφησης. Κάθε εγγραφή έχει UUID `id` και UTC `updated_at`.

**Πού αποθηκεύεται.** Στη συσκευή που τρέχει την εφαρμογή, σε αρχείο JSON. Το αρχείο μπορεί να κρυπτογραφηθεί με Fernet. Δίπλα μένει αντίγραφο `.bak` του τελευταίου καλού αρχείου. Μια φιλοξενούμενη συνεδρία web κρατά χωριστό αρχείο ανά browser στον υπολογιστή που τρέχει την Python. Ο προαιρετικός συγχρονισμός ανεβάζει αυτό το JSON στο ρυθμισμένο έργο Supabase.

**Μετρητές και άρθρο 9 GDPR.** Μετρήσεις ποτών, τσιγάρων ή παρόμοιων μπορεί να είναι δεδομένα υγείας. Οι μετρητές μένουν **κλειστοί** μέχρι να πεις καθαρά ναι. Καταγράφεται η ώρα UTC αυτής της συγκατάθεσης. Μπορείς να την αποσύρεις από τις Ρυθμίσεις με ένα πάτημα. Τότε οι μετρητές κρύβονται και τα σύνολα διαγράφονται. Τα κείμενα δεν ενθαρρύνουν ποτό ή κάπνισμα.

**Κάρτα κοινοποίησης.** Η κάρτα 9:16 μπορεί να δείχνει ποσοστά κατηγοριών, τίτλο ύφους, σχόλιο και μετρητές μόνο αν το επιλέξεις. Δεν δείχνει ποτέ ποσά, `€` ή `EUR`.

**Χωρίς τηλεμετρία.** Δεν υπάρχουν analytics, διαφημίσεις, απομακρυσμένες αναφορές σφαλμάτων ή ιχνηλάτες. Ένα απρόσμενο σφάλμα μπορεί να γράψει τοπικό αρχείο δίπλα στο αρχείο εξόδων. Ποσά, PIN και παρόμοιες τιμές αφαιρούνται από αυτό το αρχείο.

**Δικαιώματα.**
- Πρόσβαση και φορητότητα (άρθρα 15 και 20): Ρυθμίσεις → Εξαγωγή δεδομένων γράφει JSON και CSV στη συσκευή.
- Διαγραφή (άρθρο 17): Ρυθμίσεις → Διαγραφή όλων, αφού γράψεις `DELETE` ή `ΔΙΑΓΡΑΦΗ`, σβήνει το αρχείο, το αντίγραφο, τις εξαγωγές, τις κάρτες, τις προτιμήσεις, το hash του PIN, το κλειδί, το αρχείο σφαλμάτων και, αν υπάρχει σύνδεση νέφους, το αντίγραφο εκεί.
- Επαναφορά: Ρυθμίσεις → Επαναφορά από αντίγραφο διαβάζει εξαγωγή JSON. Κατεστραμμένο αρχείο απορρίπτεται και το τρέχον αρχείο μένει ως έχει.
- Απόσυρση συγκατάθεσης (άρθρο 7): Ρυθμίσεις → Απόσυρση συγκατάθεσης μετρητών.

**Ασφάλεια.** Προαιρετικό PIN (PBKDF2-SHA256, 600.000 επαναλήψεις), προαιρετική κρυπτογράφηση, περιοριστικά δικαιώματα αρχείων σε POSIX και αρχεία καταγραφής χωρίς ποσά, σημειώσεις ή PIN.

**Επικοινωνία.** Χρησιμοποίησε το issue tracker του αποθετηρίου που διαθέτει την εφαρμογή. Δεν υπάρχει ξεχωριστό γραμματοκιβώτιο, γιατί καμία υπηρεσία δεν λαμβάνει προσωπικά δεδομένα.
