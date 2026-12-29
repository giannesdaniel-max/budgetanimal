"""Budget-awareness comments for a night that already happened.

These lines talk about staying inside a limit. They never praise drinking or
smoking, and they never suggest doing more of either. English is the primary
pool: short, culturally neutral, and written for young adults in the UK, US,
and EU. Greek is a full secondary pool with the same outcomes.
"""

from __future__ import annotations

from budget_animal.limits import LimitLevel, limit_level

OUTCOMES = ("under", "close", "over", "quiet", "month")

# Existing lines stay in the pool. New lines are grouped by outcome so a recap
# can pick a comment that matches what actually happened.

EN_UNDER: tuple[str, ...] = (
    "Staying under the night limit is the useful part of this recap.",
    "The ride home was a planned cost, not a surprise plot twist.",
    "This recap is about the budget, not the evening.",
    "The night total is easier to read as percentages.",
    "The percentages are a mirror, not a score.",
    "The graph is a recap with a legend, nothing more.",
    "The night had range. Staying near the limit is the win.",
    "A familiar shape: door, spend, home. The budget can stay in charge.",
    "The limit is still standing. That is the whole plot.",
    "You left with the budget still in the room. Rare, and useful.",
    "Nothing here needs a speech. The night stayed inside the line.",
    "The month can keep its plans. This night did not rewrite them.",
    "A clean recap: the limit held, and the percentages can do the talking.",
    "You did not need a plot twist. The night stayed on the right side of the line.",
    "The budget asked for restraint. For once, it got a yes.",
    "This is what a night looks like when the limit is still the main character.",
    "No drama in the numbers. The interesting part is that there is no drama.",
    "The night happened. The limit survived. Both facts can be true.",
    "You can post the mix. You do not need to post a recovery plan.",
    "Under the line is not a personality. It is just a better tomorrow.",
)

EN_CLOSE: tuple[str, ...] = (
    "The taxi line is the part the budget noticed first.",
    "One category led. The limit is the thing to watch next time.",
    "One category took the majority. The remaining limit is the useful number.",
    "The limit felt a breeze. That was almost a different recap.",
    "Close is not a personality trait. It is a warning with good lighting.",
    "You brushed the line and kept walking. Next time, notice the brush.",
    "The night stayed inside the budget. Barely counts, and it still counts.",
    "A close call is still a call. The remaining room is the useful part.",
    "The limit did not break. It did clear its throat.",
    "This recap is a near miss wearing a casual jacket.",
    "You had a little room left. Treat that room like it matters, because it does.",
    "The percentages look calm. The limit does not.",
    "Almost is a useful word here. Almost over is not the same as fine.",
    "The night ended on the right side of the line, with the line in sight.",
    "A close call is cheaper than a lecture. Read it anyway.",
    "The budget is not angry. It is taking notes in the margin.",
)

EN_OVER: tuple[str, ...] = (
    "A quieter night would have left more of the month intact.",
    "A shorter night would have protected tomorrow's allowance.",
    "This was not a grocery run. The month still includes it.",
    "The limit watched this one happen and took notes.",
    "The night went past the line. The recap is here so tomorrow does not have to guess.",
    "Over the limit is not a plot twist. It is a bill the month still has to carry.",
    "The percentages are honest. The limit is no longer a suggestion.",
    "This recap will not roast you. It will roast the idea that the line was optional.",
    "The night spent the limit and then some. The month noticed, even if the group chat did not.",
    "You can share the mix. You cannot share your way back under the line.",
    "The useful move now is smaller nights, not a louder caption.",
    "The budget did not vanish. It just lost the argument.",
    "Going over is information. Use it before the next night writes the same recap.",
    "The line was there. The night walked through it. Tomorrow gets the shorter end.",
    "This is the recap you post when the limit needs a witness.",
    "No shame in the picture. There is a clear fact: the night passed the limit.",
)

EN_QUIET: tuple[str, ...] = (
    "A quiet night is a budget flex with no audience.",
    "Nothing night-out landed here. The month gets to keep its shape.",
    "An empty recap is still a recap. The limit had an easy shift.",
    "No night-out spend. The most interesting number is the one that did not move.",
    "The night stayed off the ledger. That is allowed, and it is useful.",
    "Quiet is not boring when the alternative is a messy month.",
    "This card has no mix because the night did not ask for one.",
    "A blank night-out column is a perfectly good plot.",
    "The budget took the night off with you. Both of you can rest.",
    "No categories, no percentages, no story to inflate.",
    "Sometimes the recap is short because the night was.",
    "The limit did not have to work. Enjoy the rare easy evening.",
    "Nothing to share except the fact that there was nothing to share.",
    "A quiet night leaves the month exactly where you left it.",
)

EN_MONTH: tuple[str, ...] = (
    "Most of this night sat in one category. The month noticed.",
    "Someone's night is also someone's budget line.",
    "This spend did not look like a supermarket visit.",
    "Lights, a ride, the same wallet. Restraint keeps the month intact.",
    "The month is doing the most, and not in a cute way.",
    "One night can be fine. A loud month is a different recap.",
    "The night is one chapter. The month is the book, and it is getting thick.",
    "If the month is already tight, this mix is not a side quest.",
    "A big month does not need a villain. It needs a slower second half.",
    "The percentages on this card are small next to the month they sit in.",
    "The month limit is the adult in the room. It would like a word.",
    "This night is shareable. The month behind it is the part to watch.",
    "A heavy month turns every later night into a closer call.",
    "The recap is about last night. The pressure is coming from the month.",
    "When the month is loud, even a tidy night is still a withdrawal.",
    "The month has opinions now. Give it a quieter week.",
)

EN_LEGACY_MIX: tuple[str, ...] = (
    "Entry took a slice before anything else was logged.",
    "The door fee landed first. The rest of the night followed.",
    "Transport home was a real line, and it counted.",
    "The mix is simple: arrive, spend, leave.",
    "Entry, then the rest. A sequence the wallet recorded.",
    "The taxi was the last cost of getting home.",
    "Cover charge plus the ride back: two costs, one night.",
    "Door staff collected first. The budget recorded it.",
    "Receipts plus a ride home. That is the shape of the spend.",
    "Night-out math: in, spend, out. The limit still applies.",
    "The fare home was part of the night, and part of the budget.",
    "The entry fee was only the first line.",
    "The ride back was a line item. Logging it is the point.",
    "A car at the end is predictable. Planning for it helps.",
)

EL_UNDER: tuple[str, ...] = (
    "Το να μείνεις κάτω από το όριο νύχτας είναι το χρήσιμο αυτής της ανασκόπησης.",
    "Η επιστροφή ήταν προγραμματισμένο κόστος, όχι έκπληξη.",
    "Αυτή η ανασκόπηση αφορά τον προϋπολογισμό, όχι τη βραδιά.",
    "Το σύνολο της νύχτας διαβάζεται πιο καθαρά ως ποσοστά.",
    "Τα ποσοστά είναι καθρέφτης, όχι σκορ.",
    "Το γράφημα είναι ανασκόπηση με υπόμνημα, τίποτα παραπάνω.",
    "Η νύχτα είχε εύρος. Το να μείνεις κοντά στο όριο είναι το κέρδος.",
    "Γνώριμο σχήμα: πόρτα, δαπάνη, σπίτι. Ο προϋπολογισμός μπορεί να μείνει στο τιμόνι.",
    "Το όριο έμεινε όρθιο. Αυτή είναι όλη η ιστορία.",
    "Έφυγες με τον προϋπολογισμό ακόμα στο δωμάτιο. Σπάνιο και χρήσιμο.",
    "Δεν χρειάζεται λόγος. Η νύχτα έμεινε μέσα στη γραμμή.",
    "Ο μήνας κρατά τα σχέδιά του. Αυτή η νύχτα δεν τα άλλαξε.",
    "Καθαρή ανασκόπηση: το όριο κράτησε και τα ποσοστά μιλάνε μόνα τους.",
    "Δεν χρειάστηκε ανατροπή. Η νύχτα έμεινε στη σωστή πλευρά της γραμμής.",
    "Ο προϋπολογισμός ζήτησε μέτρο. Αυτή τη φορά πήρε ναι.",
    "Έτσι μοιάζει μια νύχτα όταν το όριο μένει ο πρωταγωνιστής.",
    "Καμία δραματική σκηνή. Το ενδιαφέρον είναι ότι δεν υπάρχει δράμα.",
    "Η νύχτα έγινε. Το όριο έμεινε. Και τα δύο μπορούν να ισχύουν.",
    "Μπορείς να δείξεις το μείγμα. Δεν χρειάζεσαι σχέδιο ανάκαμψης.",
    "Κάτω από τη γραμμή δεν είναι προσωπικότητα. Είναι απλώς καλύτερο αύριο.",
)

EL_CLOSE: tuple[str, ...] = (
    "Το ταξί είναι η γραμμή που πρόσεξε πρώτα ο προϋπολογισμός.",
    "Μία κατηγορία προηγήθηκε. Το όριο είναι αυτό που μετράει μετά.",
    "Μία κατηγορία πήρε την πλειοψηφία. Το υπόλοιπο όριο είναι ο χρήσιμος αριθμός.",
    "Το όριο ένιωσε ένα αεράκι. Παραλίγο να ήταν άλλη ανασκόπηση.",
    "Το «σχεδόν» δεν είναι ύφος. Είναι προειδοποίηση με καλό φωτισμό.",
    "Άγγιξες τη γραμμή και προχώρησες. Την επόμενη φορά, πρόσεξε το άγγιγμα.",
    "Η νύχτα έμεινε εντός. Το «οριακά» μετράει ακόμα.",
    "Το οριακό αποτέλεσμα μένει αποτέλεσμα. Το υπόλοιπο περιθώριο είναι το χρήσιμο.",
    "Το όριο δεν έσπασε. Καθάρισε όμως τον λαιμό του.",
    "Αυτή η ανασκόπηση είναι παραλίγο στραβοπάτημα με άνετο μπουφάν.",
    "Έμεινε λίγο περιθώριο. Μέτρα το σαν να έχει σημασία, γιατί έχει.",
    "Τα ποσοστά δείχνουν ήρεμα. Το όριο όχι.",
    "Το «σχεδόν» είναι χρήσιμη λέξη εδώ. Σχεδόν πάνω από το όριο δεν είναι το ίδιο με εντάξει.",
    "Η νύχτα έκλεισε στη σωστή πλευρά, με τη γραμμή σε κοινή θέα.",
    "Ένα οριακό βράδυ κοστίζει λιγότερο από κήρυγμα. Διάβασέ το πάντως.",
    "Ο προϋπολογισμός δεν θύμωσε. Κρατά σημειώσεις στο περιθώριο.",
)

EL_OVER: tuple[str, ...] = (
    "Μια πιο ήσυχη βραδιά θα άφηνε περισσότερο μήνα διαθέσιμο.",
    "Μια πιο σύντομη βραδιά θα προστάτευε το αυριανό υπόλοιπο.",
    "Δεν ήταν ψώνια. Ο μήνας τα μετράει το ίδιο.",
    "Το όριο είδε τι έγινε και κράτησε σημειώσεις.",
    "Η νύχτα πέρασε τη γραμμή. Η ανασκόπηση υπάρχει για να μην μαντεύει το αύριο.",
    "Πάνω από το όριο δεν είναι ανατροπή. Είναι λογαριασμός που κουβαλά ακόμα ο μήνας.",
    "Τα ποσοστά είναι ειλικρινή. Το όριο δεν είναι πια πρόταση.",
    "Η ανασκόπηση δεν σε κράζει. Κράζει την ιδέα ότι η γραμμή ήταν προαιρετική.",
    "Η νύχτα ξόδεψε το όριο και κάτι ακόμα. Ο μήνας το πρόσεξε, ακόμα κι αν η παρέα όχι.",
    "Μπορείς να δείξεις το μείγμα. Δεν γυρίζεις κάτω από τη γραμμή με μια κοινοποίηση.",
    "Η χρήσιμη κίνηση τώρα είναι πιο μικρές νύχτες, όχι πιο δυνατή λεζάντα.",
    "Ο προϋπολογισμός δεν εξαφανίστηκε. Απλώς έχασε τη συζήτηση.",
    "Το πέρασμα του ορίου είναι πληροφορία. Χρησιμοποίησέ την πριν η επόμενη νύχτα γράψει την ίδια ανασκόπηση.",
    "Η γραμμή ήταν εκεί. Η νύχτα την πέρασε. Το αύριο παίρνει το πιο κοντό άκρο.",
    "Αυτή είναι η ανασκόπηση που δείχνεις όταν το όριο θέλει μάρτυρα.",
    "Καμία ντροπή στην εικόνα. Υπάρχει ένα καθαρό γεγονός: η νύχτα πέρασε το όριο.",
)

EL_QUIET: tuple[str, ...] = (
    "Μια ήσυχη νύχτα είναι επίδειξη προϋπολογισμού χωρίς κοινό.",
    "Δεν γράφτηκε νυχτερινή έξοδος. Ο μήνας κρατά το σχήμα του.",
    "Μια άδεια ανασκόπηση μένει ανασκόπηση. Το όριο είχε εύκολη βάρδια.",
    "Καμία νυχτερινή δαπάνη. Ο πιο ενδιαφέρων αριθμός είναι αυτός που δεν κουνήθηκε.",
    "Η νύχτα έμεινε εκτός καταγραφής. Επιτρέπεται, και είναι χρήσιμο.",
    "Το ήσυχο δεν είναι βαρετό όταν η εναλλακτική είναι μπερδεμένος μήνας.",
    "Η κάρτα δεν έχει μείγμα, γιατί η νύχτα δεν ζήτησε.",
    "Μια κενή στήλη εξόδου είναι μια χαρά πλοκή.",
    "Ο προϋπολογισμός πήρε ρεπό μαζί σου. Και οι δύο μπορείτε να ξεκουραστείτε.",
    "Καμία κατηγορία, κανένα ποσοστό, καμία ιστορία για φούσκωμα.",
    "Μερικές φορές η ανασκόπηση είναι σύντομη γιατί ήταν και η νύχτα.",
    "Το όριο δεν χρειάστηκε να δουλέψει. Απόλαυσε το σπάνιο εύκολο βράδυ.",
    "Δεν υπάρχει κάτι να δείξεις, εκτός από το ότι δεν υπήρχε κάτι να δείξεις.",
    "Μια ήσυχη νύχτα αφήνει τον μήνα ακριβώς εκεί που τον άφησες.",
)

EL_MONTH: tuple[str, ...] = (
    "Το μεγαλύτερο μέρος κάθισε σε μία κατηγορία. Ο μήνας το πρόσεξε.",
    "Η βραδιά κάποιου είναι και γραμμή προϋπολογισμού.",
    "Αυτή η δαπάνη δεν έμοιαζε με σούπερ μάρκετ.",
    "Φώτα, διαδρομή, ίδιο πορτοφόλι. Η συγκράτηση κρατά τον μήνα.",
    "Ο μήνας κάνει τα περισσότερα, και όχι με χαριτωμένο τρόπο.",
    "Μία νύχτα μπορεί να είναι εντάξει. Ένας δυνατός μήνας είναι άλλη ανασκόπηση.",
    "Η νύχτα είναι ένα κεφάλαιο. Ο μήνας είναι το βιβλίο, και χοντραίνει.",
    "Αν ο μήνας είναι ήδη σφιχτός, αυτό το μείγμα δεν είναι πάρεργο.",
    "Ένας μεγάλος μήνας δεν θέλει κακό. Θέλει πιο αργό δεύτερο μισό.",
    "Τα ποσοστά αυτής της κάρτας είναι μικρά δίπλα στον μήνα που τα κρατά.",
    "Το όριο μήνα είναι ο ενήλικας στο δωμάτιο. Θα ήθελε μια κουβέντα.",
    "Αυτή η νύχτα κοινοποιείται. Ο μήνας από πίσω είναι αυτό που αξίζει προσοχή.",
    "Ένας βαρύς μήνας κάνει κάθε επόμενη νύχτα πιο οριακή.",
    "Η ανασκόπηση αφορά το χθεσινό βράδυ. Η πίεση έρχεται από τον μήνα.",
    "Όταν ο μήνας είναι δυνατός, ακόμα και μια τακτοποιημένη νύχτα μένει ανάληψη.",
    "Ο μήνας έχει πια άποψη. Δώσε του μια πιο ήσυχη εβδομάδα.",
)

EL_LEGACY_MIX: tuple[str, ...] = (
    "Η είσοδος πήρε μερίδιο πριν καταγραφεί οτιδήποτε άλλο.",
    "Η είσοδος ήρθε πρώτη. Τα υπόλοιπα ακολούθησαν.",
    "Η μεταφορά για το σπίτι ήταν πραγματική γραμμή και μέτρησε.",
    "Το μείγμα είναι απλό: φτάνω, ξοδεύω, φεύγω.",
    "Είσοδος και μετά τα υπόλοιπα. Σειρά που κατέγραψε το πορτοφόλι.",
    "Το ταξί ήταν το τελευταίο κόστος για το σπίτι.",
    "Είσοδος και επιστροφή: δύο κόστη, μία νύχτα.",
    "Η είσοδος καταγράφηκε πρώτη. Ο προϋπολογισμός το κράτησε.",
    "Αποδείξεις και επιστροφή. Αυτό είναι το σχήμα της δαπάνης.",
    "Αριθμητική εξόδου: μέσα, δαπάνη, έξω. Το όριο ισχύει ακόμα.",
    "Η επιστροφή ήταν μέρος της νύχτας και του προϋπολογισμού.",
    "Η είσοδος ήταν μόνο η πρώτη γραμμή.",
    "Η επιστροφή ήταν γραμμή. Η καταγραφή είναι ο σκοπός.",
    "Αυτοκίνητο στο τέλος είναι προβλέψιμο. Ο προγραμματισμός βοηθά.",
)

EN_BY_OUTCOME: dict[str, tuple[str, ...]] = {
    "under": EN_UNDER + EN_LEGACY_MIX,
    "close": EN_CLOSE,
    "over": EN_OVER,
    "quiet": EN_QUIET,
    "month": EN_MONTH,
}

EL_BY_OUTCOME: dict[str, tuple[str, ...]] = {
    "under": EL_UNDER + EL_LEGACY_MIX,
    "close": EL_CLOSE,
    "over": EL_OVER,
    "quiet": EL_QUIET,
    "month": EL_MONTH,
}

EN_COMMENTS: tuple[str, ...] = tuple(
    line for outcome in OUTCOMES for line in EN_BY_OUTCOME[outcome]
)
EL_COMMENTS: tuple[str, ...] = tuple(
    line for outcome in OUTCOMES for line in EL_BY_OUTCOME[outcome]
)

# Lines that existed before this expansion. Tests use this to prove the pool grew.
EN_COMMENTS_BEFORE = 32
EL_COMMENTS_BEFORE = 32


def recap_outcome(
    *,
    total_cents: int,
    limit_cents: int | None,
    month_spent_cents: int | None = None,
    month_limit_cents: int | None = None,
) -> str:
    """Pick the comment bank that matches the night, then the month."""

    if total_cents <= 0:
        return "quiet"
    night = limit_level(total_cents, limit_cents)
    if night == LimitLevel.OVER:
        return "over"
    if night == LimitLevel.NEAR:
        return "close"
    month = limit_level(month_spent_cents or 0, month_limit_cents)
    if month in {LimitLevel.OVER, LimitLevel.NEAR}:
        return "month"
    return "under"


def comment_for(night_ordinal: int, language: str, *, outcome: str | None = None) -> str:
    banks = EL_BY_OUTCOME if language == "el" else EN_BY_OUTCOME
    if outcome in banks:
        bank = banks[outcome]
    else:
        bank = EL_COMMENTS if language == "el" else EN_COMMENTS
    return bank[night_ordinal % len(bank)]
