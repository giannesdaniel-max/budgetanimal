(function () {
  const STRINGS = {
    en: {
      skip: "Skip to content",
      navWaitlist: "Waitlist",
      lang: "Ελληνικά",
      themeLight: "Light",
      themeDark: "Dark",
      kicker: "Coming to Android",
      title: "A spending log for nights out, and for the rest of the month.",
      lead: "You set a night limit and a month limit before you go. Drinks start selected. The share card never shows euro amounts.",
      cta: "Join the waitlist",
      ctaSecondary: "See how it works",
      heroNote: "January: waitlist. February: closed Android test. March: public launch. No account, and the log stays on the phone.",
      featuresTitle: "What it actually does",
      featuresLead: "Four screens from the current build. The numbers in the pictures are sample data.",
      f1Title: "Month and night, kept apart",
      f1Body: "Home shows the month total, the month limit, and how the month is pacing. Night-out categories count toward the night. A supermarket run does not.",
      f2Title: "Limits set ahead",
      f2Body: "Plans holds the night limit and the month limit. Tonight’s plan can replace the night limit for one evening. Leave a field empty to turn that limit off.",
      f3Title: "Your own categories",
      f3Body: "Drinks, entry, taxi, food, and other are the starting set. Each category is either night out or daily. You can rename, recolor, or archive them.",
      f4Title: "Last night, then a card",
      f4Body: "The morning after, last night is a recap. On the phone it can show the night total against the limit. A built phone app can remind you around noon. The share card is for Stories, and that card has no amounts.",
      shareTitle: "A card you can post without posting the bill",
      shareBody: "The 9:16 card shows the date, a title from the category mix, percentages, and one comment. It never shows €, EUR, or a money amount. Counters appear only if you tick that box at share time.",
      faqTitle: "Questions people actually ask",
      q1: "Where does the spending log live?",
      a1: "On the device that runs the app. There is no Budget Animal server and no account. This website does not receive your expenses.",
      q2: "Does the share card show how much I spent?",
      a2: "No. Amounts stay off the card. If you share it, other people see percentages, not the bill.",
      q3: "Is this a bank or a financial adviser?",
      a3: "No. It is a personal log. The figures are only what you typed.",
      q4: "Who is it for?",
      a4: "Adults, 18+. Optional counters can relate to alcohol or tobacco. The app does not encourage drinking or smoking.",
      q5: "When can I install it?",
      a5: "Not yet. The waitlist is open first. A closed Android test is planned for February, then a public launch in March.",
      waitTitle: "Waitlist",
      waitLead: "Leave an email if you want a note when the closed test or the launch is ready. That is the only reason we keep it.",
      email: "Email",
      auth: "Are you an AUTH student?",
      authSkip: "Prefer not to say",
      authYes: "Yes, Aristotle University of Thessaloniki",
      authNo: "No",
      consent: "I agree that my email, and the optional AUTH answer, may be kept so Budget Animal can contact me about the closed test and the launch. I can ask for deletion at any time. I have read the privacy policy.",
      submit: "Join the waitlist",
      sending: "Sending…",
      sent: "You are on the list. If a confirmation mail arrives, open it once.",
      errConsent: "Tick the consent box before sending.",
      errEmail: "Enter a valid email.",
      errSetup: "The waitlist form is not connected yet. The owner still needs to paste the Formspree form id.",
      errSend: "The form could not be sent. Try again in a minute.",
      privacy: "Privacy policy",
      terms: "Terms",
      github: "GitHub",
      foot: "Budget Animal. Local euro log. 18+.",
      legalBack: "Back to the site",
    },
    el: {
      skip: "Μετάβαση στο περιεχόμενο",
      navWaitlist: "Λίστα αναμονής",
      lang: "English",
      themeLight: "Φωτεινό",
      themeDark: "Σκούρο",
      kicker: "Έρχεται σε Android",
      title: "Ημερολόγιο εξόδων για τις εξόδους και για τον υπόλοιπο μήνα.",
      lead: "Ορίζεις όριο νύχτας και όριο μήνα πριν βγεις. Τα ποτά είναι ήδη επιλεγμένα. Η κάρτα κοινοποίησης δεν δείχνει ποτέ ποσά σε ευρώ.",
      cta: "Μπες στη λίστα αναμονής",
      ctaSecondary: "Δες πώς δουλεύει",
      heroNote: "Ιανουάριος: λίστα αναμονής. Φεβρουάριος: κλειστό τεστ Android. Μάρτιος: δημόσια κυκλοφορία. Χωρίς λογαριασμό, και το αρχείο μένει στο κινητό.",
      featuresTitle: "Τι κάνει στην πράξη",
      featuresLead: "Τέσσερις οθόνες από το τωρινό build. Τα ποσά στις εικόνες είναι δείγμα.",
      f1Title: "Μήνας και νύχτα, χωριστά",
      f1Body: "Η Αρχική δείχνει το σύνολο του μήνα, το όριο μήνα και τον ρυθμό. Οι νυχτερινές κατηγορίες μετράνε στη νύχτα. Τα ψώνια στο σούπερ μάρκετ όχι.",
      f2Title: "Όρια από πριν",
      f2Body: "Τα Πλάνα κρατάνε το όριο νύχτας και το όριο μήνα. Το πλάνο της αποψινής μπορεί να αντικαταστήσει το όριο για μία βραδιά. Άδειο πεδίο σημαίνει χωρίς όριο.",
      f3Title: "Δικές σου κατηγορίες",
      f3Body: "Ποτά, είσοδος, ταξί, φαγητό και άλλα είναι η αρχή. Κάθε κατηγορία είναι νυχτερινή έξοδος ή καθημερινή. Μπορείς να τις μετονομάσεις, να αλλάξεις χρώμα ή να τις αρχειοθετήσεις.",
      f4Title: "Χθες βράδυ, μετά κάρτα",
      f4Body: "Το επόμενο πρωί, η προηγούμενη νύχτα γίνεται ανασκόπηση. Στο κινητό μπορεί να δείξει το σύνολο της νύχτας απέναντι στο όριο. Μια εγκατεστημένη εφαρμογή μπορεί να θυμίσει γύρω στο μεσημέρι. Η κάρτα είναι για Stories, και εκείνη δεν έχει ποσά.",
      shareTitle: "Κάρτα που μπορείς να ανεβάσεις χωρίς να ανεβάσεις τον λογαριασμό",
      shareBody: "Η κάρτα 9:16 δείχνει ημερομηνία, τίτλο από το μείγμα κατηγοριών, ποσοστά και ένα σχόλιο. Δεν δείχνει ποτέ €, EUR ή ποσό. Οι μετρητές φαίνονται μόνο αν το επιλέξεις όταν μοιράζεσαι.",
      faqTitle: "Ερωτήσεις που όντως γίνονται",
      q1: "Πού μένει το αρχείο εξόδων;",
      a1: "Στη συσκευή που τρέχει την εφαρμογή. Δεν υπάρχει διακομιστής Budget Animal ούτε λογαριασμός. Αυτό το site δεν λαμβάνει τα έξοδά σου.",
      q2: "Δείχνει η κάρτα πόσα ξόδεψα;",
      a2: "Όχι. Τα ποσά μένουν εκτός κάρτας. Αν τη μοιραστείς, οι άλλοι βλέπουν ποσοστά, όχι τον λογαριασμό.",
      q3: "Είναι τράπεζα ή σύμβουλος;",
      a3: "Όχι. Είναι προσωπικό ημερολόγιο. Τα ποσά είναι μόνο όσα έγραψες.",
      q4: "Για ποιους είναι;",
      a4: "Για ενηλίκους, 18+. Οι προαιρετικοί μετρητές μπορεί να σχετίζονται με αλκοόλ ή καπνό. Η εφαρμογή δεν ενθαρρύνει ποτό ή κάπνισμα.",
      q5: "Πότε μπορώ να την εγκαταστήσω;",
      a5: "Όχι ακόμα. Πρώτα ανοίγει η λίστα αναμονής. Κλειστό τεστ Android σχεδιάζεται για Φεβρουάριο, μετά δημόσια κυκλοφορία τον Μάρτιο.",
      waitTitle: "Λίστα αναμονής",
      waitLead: "Άφησε email αν θέλεις ειδοποίηση όταν ετοιμαστεί το κλειστό τεστ ή η κυκλοφορία. Μόνο γι’ αυτό το κρατάμε.",
      email: "Email",
      auth: "Είσαι φοιτητής ή φοιτήτρια στο ΑΠΘ;",
      authSkip: "Προτιμώ να μην πω",
      authYes: "Ναι, Αριστοτέλειο Πανεπιστήμιο Θεσσαλονίκης",
      authNo: "Όχι",
      consent: "Συμφωνώ να κρατηθεί το email μου, και η προαιρετική απάντηση για το ΑΠΘ, ώστε το Budget Animal να με ενημερώσει για το κλειστό τεστ και την κυκλοφορία. Μπορώ να ζητήσω διαγραφή όποτε θέλω. Έχω διαβάσει την πολιτική απορρήτου.",
      submit: "Μπες στη λίστα",
      sending: "Αποστολή…",
      sent: "Είσαι στη λίστα. Αν έρθει mail επιβεβαίωσης, άνοιξέ το μία φορά.",
      errConsent: "Τσέκαρε τη συγκατάθεση πριν την αποστολή.",
      errEmail: "Γράψε έγκυρο email.",
      errSetup: "Η φόρμα δεν έχει συνδεθεί ακόμα. Λείπει το form id του Formspree.",
      errSend: "Η φόρμα δεν στάλθηκε. Δοκίμασε ξανά σε λίγο.",
      privacy: "Πολιτική απορρήτου",
      terms: "Όροι",
      github: "GitHub",
      foot: "Budget Animal. Τοπικό αρχείο σε ευρώ. 18+.",
      legalBack: "Πίσω στο site",
    },
  };

  const storage = {
    get(key, fallback) {
      try { return localStorage.getItem(key) || fallback; } catch { return fallback; }
    },
    set(key, value) {
      try { localStorage.setItem(key, value); } catch { /* private mode */ }
    },
  };

  function detectLang() {
    const params = new URLSearchParams(location.search);
    const fromQuery = params.get("lang");
    if (fromQuery === "el" || fromQuery === "en") return fromQuery;
    const saved = storage.get("ba-lang", "");
    if (saved === "el" || saved === "en") return saved;
    return (navigator.language || "").toLowerCase().startsWith("el") ? "el" : "en";
  }

  function detectTheme() {
    const saved = storage.get("ba-theme", "");
    if (saved === "light" || saved === "dark") return saved;
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }

  let lang = detectLang();
  let theme = detectTheme();

  function t(key) {
    return (STRINGS[lang] && STRINGS[lang][key]) || STRINGS.en[key] || key;
  }

  function apply() {
    document.documentElement.lang = lang;
    document.documentElement.dataset.theme = theme;
    document.querySelectorAll("[data-i18n]").forEach((node) => {
      node.textContent = t(node.getAttribute("data-i18n"));
    });
    document.querySelectorAll("[data-i18n-placeholder]").forEach((node) => {
      node.setAttribute("placeholder", t(node.getAttribute("data-i18n-placeholder")));
    });
    document.querySelectorAll("[data-lang-block]").forEach((node) => {
      node.hidden = node.getAttribute("data-lang-block") !== lang;
    });
    const langBtn = document.querySelector("[data-toggle-lang]");
    if (langBtn) langBtn.textContent = t("lang");
    const themeBtn = document.querySelector("[data-toggle-theme]");
    if (themeBtn) themeBtn.textContent = theme === "dark" ? t("themeLight") : t("themeDark");
    document.querySelectorAll("[data-share-card]").forEach((img) => {
      img.src = theme === "dark" ? "assets/screens/share-card-dark.png" : "assets/screens/share-card.png";
    });
  }

  function setStatus(node, kind, key) {
    if (!node) return;
    node.dataset.kind = kind;
    node.textContent = key ? t(key) : "";
  }

  async function onSubmit(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const status = form.querySelector("[data-form-status]");
    const email = form.email.value.trim();
    const consent = form.consent.checked;
    if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      setStatus(status, "err", "errEmail");
      return;
    }
    if (!consent) {
      setStatus(status, "err", "errConsent");
      return;
    }
    const id = (window.BA_SITE && window.BA_SITE.formspreeId || "").trim();
    if (!id) {
      setStatus(status, "err", "errSetup");
      return;
    }
    setStatus(status, "", "sending");
    const payload = {
      email,
      auth_student: form.auth_student.value,
      consent: "yes",
      language: lang,
      _subject: "Budget Animal waitlist",
    };
    if (form._gotcha && form._gotcha.value) return;
    try {
      const response = await fetch("https://formspree.io/f/" + encodeURIComponent(id), {
        method: "POST",
        headers: { Accept: "application/json", "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!response.ok) throw new Error("bad status");
      form.reset();
      setStatus(status, "ok", "sent");
    } catch {
      setStatus(status, "err", "errSend");
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    apply();
    document.querySelector("[data-toggle-lang]")?.addEventListener("click", () => {
      lang = lang === "el" ? "en" : "el";
      storage.set("ba-lang", lang);
      apply();
    });
    document.querySelector("[data-toggle-theme]")?.addEventListener("click", () => {
      theme = theme === "dark" ? "light" : "dark";
      storage.set("ba-theme", theme);
      apply();
    });
    document.querySelector("[data-waitlist]")?.addEventListener("submit", onSubmit);
  });
})();
