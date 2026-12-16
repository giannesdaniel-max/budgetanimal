"""Snark for a night that already happened.

These lines roast the shape of the night. They never praise drinking or
smoking, and they never suggest doing more of either.
"""

from __future__ import annotations

EN_COMMENTS: tuple[str, ...] = (
    "The taxi line item has entered the chat.",
    "Drinks did the talking. The receipt took notes.",
    "Entry was the cover charge. The rest was the plot.",
    "A quiet night would have cost less. This was not that.",
    "The ride home cost about as much as the personality.",
    "Mostly glasses, very little grocery shop.",
    "The door took its cut before the bar did.",
    "You funded a small transport company and called it a night.",
    "The mix says: arrive, spend, leave by car.",
    "Nothing here looks like a supermarket. The night agrees.",
    "Drinks led. Everything else followed the tab.",
    "Entry, then drinks. A sequence with opinions.",
    "The taxi knew the address. That is not a compliment.",
    "This night had a cover charge and a commute.",
    "The bar tab did not come alone.",
    "A lot of glasses for one evening.",
    "The door staff ate first. Classic.",
    "You left a trail of receipts and a taxi.",
    "Nightlife math: in, round, out.",
    "The percentages are doing stand-up.",
    "Not a balanced diet. A balanced stagger, maybe.",
    "The night had a fare home built in.",
    "Drinks took the majority. Democracy, but expensive.",
    "Club lighting, taxi lighting, same wallet.",
    "The entry fee was the trailer. The tab was the film.",
    "Someone's night, someone's fuel receipt.",
    "The graph is a roast with a legend.",
    "You did not accidentally buy oat milk.",
    "The ride back was not a metaphor. It was a line item.",
    "Glasses up front. A car at the end. Predictable, pricey.",
    "The night had range. The budget noticed.",
    "A familiar shape: door, drink, home on four wheels.",
)

EL_COMMENTS: tuple[str, ...] = (
    "Το ταξί μπήκε στη συζήτηση μόνο του.",
    "Τα ποτά μιλούσαν. Η απόδειξη κρατούσε σημειώσεις.",
    "Η είσοδος ήταν το εισιτήριο. Τα υπόλοιπα ήταν η πλοκή.",
    "Μια ήσυχη βραδιά θα κόστιζε λιγότερο. Αυτή δεν ήταν.",
    "Η επιστροφή κόστισε περίπου όσο η διάθεση.",
    "Κυρίως ποτήρια, καθόλου σούπερ μάρκετ.",
    "Η πόρτα πήρε το μερίδιό της πριν το μπαρ.",
    "Χρηματοδότησες μια μικρή εταιρεία μεταφορών.",
    "Το μείγμα λέει: φτάνω, ξοδεύω, φεύγω με αυτοκίνητο.",
    "Τίποτα εδώ δεν μοιάζει με ψώνια. Η νύχτα συμφωνεί.",
    "Τα ποτά οδηγούσαν. Ο λογαριασμός ακολουθούσε.",
    "Είσοδος και μετά ποτά. Σειρά με άποψη.",
    "Το ταξί ήξερε τη διεύθυνση. Δεν είναι κομπλιμέντο.",
    "Η βραδιά είχε είσοδο και μετακίνηση.",
    "Ο λογαριασμός του μπαρ δεν ήρθε μόνος του.",
    "Πολλά ποτήρια για ένα βράδυ.",
    "Η είσοδος έφαγε πρώτη. Κλασικό.",
    "Άφησες αποδείξεις και ένα ταξί πίσω σου.",
    "Αριθμητική νύχτας: μέσα, γύρος, έξω.",
    "Τα ποσοστά κάνουν stand-up.",
    "Όχι ισορροπημένη διατροφή. Ισορροπημένο τρικλίσμα, ίσως.",
    "Η επιστροφή ήταν μέσα στο πρόγραμμα, και στον λογαριασμό.",
    "Τα ποτά πήραν την πλειοψηφία. Ακριβή δημοκρατία.",
    "Φώτα κλαμπ, φώτα ταξί, ίδιο πορτοφόλι.",
    "Η είσοδος ήταν το τρέιλερ. Ο λογαριασμός η ταινία.",
    "Η βραδιά κάποιου, η απόδειξη βενζίνης κάποιου άλλου.",
    "Το γράφημα είναι ειρωνεία με λεζάντα.",
    "Δεν αγόρασες κατά λάθος γάλα βρόμης.",
    "Η διαδρομή της επιστροφής δεν ήταν μεταφορά. Ήταν γραμμή.",
    "Ποτήρια μπροστά, αυτοκίνητο στο τέλος. Προβλέψιμο και αλμυρό.",
    "Η νύχτα είχε εύρος. Το ταμείο το πρόσεξε.",
    "Γνώριμο σχήμα: πόρτα, ποτό, σπίτι με τέσσερις ρόδες.",
)


def comment_for(night_ordinal: int, language: str) -> str:
    bank = EL_COMMENTS if language == "el" else EN_COMMENTS
    return bank[night_ordinal % len(bank)]
