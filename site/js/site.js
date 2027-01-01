(function () {
  const STRINGS = {
    en: {
      skip: "Skip to content",
      navWaitlist: "Waitlist",
      lang: "Ελληνικά",
      themeLight: "Light",
      themeDark: "Dark",
      kicker: "Coming to Android",
      title: "Keep the night fun. Keep the month intact.",
      lead: "Set a night limit and a month limit before you go out. Log a round in a tap or two. The share card never shows what you spent.",
      cta: "Join the waitlist",
      ctaSecondary: "See how it works",
      heroNote: "Waitlist first, then a closed Android test, then a public launch. By default there is no account, and the log stays on your phone.",
      featuresTitle: "Built for nights out, and the days after",
      featuresLead: "Four screens from the current build. The numbers in the pictures are sample data.",
      f1Title: "The night is not the whole month",
      f1Body: "Home shows the month total, the month limit, and how fast the month is moving. Night-out categories count toward the night. Rent, food, and the weekly shop stay on the month only.",
      f2Title: "Decide the limit before you leave",
      f2Body: "Plans holds the night limit and the month limit. Tonight’s plan can replace the night limit for one evening. Leave a field empty if you do not want that limit.",
      f3Title: "Categories that match how you spend",
      f3Body: "Drinks, entry, taxi, food, and other are the starting set. Mark each one as night out or daily. Rename, recolor, or archive them when your nights change.",
      f4Title: "A recap the next day, not a lecture",
      f4Body: "Last night comes back as a recap. On the phone it can show the night total against the limit. A built phone app can remind you around noon. The Stories card is separate, and that card has no amounts.",
      shareTitle: "Post the night. Keep the bill to yourself.",
      shareBody: "The 9:16 card shows the date, a title from the category mix, percentages, and one comment. It never shows €, EUR, or a money amount. Counters appear only if you tick that box when you share.",
      faqTitle: "Straight answers",
      q1: "Where does the spending log live?",
      a1: "By default, on the device that runs the app. There is no account unless optional cloud sync is turned on. This website does not receive your expenses.",
      q2: "Does the share card show how much I spent?",
      a2: "No. Amounts stay off the card. If you share it, other people see percentages, not the bill.",
      q3: "Is this a bank or a financial adviser?",
      a3: "No. It is a personal log. The figures are only what you typed. Amounts are in euros.",
      q4: "Who is it for?",
      a4: "Adults, 18+, anywhere. Optional counters can relate to alcohol or tobacco. The app does not encourage drinking or smoking.",
      q5: "When can I install it?",
      a5: "Not yet. Join the waitlist first. A closed Android test comes next, then a public launch.",
      waitTitle: "Waitlist",
      waitLead: "Leave an email if you want a note when the closed test or the launch is ready. That is the only reason we keep it.",
      email: "Email",
      country: "Country (optional)",
      countryPlaceholder: "Where you live, if you want to say",
      consent: "I agree that my email, and my country if I type one, may be kept so Budget Animal can contact me about the closed test and the launch. I can ask for deletion at any time. I have read the privacy policy.",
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
      title: "Η νύχτα να μείνει ωραία. Ο μήνας να μείνει όρθιος.",
      lead: "Βάλε όριο νύχτας και όριο μήνα πριν βγεις. Κατάγραψε έναν γύρο με ένα ή δύο πατήματα. Η κάρτα κοινοποίησης δεν δείχνει ποτέ τι ξόδεψες.",
      cta: "Μπες στη λίστα αναμονής",
      ctaSecondary: "Δες πώς δουλεύει",
      heroNote: "Πρώτα λίστα αναμονής, μετά κλειστό τεστ Android, μετά δημόσια κυκλοφορία. Στην προεπιλογή δεν υπάρχει λογαριασμός, και το αρχείο μένει στο κινητό.",
      featuresTitle: "Για τις εξόδους, και για την επόμενη μέρα",
      featuresLead: "Τέσσερις οθόνες από το τωρινό build. Τα ποσά στις εικόνες είναι δείγμα.",
      f1Title: "Η νύχτα δεν είναι όλος ο μήνας",
      f1Body: "Η Αρχική δείχνει το σύνολο του μήνα, το όριο μήνα και πόσο γρήγορα κινείται ο μήνας. Οι νυχτερινές κατηγορίες μετράνε στη νύχτα. Ενοίκιο, φαγητό και τα ψώνια της εβδομάδας μένουν μόνο στον μήνα.",
      f2Title: "Το όριο πριν φύγεις",
      f2Body: "Τα Πλάνα κρατάνε το όριο νύχτας και το όριο μήνα. Το πλάνο της αποψινής μπορεί να αντικαταστήσει το όριο για μία βραδιά. Άδειο πεδίο σημαίνει χωρίς αυτό το όριο.",
      f3Title: "Κατηγορίες όπως ξοδεύεις",
      f3Body: "Ποτά, είσοδος, ταξί, φαγητό και άλλα είναι η αρχή. Βάλε κάθε μία ως νυχτερινή έξοδο ή καθημερινή. Μετονόμασε, άλλαξε χρώμα ή αρχειοθέτησε όταν αλλάζουν οι έξοδοί σου.",
      f4Title: "Ανασκόπηση την άλλη μέρα, όχι κήρυγμα",
      f4Body: "Η προηγούμενη νύχτα γυρίζει ως ανασκόπηση. Στο κινητό μπορεί να δείξει το σύνολο της νύχτας απέναντι στο όριο. Μια εγκατεστημένη εφαρμογή μπορεί να θυμίσει γύρω στο μεσημέρι. Η κάρτα για Stories είναι χωριστή, και εκείνη δεν έχει ποσά.",
      shareTitle: "Ανέβασε τη νύχτα. Κράτα τον λογαριασμό για σένα.",
      shareBody: "Η κάρτα 9:16 δείχνει ημερομηνία, τίτλο από το μείγμα κατηγοριών, ποσοστά και ένα σχόλιο. Δεν δείχνει ποτέ €, EUR ή ποσό. Οι μετρητές φαίνονται μόνο αν το επιλέξεις όταν μοιράζεσαι.",
      faqTitle: "Καθαρές απαντήσεις",
      q1: "Πού μένει το αρχείο εξόδων;",
      a1: "Στην προεπιλογή, στη συσκευή που τρέχει την εφαρμογή. Δεν υπάρχει λογαριασμός, εκτός αν ανοίξει ο προαιρετικός συγχρονισμός. Αυτό το site δεν λαμβάνει τα έξοδά σου.",
      q2: "Δείχνει η κάρτα πόσα ξόδεψα;",
      a2: "Όχι. Τα ποσά μένουν εκτός κάρτας. Αν τη μοιραστείς, οι άλλοι βλέπουν ποσοστά, όχι τον λογαριασμό.",
      q3: "Είναι τράπεζα ή σύμβουλος;",
      a3: "Όχι. Είναι προσωπικό ημερολόγιο. Τα ποσά είναι μόνο όσα έγραψες. Τα ποσά είναι σε ευρώ.",
      q4: "Για ποιους είναι;",
      a4: "Για ενηλίκους, 18+, οπουδήποτε. Οι προαιρετικοί μετρητές μπορεί να σχετίζονται με αλκοόλ ή καπνό. Η εφαρμογή δεν ενθαρρύνει ποτό ή κάπνισμα.",
      q5: "Πότε μπορώ να την εγκαταστήσω;",
      a5: "Όχι ακόμα. Πρώτα η λίστα αναμονής. Μετά έρχεται κλειστό τεστ Android, και μετά δημόσια κυκλοφορία.",
      waitTitle: "Λίστα αναμονής",
      waitLead: "Άφησε email αν θέλεις ειδοποίηση όταν ετοιμαστεί το κλειστό τεστ ή η κυκλοφορία. Μόνο γι’ αυτό το κρατάμε.",
      email: "Email",
      country: "Χώρα (προαιρετικά)",
      countryPlaceholder: "Πού μένεις, αν θέλεις να το πεις",
      consent: "Συμφωνώ να κρατηθεί το email μου, και η χώρα αν τη γράψω, ώστε το Budget Animal να με ενημερώσει για το κλειστό τεστ και την κυκλοφορία. Μπορώ να ζητήσω διαγραφή όποτε θέλω. Έχω διαβάσει την πολιτική απορρήτου.",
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

  function browserLanguageIsGreek() {
    return String(navigator.language || "").toLowerCase().startsWith("el");
  }

  function detectLang() {
    const params = new URLSearchParams(location.search);
    const fromQuery = params.get("lang");
    if (fromQuery === "el" || fromQuery === "en") return fromQuery;
    const saved = storage.get("ba-lang", "");
    if (saved === "el" || saved === "en") return saved;
    return browserLanguageIsGreek() ? "el" : "en";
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
    const country = (form.country && form.country.value || "").trim();
    const payload = {
      email,
      country: country || "",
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
