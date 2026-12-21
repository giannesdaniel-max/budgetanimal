# Privacy policy / Πολιτική απορρήτου

Budget Animal is a local-first spending log. This notice describes what the app stores and what it never does.

## English

**Who is responsible.** The person who installs and runs Budget Animal is the controller of the data on their device. There is no Budget Animal server, account, or company inbox that receives expenses.

**What is stored.** Euro amounts as integer cents, category names, optional notes, night dates, optional night and month limits, optional per-category month limits, language, notification preference, optional counters after explicit consent, an optional PIN hash, and an optional encryption key. Records carry a UUID `id` and a UTC `updated_at` timestamp.

**Where it is stored.** On the computer or phone that runs the app, in a JSON file (optionally encrypted with Fernet). A `.bak` copy of the last good file is kept beside it. Nothing is uploaded.

**Counters and GDPR Article 9.** Drink, cigarette, or similar tallies can be health-related. They stay **off** until you give a clear yes. The app records the UTC time of that consent. You can withdraw consent in Settings in one tap; counters hide and the tallies are deleted. The copy never encourages drinking or smoking.

**Share cards.** A 9:16 card may show category percentages, a spending-style title, a comment, and counters only if you tick that box. It never shows euro amounts, `€`, or `EUR`.

**No telemetry.** The app does not include analytics, ads, crash reporters, or tracking pixels.

**Your rights.**
- Access and portability (Arts. 15 and 20): Settings → Export my data writes JSON and CSV on this device.
- Erasure (Art. 17): Settings → Delete all data, after typing `DELETE` or `ΔΙΑΓΡΑΦΗ`, removes the store, backup, PIN hash, and encryption key.
- Withdrawal of consent (Art. 7): Settings → Withdraw counters consent.

**Security.** Optional PIN (PBKDF2-SHA256, 600,000 iterations), optional encryption at rest, restrictive file permissions on POSIX systems, and logs that omit amounts, notes, and PINs.

**Contact.** Use the repository issue tracker for the project that ships this app. There is no separate data-protection mailbox because no personal data is received by a service.

## Ελληνικά

**Ποιος ευθύνεται.** Όποιος εγκαθιστά και τρέχει το Budget Animal είναι υπεύθυνος για τα δεδομένα στη συσκευή του. Δεν υπάρχει διακομιστής, λογαριασμός ή εταιρικό γραμματοκιβώτιο που να λαμβάνει έξοδα.

**Τι αποθηκεύεται.** Ποσά σε ευρώ ως ακέραια λεπτά, ονόματα κατηγοριών, προαιρετικές σημειώσεις, ημερομηνίες, προαιρετικά όρια, γλώσσα, ειδοποιήσεις, προαιρετικοί μετρητές μετά από ρητή συγκατάθεση, προαιρετικό hash PIN και προαιρετικό κλειδί κρυπτογράφησης. Κάθε εγγραφή έχει UUID `id` και UTC `updated_at`.

**Πού αποθηκεύεται.** Στη συσκευή που τρέχει την εφαρμογή, σε αρχείο JSON (προαιρετικά κρυπτογραφημένο με Fernet). Δίπλα μένει αντίγραφο `.bak`. Τίποτα δεν ανεβαίνει.

**Μετρητές και άρθρο 9 GDPR.** Μετρήσεις ποτών, τσιγάρων ή παρόμοιων μπορεί να είναι δεδομένα υγείας. Μένουν **κλειστές** μέχρι να πεις καθαρά ναι. Καταγράφεται η ώρα UTC. Μπορείς να αποσύρεις τη συγκατάθεση από τις Ρυθμίσεις με ένα πάτημα· οι μετρητές κρύβονται και τα σύνολα διαγράφονται. Τα κείμενα δεν ενθαρρύνουν ποτό ή κάπνισμα.

**Κάρτα κοινοποίησης.** Η κάρτα 9:16 δείχνει ποσοστά κατηγοριών, τίτλο ύφους, σχόλιο και μετρητές μόνο αν το επιλέξεις. Δεν δείχνει ποτέ ποσά, `€` ή `EUR`.

**Χωρίς τηλεμετρία.** Δεν υπάρχουν analytics, διαφημίσεις ή ιχνηλάτες.

**Δικαιώματα.**
- Πρόσβαση και φορητότητα (άρθρα 15 και 20): Ρυθμίσεις → Εξαγωγή δεδομένων γράφει JSON και CSV στη συσκευή.
- Διαγραφή (άρθρο 17): Ρυθμίσεις → Διαγραφή όλων, αφού γράψεις `DELETE` ή `ΔΙΑΓΡΑΦΗ`.
- Απόσυρση συγκατάθεσης (άρθρο 7): Ρυθμίσεις → Απόσυρση συγκατάθεσης μετρητών.

**Ασφάλεια.** Προαιρετικό PIN, προαιρετική κρυπτογράφηση, περιοριστικά δικαιώματα αρχείων σε POSIX και αρχεία καταγραφής χωρίς ποσά, σημειώσεις ή PIN.

**Επικοινωνία.** Χρησιμοποίησε το issue tracker του αποθετηρίου. Δεν υπάρχει ξεχωριστό γραμματοκιβώτιο, γιατί καμία υπηρεσία δεν λαμβάνει προσωπικά δεδομένα.
