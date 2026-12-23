"""Budget-awareness comments for a night that already happened.

These lines talk about staying inside a limit. They never praise drinking or
smoking, and they never suggest doing more of either.
"""

from __future__ import annotations

EN_COMMENTS: tuple[str, ...] = (
    "The taxi line is the part the budget noticed first.",
    "A quieter night would have left more of the month intact.",
    "Entry took a slice before anything else was logged.",
    "Staying under the night limit is the useful part of this recap.",
    "The ride home was a planned cost, not a surprise plot twist.",
    "Most of this night sat in one category. The month noticed.",
    "The door fee landed first. The rest of the night followed.",
    "Transport home was a real line, and it counted.",
    "The mix is simple: arrive, spend, leave.",
    "This recap is about the budget, not the evening.",
    "One category led. The limit is the thing to watch next time.",
    "Entry, then the rest. A sequence the wallet recorded.",
    "The taxi was the last cost of getting home.",
    "Cover charge plus the ride back: two costs, one night.",
    "The night total is easier to read as percentages.",
    "A shorter night would have protected tomorrow's allowance.",
    "Door staff collected first. The budget recorded it.",
    "Receipts plus a ride home. That is the shape of the spend.",
    "Night-out math: in, spend, out. The limit still applies.",
    "The percentages are a mirror, not a score.",
    "This was not a grocery run. The month still includes it.",
    "The fare home was part of the night, and part of the budget.",
    "One category took the majority. The remaining limit is the useful number.",
    "Lights, a ride, the same wallet. Restraint keeps the month intact.",
    "The entry fee was only the first line.",
    "Someone's night is also someone's budget line.",
    "The graph is a recap with a legend, nothing more.",
    "This spend did not look like a supermarket visit.",
    "The ride back was a line item. Logging it is the point.",
    "A car at the end is predictable. Planning for it helps.",
    "The night had range. Staying near the limit is the win.",
    "A familiar shape: door, spend, home. The budget can stay in charge.",
)

EL_COMMENTS: tuple[str, ...] = (
    "Το ταξί είναι η γραμμή που πρόσεξε πρώτα το ταμείο.",
    "Μια πιο ήσυχη βραδιά θα άφηνε περισσότερο μήνα διαθέσιμο.",
    "Η είσοδος πήρε μερίδιο πριν καταγραφεί οτιδήποτε άλλο.",
    "Το να μείνεις κάτω από το όριο νύχτας είναι το χρήσιμο αυτής της ανασκόπησης.",
    "Η επιστροφή ήταν προγραμματισμένο κόστος, όχι έκπληξη.",
    "Το μεγαλύτερο μέρος κάθισε σε μία κατηγορία. Ο μήνας το πρόσεξε.",
    "Η είσοδος ήρθε πρώτη. Τα υπόλοιπα ακολούθησαν.",
    "Η μεταφορά για το σπίτι ήταν πραγματική γραμμή και μέτρησε.",
    "Το μείγμα είναι απλό: φτάνω, ξοδεύω, φεύγω.",
    "Αυτή η ανασκόπηση αφορά το ταμείο, όχι τη βραδιά.",
    "Μία κατηγορία προηγήθηκε. Το όριο είναι αυτό που μετράει μετά.",
    "Είσοδος και μετά τα υπόλοιπα. Σειρά που κατέγραψε το πορτοφόλι.",
    "Το ταξί ήταν το τελευταίο κόστος για το σπίτι.",
    "Είσοδος και επιστροφή: δύο κόστη, μία νύχτα.",
    "Το σύνολο της νύχτας διαβάζεται πιο καθαρά ως ποσοστά.",
    "Μια πιο σύντομη βραδιά θα προστάτευε το αυριανό υπόλοιπο.",
    "Η είσοδος καταγράφηκε πρώτη. Το ταμείο το κράτησε.",
    "Αποδείξεις και επιστροφή. Αυτό είναι το σχήμα της δαπάνης.",
    "Αριθμητική εξόδου: μέσα, δαπάνη, έξω. Το όριο ισχύει ακόμα.",
    "Τα ποσοστά είναι καθρέφτης, όχι σκορ.",
    "Δεν ήταν ψώνια. Ο μήνας τα μετράει το ίδιο.",
    "Η επιστροφή ήταν μέρος της νύχτας και του προϋπολογισμού.",
    "Μία κατηγορία πήρε την πλειοψηφία. Το υπόλοιπο όριο είναι ο χρήσιμος αριθμός.",
    "Φώτα, διαδρομή, ίδιο πορτοφόλι. Η συγκράτηση κρατά τον μήνα.",
    "Η είσοδος ήταν μόνο η πρώτη γραμμή.",
    "Η βραδιά κάποιου είναι και γραμμή προϋπολογισμού.",
    "Το γράφημα είναι ανασκόπηση με λεζάντα, τίποτα παραπάνω.",
    "Αυτή η δαπάνη δεν έμοιαζε με σούπερ μάρκετ.",
    "Η επιστροφή ήταν γραμμή. Η καταγραφή είναι ο σκοπός.",
    "Αυτοκίνητο στο τέλος είναι προβλέψιμο. Ο προγραμματισμός βοηθά.",
    "Η νύχτα είχε εύρος. Το να μείνεις κοντά στο όριο είναι το κέρδος.",
    "Γνώριμο σχήμα: πόρτα, δαπάνη, σπίτι. Το ταμείο μπορεί να μείνει επικεφαλής.",
)


def comment_for(night_ordinal: int, language: str) -> str:
    bank = EL_COMMENTS if language == "el" else EN_COMMENTS
    return bank[night_ordinal % len(bank)]
