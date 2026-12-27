/*
 * Moestuin community: questions, experiences and tips of other gardeners.
 * Used by moestuin-card.js; everything goes through the websocket commands in community.py.
 * Other people write these messages, so every text on the screen passes through esc().
 */

const LANGUAGES = { nl: "Nederlands", en: "English", fr: "Français", de: "Deutsch" };

// In the order Dutch, English, French, German.
const TEXTS = {
  intro: ["Vraag raad aan andere tuiniers en deel wat bij jou werkt.", "Ask other gardeners for advice and share what works for you.", "Demandez conseil à d'autres jardiniers et partagez ce qui marche chez vous.", "Frag andere Gärtner um Rat und teile, was bei dir klappt."],
  signin_title: ["Praat mee met andere tuiniers", "Talk with other gardeners", "Échangez avec d'autres jardiniers", "Tausch dich mit anderen Gärtnern aus"],
  signin_text: ["Voor de community log je in met je Harvestino-account. Heb je er nog geen, dan maken we het meteen aan. De rest van je moestuin werkt zonder account, en je tuin blijft in Home Assistant.", "Sign in with your Harvestino account to join the community. If you do not have one yet, we create it right away. The rest of your garden works without an account, and your garden stays in Home Assistant.", "Pour la communauté, connectez-vous avec votre compte Harvestino. Si vous n'en avez pas, nous le créons aussitôt. Le reste de votre potager fonctionne sans compte et reste dans Home Assistant.", "Für die Community meldest du dich mit deinem Harvestino-Konto an. Hast du noch keins, legen wir es gleich an. Der Rest funktioniert ohne Konto, und dein Garten bleibt in Home Assistant."],
  email: ["E-mailadres", "Email address", "Adresse e-mail", "E-Mail-Adresse"],
  send_code: ["Stuur mij een code", "Send me a code", "Envoyez-moi un code", "Code senden"],
  code_title: ["Kijk in je e-mail", "Check your email", "Consultez vos e-mails", "Schau in deine E-Mails"],
  code_text: ["We hebben een code gestuurd naar {0}.", "We sent a code to {0}.", "Nous avons envoyé un code à {0}.", "Wir haben einen Code an {0} gesendet."],
  code: ["Code uit de e-mail", "Code from the email", "Code reçu par e-mail", "Code aus der E-Mail"],
  signin: ["Inloggen", "Sign in", "Se connecter", "Anmelden"],
  other_email: ["Ander e-mailadres", "Different address", "Autre adresse", "Andere Adresse"],
  signout: ["Uitloggen", "Sign out", "Se déconnecter", "Abmelden"],
  signed_in_as: ["Ingelogd als {0}", "Signed in as {0}", "Connecté en tant que {0}", "Angemeldet als {0}"],
  write: ["Schrijf een bericht", "Write a message", "Écrire un message", "Nachricht schreiben"],
  profile: ["Je schermnaam", "Your screen name", "Votre pseudo", "Dein Anzeigename"],
  messages: ["Berichten", "Messages", "Messages", "Nachrichten"],
  all: ["Alles", "All", "Tout", "Alles"],
  open: ["Vragen zonder antwoord", "Unanswered questions", "Questions sans réponse", "Offene Fragen"],
  mine: ["Mijn gesprekken", "My conversations", "Mes discussions", "Meine Gespräche"],
  search: ["Zoeken", "Search", "Rechercher", "Suchen"],
  crop: ["Gewas", "Crop", "Culture", "Kultur"],
  all_crops: ["Alle gewassen", "All crops", "Toutes les cultures", "Alle Kulturen"],
  language: ["Taal", "Language", "Langue", "Sprache"],
  all_languages: ["Alle talen", "All languages", "Toutes les langues", "Alle Sprachen"],
  none: ["Hier staan nog geen berichten. Schrijf gerust het eerste.", "No messages here yet. Feel free to write the first one.", "Il n'y a pas encore de message ici. N'hésitez pas à écrire le premier.", "Hier gibt es noch keine Nachrichten. Schreib gern die erste."],
  older: ["Oudere berichten", "Older messages", "Messages plus anciens", "Ältere Nachrichten"],
  loading: ["Berichten worden opgehaald…", "Fetching messages…", "Chargement des messages…", "Nachrichten werden geladen…"],
  retry: ["Opnieuw proberen", "Try again", "Réessayer", "Erneut versuchen"],
  back: ["Terug naar de berichten", "Back to the messages", "Retour aux messages", "Zurück zu den Nachrichten"],
  question: ["Vraag", "Question", "Question", "Frage"],
  experience: ["Ervaring", "Experience", "Expérience", "Erfahrung"],
  tip: ["Tip", "Tip", "Astuce", "Tipp"],
  you: ["Jij", "You", "Vous", "Du"],
  edited: ["gewijzigd", "edited", "modifié", "bearbeitet"],
  answered: ["Beantwoord", "Answered", "Résolu", "Beantwortet"],
  helped: ["Dit hielp", "This helped", "Cela a aidé", "Das hat geholfen"],
  held: ["Wordt nagekeken", "Being checked", "En cours de vérification", "Wird geprüft"],
  removed: ["Weggehaald", "Removed", "Retiré", "Entfernt"],
  held_text: ["We kijken dit bericht eerst na. Tot die tijd ziet niemand anders het.", "We are checking this message first. Until then nobody else can see it.", "Nous vérifions d'abord ce message. D'ici là, personne d'autre ne le voit.", "Wir prüfen diese Nachricht zuerst. Bis dahin sieht sie sonst niemand."],
  removed_text: ["Dit bericht is weggehaald. Reden: {0}. Alleen jij ziet het nog.", "This message was removed. Reason: {0}. Only you can still see it.", "Ce message a été retiré. Motif : {0}. Vous seul le voyez encore.", "Diese Nachricht wurde entfernt. Grund: {0}. Nur du siehst sie noch."],
  object: ["Bezwaar maken", "Object", "Contester", "Einspruch einlegen"],
  object_why: ["Waarom ben je het er niet mee eens?", "Why do you disagree?", "Pourquoi n'êtes-vous pas d'accord ?", "Warum bist du nicht einverstanden?"],
  replies: ["Reacties: {0}", "Replies: {0}", "Réponses : {0}", "Antworten: {0}"],
  thanks: ["Bedankjes: {0}", "Thank yous: {0}", "Mercis : {0}", "Dankeschöns: {0}"],
  no_replies: ["Nog geen reacties", "No replies yet", "Pas encore de réponse", "Noch keine Antworten"],
  thank: ["Bedank", "Thank", "Remercier", "Danke sagen"],
  thanked: ["Bedankt!", "Thanked!", "Merci !", "Bedankt!"],
  edit: ["Wijzigen", "Edit", "Modifier", "Bearbeiten"],
  delete: ["Verwijderen", "Delete", "Supprimer", "Löschen"],
  report: ["Melden", "Report", "Signaler", "Melden"],
  block: ["Blokkeren", "Block", "Bloquer", "Blockieren"],
  cancel: ["Toch niet", "Never mind", "Finalement non", "Doch nicht"],
  delete_sure: ["Dit bericht en alle reacties erop definitief verwijderen?", "Delete this message and all its replies for good?", "Supprimer définitivement ce message et toutes ses réponses ?", "Diese Nachricht und alle Antworten endgültig löschen?"],
  delete_reply_sure: ["Deze reactie definitief verwijderen?", "Delete this reply for good?", "Supprimer définitivement cette réponse ?", "Diese Antwort endgültig löschen?"],
  block_sure: ["Je ziet dan niets meer van {0}. Bij je schermnaam kun je dit terugdraaien.", "You will no longer see anything from {0}. You can undo this at your screen name.", "Vous ne verrez plus rien de {0}. Vous pouvez annuler cela dans les réglages de votre pseudo.", "Du siehst dann nichts mehr von {0}. Bei deinem Anzeigenamen kannst du das rückgängig machen."],
  reason: ["Reden", "Reason", "Motif", "Grund"],
  note: ["Toelichting (hoeft niet)", "Explanation (optional)", "Précision (facultatif)", "Erläuterung (freiwillig)"],
  report_text: ["De schrijver krijgt niet te horen wie dit meldt.", "The author will not be told who reported this.", "L'auteur ne saura pas qui a fait le signalement.", "Der Verfasser erfährt nicht, wer das meldet."],
  reported: ["Bedankt, we kijken ernaar", "Thank you, we will look at it", "Merci, nous allons l'examiner", "Danke, wir sehen es uns an"],
  spam: ["Reclame of spam", "Advertising or spam", "Publicité ou spam", "Werbung oder Spam"],
  rude: ["Grof of kwetsend", "Rude or hurtful", "Grossier ou blessant", "Grob oder verletzend"],
  private: ["Privégegevens van iemand", "Personal details of someone", "Données privées de quelqu'un", "Private Angaben über jemanden"],
  unsafe: ["Gevaarlijk advies", "Dangerous advice", "Conseil dangereux", "Gefährlicher Rat"],
  offtopic: ["Gaat niet over tuinieren", "Not about gardening", "Sans rapport avec le jardinage", "Hat nichts mit Gärtnern zu tun"],
  illegal: ["Mag niet volgens de wet", "Against the law", "Contraire à la loi", "Verstößt gegen das Gesetz"],
  reply: ["Je reactie", "Your reply", "Votre réponse", "Deine Antwort"],
  reply_send: ["Reageren", "Reply", "Répondre", "Antworten"],
  reply_name: ["Kies een schermnaam om te reageren", "Choose a screen name to reply", "Choisissez un pseudo pour répondre", "Wähl einen Anzeigenamen, um zu antworten"],
  posted: ["Je bericht is geplaatst", "Your message is posted", "Votre message est publié", "Deine Nachricht ist veröffentlicht"],
  posted_held: ["Verstuurd. We kijken je bericht eerst na.", "Sent. We will check your message first.", "Envoyé. Nous vérifions d'abord votre message.", "Gesendet. Wir prüfen deine Nachricht zuerst."],
  edit_title: ["Bericht wijzigen", "Edit message", "Modifier le message", "Nachricht bearbeiten"],
  kind: ["Soort bericht", "Kind of message", "Type de message", "Art der Nachricht"],
  title: ["Titel", "Title", "Titre", "Titel"],
  text: ["Bericht", "Message", "Message", "Nachricht"],
  about: ["Gaat over", "About", "Concerne", "Betrifft"],
  no_crop: ["Geen bepaald gewas", "No particular crop", "Aucune culture en particulier", "Keine bestimmte Kultur"],
  public: ["Iedereen in de community kan dit lezen. Je plaatst het als {0}.", "Everyone in the community can read this. You are posting as {0}.", "Toute la communauté peut lire ce message. Vous publiez sous le nom {0}.", "Alle in der Community können das lesen. Du schreibst als {0}."],
  post: ["Plaatsen", "Post", "Publier", "Veröffentlichen"],
  save: ["Bewaren", "Save", "Enregistrer", "Speichern"],
  join_title: ["Doe mee met de community", "Join the community", "Rejoignez la communauté", "Mach mit in der Community"],
  join_text: ["Anderen zien je schermnaam en wat je schrijft. Je e-mailadres en je tuin blijven privé.", "Others see your screen name and what you write. Your email address and garden stay private.", "Les autres voient votre pseudo et ce que vous écrivez. Votre adresse e-mail et votre potager restent privés.", "Andere sehen deinen Anzeigenamen und was du schreibst. Deine E-Mail-Adresse und dein Garten bleiben privat."],
  name: ["Schermnaam", "Screen name", "Pseudo", "Anzeigename"],
  show_zone: ["Toon mijn streek ({0}), zodat advies past bij het klimaat", "Show my region ({0}), so advice fits the climate", "Afficher ma région ({0}), pour des conseils adaptés au climat", "Meine Region ({0}) zeigen, damit Ratschläge zum Klima passen"],
  rules_title: ["Onze regels", "Our rules", "Nos règles", "Unsere Regeln"],
  rule_kind: ["Wees vriendelijk, ook als je het niet eens bent.", "Be kind, even when you disagree.", "Soyez aimable, même en cas de désaccord.", "Sei freundlich, auch wenn du anderer Meinung bist."],
  rule_topic: ["Schrijf over tuinieren. Reclame hoort hier niet.", "Write about gardening. No advertising.", "Parlez de jardinage. Pas de publicité.", "Schreib über das Gärtnern. Werbung gehört nicht hierher."],
  rule_private: ["Deel geen adressen, telefoonnummers of andere privégegevens.", "Do not share addresses, phone numbers or other personal details.", "Ne partagez pas d'adresses, de numéros de téléphone ni d'autres données privées.", "Teile keine Adressen, Telefonnummern oder andere private Angaben."],
  rule_safe: ["Noem een plant alleen eetbaar als je het zeker weet.", "Only call a plant edible if you are sure.", "Ne dites qu'une plante est comestible que si vous en êtes sûr.", "Nenne eine Pflanze nur essbar, wenn du sicher bist."],
  rules_text: ["Berichten die hier tegenin gaan, halen we weg. Je krijgt dan te zien waarom, en kunt bezwaar maken.", "We remove messages that break these rules. You will see why, and you can object.", "Nous retirons les messages contraires à ces règles. Vous verrez pourquoi et pourrez contester.", "Nachrichten, die dagegen verstoßen, entfernen wir. Du siehst dann den Grund und kannst Einspruch einlegen."],
  agree: ["Ik ben 16 jaar of ouder en houd me aan de regels", "I am 16 or older and will follow the rules", "J'ai 16 ans ou plus et je respecte les règles", "Ich bin 16 Jahre oder älter und halte mich an die Regeln"],
  join: ["Meedoen", "Join", "Participer", "Mitmachen"],
  blocked: ["Geblokkeerd", "Blocked", "Bloqués", "Blockiert"],
  unblock: ["Niet meer blokkeren", "Unblock", "Débloquer", "Blockierung aufheben"],
  temperate: ["West-Europa", "West Europe", "Europe de l'Ouest", "Westeuropa"],
  continental: ["Midden-Europa", "Central Europe", "Europe centrale", "Mitteleuropa"],
  cool: ["Noord-Europa", "North Europe", "Europe du Nord", "Nordeuropa"],
  nordic: ["Hoge noorden", "Far north", "Grand Nord", "Hoher Norden"],
  mild: ["Zuid-Europa", "South Europe", "Europe du Sud", "Südeuropa"],
  warm: ["Uiterste zuiden", "Far south", "Extrême Sud", "Tiefer Süden"],
  tropical: ["Zonder vorst", "No frost", "Sans gel", "Ohne Frost"],
  e_offline: ["De community is nu niet bereikbaar. Probeer het zo nog eens.", "The community cannot be reached right now. Try again in a moment.", "La communauté n'est pas accessible pour le moment. Réessayez dans un instant.", "Die Community ist gerade nicht erreichbar. Versuch es gleich noch einmal."],
  e_community_closed: ["De community is nog niet open.", "The community is not open yet.", "La communauté n'est pas encore ouverte.", "Die Community ist noch nicht geöffnet."],
  e_bad_email: ["Dit lijkt geen e-mailadres. Kijk het nog even na.", "This does not look like an email address.", "Cela ne ressemble pas à une adresse e-mail.", "Das sieht nicht nach einer E-Mail-Adresse aus."],
  e_wrong_code: ["Deze code klopt niet. Kijk hem nog even na.", "That code is not right. Please check it.", "Ce code n'est pas correct. Vérifiez-le.", "Dieser Code stimmt nicht. Schau noch einmal nach."],
  e_code_expired: ["Deze code werkt niet meer. Vraag een nieuwe aan.", "This code no longer works. Request a new one.", "Ce code n'est plus valable. Demandez-en un nouveau.", "Dieser Code gilt nicht mehr. Fordere einen neuen an."],
  e_not_invited: ["Harvestino is nog in de testfase. Dit e-mailadres staat niet op de lijst.", "Harvestino is still being tested. This email address is not on the list.", "Harvestino est encore en phase de test. Cette adresse e-mail n'est pas sur la liste.", "Harvestino ist noch in der Testphase. Diese E-Mail-Adresse steht nicht auf der Liste."],
  e_mail_unavailable: ["We kunnen nu geen e-mail versturen. Probeer het later nog eens.", "We cannot send email right now. Please try again later.", "Nous ne pouvons pas envoyer d'e-mail pour l'instant. Réessayez plus tard.", "Wir können gerade keine E-Mails senden. Versuch es später noch einmal."],
  e_bad_name: ["Deze naam kan niet. Gebruik 3 tot 30 letters of cijfers, zonder e-mailadres of link.", "This name cannot be used. Use 3 to 30 letters or digits, without an email address or link.", "Ce nom ne convient pas. Utilisez 3 à 30 lettres ou chiffres, sans adresse e-mail ni lien.", "Dieser Name geht nicht. Nimm 3 bis 30 Buchstaben oder Ziffern, ohne E-Mail-Adresse oder Link."],
  e_name_taken: ["Deze naam is al bezet. Kies een andere.", "This name is already taken. Choose another.", "Ce nom est déjà pris. Choisissez-en un autre.", "Dieser Name ist schon vergeben. Wähl einen anderen."],
  e_bad_title: ["Schrijf een titel van 5 tot 120 tekens.", "Write a title of 5 to 120 characters.", "Écrivez un titre de 5 à 120 caractères.", "Schreib einen Titel mit 5 bis 120 Zeichen."],
  e_bad_text: ["Je tekst is te kort of te lang.", "Your text is too short or too long.", "Votre texte est trop court ou trop long.", "Dein Text ist zu kurz oder zu lang."],
  e_contact_details: ["Laat e-mailadressen en telefoonnummers weg. Iedereen in de community kan ze lezen.", "Leave out email addresses and phone numbers. Everyone in the community can read them.", "Retirez les adresses e-mail et les numéros de téléphone. Toute la communauté peut les lire.", "Lass E-Mail-Adressen und Telefonnummern weg. Alle in der Community können sie lesen."],
  e_muted: ["Je kunt nu niets plaatsen, omdat een bericht van je tegen de regels was.", "You cannot post right now, because one of your messages broke the rules.", "Vous ne pouvez rien publier pour l'instant, car un de vos messages ne respectait pas les règles.", "Du kannst gerade nichts veröffentlichen, weil eine deiner Nachrichten gegen die Regeln war."],
  e_gone: ["Dit bericht is er niet meer.", "This message is no longer here.", "Ce message n'existe plus.", "Diese Nachricht gibt es nicht mehr."],
  e_too_many: ["Dit ging te vaak in korte tijd. Probeer het over een uur weer.", "That was too often in a short time. Try again in an hour.", "C'était trop souvent en peu de temps. Réessayez dans une heure.", "Das war zu oft in kurzer Zeit. Versuch es in einer Stunde wieder."],
  e_other: ["Er ging iets mis. Probeer het zo nog eens.", "Something went wrong. Try again in a moment.", "Un problème est survenu. Réessayez dans un instant.", "Etwas ist schiefgegangen. Versuch es gleich noch einmal."],
};

const KINDS = ["question", "experience", "tip"];
const REASONS = ["spam", "rude", "private", "unsafe", "offtopic", "illegal"];
const RULES = ["rule_kind", "rule_topic", "rule_private", "rule_safe"];

const esc = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

class MoestuinCommunity extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._view = { name: "loading" };
    this._filter = { show: "all", q: "", crop: "", language: null };
    this._draft = null; // a new message that is not posted yet
    this._unsent = {}; // replies that are not posted yet, by post
    this._ask = null; // { id, what } while a message shows a form for editing, reporting and so on
    this._run = 0; // only the newest request may draw
    // Set before the element was defined? Then run it through the setter now.
    if (Object.prototype.hasOwnProperty.call(this, "context")) {
      const context = this.context;
      delete this.context;
      this.context = context;
    }
  }

  // Changes in the garden never redraw this, so typing is never interrupted.
  set context(context) {
    const first = !this._context;
    const language = !first && context.language !== this._context.language;
    this._context = context;
    this.toggleAttribute("dark", context.dark);
    if (first) this._start();
    else if (language) this._draw();
  }

  get context() {
    return this._context;
  }

  get _lang() {
    return LANGUAGES[this._context.language] ? this._context.language : "en";
  }

  _t(key, ...values) {
    const text = TEXTS[key][Object.keys(LANGUAGES).indexOf(this._lang)];
    return text.replace(/\{(\d)\}/g, (_, i) => values[i]);
  }

  // ---------- the way to the server ----------

  _send(command, data = {}) {
    return this._context.hass.connection.sendMessagePromise({ type: `moestuin/community/${command}`, ...data });
  }

  _get(path, query) {
    return this._send("call", { method: "GET", path, ...(query && { query }) });
  }

  _change(method, path, body) {
    return this._send("call", { method, path, ...(method !== "DELETE" && { body: body || {} }) });
  }

  _fault(err) {
    return this._t(TEXTS[`e_${err?.code}`] ? `e_${err.code}` : "e_other");
  }

  async _start() {
    await this._load(async () => {
      const { email, zone } = await this._send("account");
      this._email = email;
      this._zone = zone;
      if (!email) return { name: "signin" };
      this._status = await this._get("status");
      return this._listView();
    });
  }

  /** Shows what `work` finds. A newer request wins, and a lost sign-in goes back to signing in. */
  async _load(work) {
    const run = ++this._run;
    this._ask = null;
    this._view = { name: "loading" };
    this._draw();
    let view;
    try {
      view = await work();
    } catch (err) {
      view = err?.code === "signed_out" ? { name: "signin" } : { name: "failed", text: this._fault(err), again: () => this._load(work) };
    }
    if (run !== this._run) return;
    this._view = view;
    this._draw();
  }

  /** Does something from a form or button: no double clicks, and a clear message when it fails. */
  async _do(element, work) {
    const box = element.closest("form, .ask, .message, .micro");
    const buttons = [...box.querySelectorAll("button")];
    buttons.forEach((b) => (b.disabled = true));
    try {
      await work();
    } catch (err) {
      if (err?.code === "signed_out") {
        this._view = { name: "signin" };
        this._draw();
        return;
      }
      let fault = box.querySelector(":scope > .fault");
      if (!fault) {
        fault = document.createElement("p");
        fault.className = "fault";
        fault.setAttribute("role", "alert");
        box.append(fault);
      }
      fault.textContent = this._fault(err);
    }
    buttons.forEach((b) => (b.disabled = false));
  }

  async _listView() {
    const f = this._filter;
    const query = { show: f.show };
    if (f.show !== "mine") {
      const language = f.language ?? this._lang;
      if (language) query.language = language;
      if (f.crop) query.crop = f.crop;
      if (f.q) query.q = f.q;
    }
    const { posts, next } = await this._get("posts", query);
    return { name: "list", posts, next, query };
  }

  _showList() {
    return this._load(() => this._listView());
  }

  /** Only the messages change, so the search field keeps its cursor. */
  async _refilter() {
    const run = ++this._run;
    let view;
    try {
      view = await this._listView();
    } catch (err) {
      view = err?.code === "signed_out" ? { name: "signin" } : { name: "failed", text: this._fault(err), again: () => this._showList() };
    }
    if (run !== this._run) return;
    this._view = view;
    const results = this.shadowRoot.querySelector("#results");
    if (view.name !== "list" || !results) {
      this._draw();
      return;
    }
    results.innerHTML = this._results();
    this._wireResults();
  }

  _showPost(id) {
    return this._load(async () => ({ name: "post", ...(await this._get(`posts/${id}`)) }));
  }

  /** Reads the open conversation again without an empty screen in between. */
  async _refreshPost(note) {
    const id = this._view.post.id;
    const fresh = await this._get(`posts/${id}`);
    if (this._view.name !== "post" || this._view.post.id !== id) return;
    this._ask = null;
    this._view = { name: "post", ...fresh, note };
    this._draw(false);
  }

  _showMember(after) {
    return this._load(async () => ({ name: "member", after, blocks: this._status.member ? (await this._get("blocks")).blocks : [] }));
  }

  // ---------- drawing ----------

  _draw(top = true) {
    const v = this._view;
    const page = {
      loading: () => `<p class="muted" role="status">${esc(this._t("loading"))}</p>`,
      failed: () => `<p role="alert">${esc(v.text)}</p><button class="primary" id="retry">${esc(this._t("retry"))}</button>`,
      signin: () => this._signin(),
      code: () => this._code(),
      list: () => this._list(),
      post: () => this._post(),
      write: () => this._write(),
      member: () => this._member(),
    }[v.name]();
    this.shadowRoot.innerHTML = `<style>${STYLES}</style><div class="micro">${page}</div>`;
    this._wire();
    if (top && ["post", "write", "member"].includes(v.name)) {
      this.scrollIntoView({ block: "start" });
      this.shadowRoot.querySelector("h2")?.focus({ preventScroll: true });
    }
  }

  _on(selector, event, handler) {
    this.shadowRoot.querySelectorAll(selector).forEach((el) =>
      el.addEventListener(event, (ev) => {
        if (event === "submit") ev.preventDefault();
        handler(el, ev);
      })
    );
  }

  _wire() {
    const v = this._view;
    this._on("#retry", "click", () => v.again());
    this._on("#back", "click", () => this._showList());
    if (v.name === "signin" || v.name === "code") this._wireSignin();
    if (v.name === "list") this._wireList();
    if (v.name === "post") this._wirePost();
    if (v.name === "write") this._wireWrite();
    if (v.name === "member") this._wireMember();
  }

  _back() {
    return `<button class="link" id="back">‹ ${esc(this._t("back"))}</button>`;
  }

  _options(pairs, chosen) {
    return pairs.map(([value, label]) => `<option value="${esc(value)}" ${value === chosen ? "selected" : ""}>${esc(label)}</option>`).join("");
  }

  _cropOptions(none, chosen) {
    const crops = [...this._context.crops].sort((a, b) => a.name.localeCompare(b.name, this._lang)).map((c) => [c.id, c.name]);
    return this._options([["", this._t(none)], ...crops], chosen || "");
  }

  _cropName(id) {
    return this._context.crops.find((c) => c.id === id)?.name;
  }

  _ago(time) {
    const minutes = Math.max(0, Math.round((Date.now() - time) / 60000));
    const f = new Intl.RelativeTimeFormat(this._lang, { numeric: "auto" });
    if (minutes < 1) return f.format(0, "second");
    if (minutes < 60) return f.format(-minutes, "minute");
    if (minutes < 1440) return f.format(-Math.round(minutes / 60), "hour");
    if (minutes < 10080) return f.format(-Math.round(minutes / 1440), "day");
    return new Date(time).toLocaleDateString(this._lang === "en" ? "en-GB" : this._lang, { day: "numeric", month: "long", year: "numeric" });
  }

  _byline(m) {
    const zone = TEXTS[m.author.zone] ? `, ${this._t(m.author.zone)}` : "";
    return `<p class="by"><b>${esc(m.mine ? this._t("you") : m.author.name)}</b>${esc(zone)} · ${esc(this._ago(m.created_at))}${m.edited_at ? ` · ${esc(this._t("edited"))}` : ""}</p>`;
  }

  // ---------- signing in ----------

  _signin() {
    return `<form class="box narrow" id="signin"><h2>${esc(this._t("signin_title"))}</h2><p>${esc(this._t("signin_text"))}</p>
      <label>${esc(this._t("email"))}<input name="email" type="email" required autocomplete="email" maxlength="254" value="${esc(this._typed)}"></label>
      <div class="buttons"><button class="primary">${esc(this._t("send_code"))}</button></div></form>`;
  }

  _code() {
    return `<form class="box narrow" id="code"><h2>${esc(this._t("code_title"))}</h2><p>${esc(this._t("code_text", this._typed))}</p>
      <label>${esc(this._t("code"))}<input name="code" required inputmode="numeric" autocomplete="one-time-code" maxlength="12"></label>
      <div class="buttons"><button class="primary">${esc(this._t("signin"))}</button><button type="button" class="soft" id="other">${esc(this._t("other_email"))}</button></div></form>`;
  }

  _wireSignin() {
    this._on("#signin", "submit", (form) =>
      this._do(form, async () => {
        this._typed = form.elements.email.value.trim();
        await this._send("request_code", { email: this._typed, language: this._lang });
        this._view = { name: "code" };
        this._draw();
        this.shadowRoot.querySelector("input").focus();
      })
    );
    this._on("#code", "submit", (form) =>
      this._do(form, async () => {
        await this._send("sign_in", { email: this._typed, code: form.elements.code.value });
        await this._start();
      })
    );
    this._on("#other", "click", () => {
      this._view = { name: "signin" };
      this._draw();
    });
  }

  // ---------- the list ----------

  _list() {
    const { member, news } = this._status;
    const f = this._filter;
    const shows = ["all", "open", ...(member ? ["mine"] : [])];
    return `<div class="top"><p class="muted">${esc(this._t("intro"))}</p>
        <div class="buttons"><button class="primary" id="write">${esc(this._t("write"))}</button>${member ? `<button class="soft" id="profile">${esc(this._t("profile"))}</button>` : ""}</div></div>
      <div class="filters" role="group" aria-label="${esc(this._t("messages"))}">${shows
        .map((s) => `<button data-show="${s}" aria-pressed="${s === f.show}">${esc(this._t(s))}${s === "mine" && news ? ` <small>${esc(news)}</small>` : ""}</button>`)
        .join("")}</div>
      ${f.show === "mine" ? "" : `<div class="tools">
        <label>${esc(this._t("search"))}<input id="q" type="search" maxlength="60" value="${esc(f.q)}"></label>
        <label>${esc(this._t("crop"))}<select id="crop">${this._cropOptions("all_crops", f.crop)}</select></label>
        <label>${esc(this._t("language"))}<select id="language">${this._options([["", this._t("all_languages")], ...Object.entries(LANGUAGES)], f.language ?? this._lang)}</select></label></div>`}
      <div id="results">${this._results()}</div>
      <p class="account muted">${esc(this._t("signed_in_as", this._email))} <button class="link" id="signout">${esc(this._t("signout"))}</button></p>`;
  }

  _results() {
    const { posts, next } = this._view;
    if (!posts.length) return `<p class="empty">${esc(this._t("none"))}</p>`;
    return `<div class="posts">${posts.map((p) => this._row(p)).join("")}</div>
      ${next ? `<p class="more"><button class="soft" id="older">${esc(this._t("older"))}</button></p>` : ""}`;
  }

  _row(p) {
    const crop = this._cropName(p.crop_id);
    return `<button class="post" data-post="${esc(p.id)}"><img src="/moestuin_static/icons/${crop ? esc(p.crop_id) : "sprout"}.svg?v=${esc(this._context.version)}" alt="">
      <span class="in"><span class="tags"><i class="tag ${esc(p.kind)}">${esc(this._t(p.kind))}</i>${crop ? `<small>${esc(crop)}</small>` : ""}${p.answer_id ? `<small class="good">✓ ${esc(this._t("answered"))}</small>` : ""}${p.status === "visible" ? "" : `<small class="bad">${esc(this._t(p.status))}</small>`}</span>
      <b lang="${esc(p.language)}">${esc(p.title)}</b><span class="cut" lang="${esc(p.language)}">${esc(p.body)}</span>
      <small>${esc(p.mine ? this._t("you") : p.author.name)}${TEXTS[p.author.zone] ? `, ${esc(this._t(p.author.zone))}` : ""} · ${esc(this._ago(p.created_at))}</small>
      <small>${esc(this._t("replies", p.replies))}${p.thanks ? ` · ${esc(this._t("thanks", p.thanks))}` : ""}</small></span></button>`;
  }

  _wireList() {
    this._on("#write", "click", () => this._openWrite());
    this._on("#profile", "click", () => this._showMember());
    this._on("[data-show]", "click", (el) => {
      this._filter.show = el.dataset.show;
      this._load(async () => {
        const view = await this._listView();
        if (this._filter.show === "mine" && this._status.news) {
          await this._change("POST", "seen");
          this._status.news = 0;
        }
        return view;
      });
    });
    this._on("#q", "input", (el) => {
      this._filter.q = el.value.trim();
      clearTimeout(this._wait);
      this._wait = setTimeout(() => this._view.name === "list" && this._refilter(), 350);
    });
    this._on("#crop, #language", "change", (el) => {
      this._filter[el.id] = el.value;
      this._refilter();
    });
    this._on("#signout", "click", (el) =>
      this._do(el, async () => {
        await this._send("sign_out");
        this._typed = "";
        this._view = { name: "signin" };
        this._draw();
      })
    );
    this._wireResults();
  }

  _wireResults() {
    this._on("[data-post]", "click", (el) => this._showPost(el.dataset.post));
    this._on("#older", "click", (el) =>
      this._do(el, async () => {
        const view = this._view;
        const page = await this._get("posts", { ...view.query, before: String(view.next) });
        if (view !== this._view) return;
        view.posts = [...view.posts, ...page.posts];
        view.next = page.next;
        this.shadowRoot.querySelector("#results").innerHTML = this._results();
        this._wireResults();
      })
    );
  }

  // ---------- one conversation ----------

  _post() {
    const { post, replies, note } = this._view;
    const crop = this._cropName(post.crop_id);
    const sorted = [...replies.filter((r) => r.id === post.answer_id), ...replies.filter((r) => r.id !== post.answer_id)];
    return `${this._back()}<div role="status">${note ? `<p class="done">${esc(note)}</p>` : ""}</div>
      <article class="box"><p class="tags"><i class="tag ${esc(post.kind)}">${esc(this._t(post.kind))}</i>${crop ? `<small>${esc(crop)}</small>` : ""}</p>
        <h2 tabindex="-1" lang="${esc(post.language)}">${esc(post.title)}</h2>${this._message(post)}</article>
      <h3>${esc(replies.length ? this._t("replies", replies.length) : this._t("no_replies"))}</h3>
      ${sorted.map((r) => `<article class="box ${r.id === post.answer_id ? "best" : ""}">${r.id === post.answer_id ? `<p class="good">✓ ${esc(this._t("helped"))}</p>` : ""}${this._message(r)}</article>`).join("")}
      ${post.status !== "visible" ? "" : this._status.member
        ? `<form class="box" id="reply"><label>${esc(this._t("reply"))}<textarea name="body" required rows="4" maxlength="5000">${esc(this._unsent[post.id])}</textarea></label><div class="buttons"><button class="primary">${esc(this._t("reply_send"))}</button></div></form>`
        : `<button class="primary" id="join">${esc(this._t("reply_name"))}</button>`}`;
  }

  _message(m) {
    const { post } = this._view;
    const why = m.status === "removed" && TEXTS[m.reason] ? this._t(m.reason) : "";
    const button = (what, label, cls = "quiet") => `<button class="${cls}" data-do="${what}" data-id="${esc(m.id)}">${esc(label)}</button>`;
    const buttons = [];
    if (this._status.member) {
      const visible = m.status === "visible";
      if (!m.mine && visible) buttons.push(button("thanks", this._t(m.thanked ? "thanked" : "thank") + (m.thanks ? ` (${m.thanks})` : ""), "soft"));
      if (post.mine && post.kind === "question" && m.parent_id && visible) buttons.push(button("answer", (m.id === post.answer_id ? "✓ " : "") + this._t("helped"), "soft"));
      if (m.status === "removed" && m.mine) buttons.push(button("object", this._t("object"), "soft"));
      if (m.mine && m.status !== "removed") buttons.push(button("edit", this._t("edit")));
      if (m.mine) buttons.push(button("delete", this._t("delete")));
      if (!m.mine && visible) buttons.push(button("report", this._t("report")));
      if (!m.mine) buttons.push(button("block", this._t("block")));
    }
    return `<div class="message">${this._byline(m)}
      ${m.status === "held" ? `<p class="caution">${esc(this._t("held_text"))}</p>` : m.status === "removed" ? `<p class="caution">${esc(this._t("removed_text", why))}</p>` : ""}
      <p class="body" lang="${esc(m.language)}">${esc(m.body)}</p>
      ${(m.mine || !this._status.member) && m.thanks ? `<small class="muted">${esc(this._t("thanks", m.thanks))}</small>` : ""}
      ${buttons.length ? `<div class="buttons">${buttons.join("")}</div>` : ""}${this._ask?.id === m.id ? this._askForm(m) : ""}</div>`;
  }

  /** The small form under a message: sure to delete, why report, and so on. */
  _askForm(m) {
    const { what } = this._ask;
    const inside = {
      delete: () => `<p>${esc(this._t(m.parent_id ? "delete_reply_sure" : "delete_sure"))}</p>`,
      block: () => `<p>${esc(this._t("block_sure", m.author.name))}</p>`,
      edit: () => `<label>${esc(this._t("reply"))}<textarea name="body" required rows="4" maxlength="5000">${esc(m.body)}</textarea></label>`,
      object: () => `<label>${esc(this._t("object_why"))}<textarea name="note" required rows="3" maxlength="500"></textarea></label>`,
      report: () => `<label>${esc(this._t("reason"))}<select name="reason">${this._options(REASONS.map((r) => [r, this._t(r)]))}</select></label>
        <label>${esc(this._t("note"))}<textarea name="note" rows="2" maxlength="500"></textarea></label><p class="muted">${esc(this._t("report_text"))}</p>`,
    }[what]();
    return `<form class="ask">${inside}<div class="buttons"><button class="primary">${esc(this._t(what === "edit" ? "save" : what))}</button><button type="button" class="soft" id="cancel">${esc(this._t("cancel"))}</button></div></form>`;
  }

  _wirePost() {
    const { post, replies } = this._view;
    const find = (id) => [post, ...replies].find((m) => m.id === id);
    this._on("#join", "click", () => this._showMember(() => this._showPost(post.id)));
    this._on("#reply textarea", "input", (el) => (this._unsent[post.id] = el.value));
    this._on("#reply", "submit", (form) =>
      this._do(form, async () => {
        const { message } = await this._change("POST", `posts/${post.id}/replies`, { body: form.elements.body.value, language: this._lang });
        delete this._unsent[post.id];
        await this._refreshPost(this._sent(message));
      })
    );
    this._on("[data-do]", "click", (el) => {
      const m = find(el.dataset.id);
      const what = el.dataset.do;
      if (what === "thanks") return this._do(el, async () => {
        await this._change(m.thanked ? "DELETE" : "PUT", `messages/${m.id}/thanks`);
        await this._refreshPost();
      });
      if (what === "answer") return this._do(el, async () => {
        await this._change("PUT", `posts/${post.id}/answer`, { reply: m.id === post.answer_id ? null : m.id });
        await this._refreshPost();
      });
      if (what === "edit" && !m.parent_id) return this._openWrite(m);
      this._ask = this._ask?.id === m.id && this._ask.what === what ? null : { id: m.id, what };
      this._draw(false);
      this.shadowRoot.querySelector(".ask :is(textarea, select, button)")?.focus();
    });
    this._on("#cancel", "click", () => {
      this._ask = null;
      this._draw(false);
    });
    this._on(".ask", "submit", (form) => {
      const m = find(this._ask.id);
      const value = (name) => form.elements[name]?.value ?? "";
      this._do(form, async () => {
        const { what } = this._ask;
        if (what === "delete" || what === "block") {
          await (what === "delete" ? this._change("DELETE", `messages/${m.id}`) : this._change("PUT", `blocks/${m.author.id}`));
          return m.parent_id ? this._refreshPost() : this._showList();
        }
        if (what === "edit") {
          const { message } = await this._change("PUT", `messages/${m.id}`, { body: value("body"), language: m.language });
          return this._refreshPost(this._sent(message));
        }
        await this._change("POST", `messages/${m.id}/report`, { reason: what === "object" ? "appeal" : value("reason"), note: value("note") });
        return this._refreshPost(this._t("reported"));
      });
    });
  }

  _sent(message) {
    return this._t(message.status === "held" ? "posted_held" : "posted");
  }

  // ---------- writing ----------

  _openWrite(edit) {
    if (!this._status.member) return this._showMember(() => this._openWrite(edit));
    this._run++;
    this._view = { name: "write", edit };
    this._draw();
  }

  _write() {
    const { edit } = this._view;
    const d = edit || (this._draft ??= { kind: "question", title: "", body: "", crop_id: "", language: this._lang });
    return `${this._back()}<form class="box" id="message"><h2 tabindex="-1">${esc(this._t(edit ? "edit_title" : "write"))}</h2>
      <fieldset class="kinds"><legend>${esc(this._t("kind"))}</legend>${KINDS.map((k) => `<label><input type="radio" name="kind" value="${k}" ${k === d.kind ? "checked" : ""}>${esc(this._t(k))}</label>`).join("")}</fieldset>
      <label>${esc(this._t("title"))}<input name="title" required minlength="5" maxlength="120" value="${esc(d.title)}"></label>
      <label>${esc(this._t("text"))}<textarea name="body" required minlength="10" maxlength="5000" rows="8">${esc(d.body)}</textarea></label>
      <div class="tools"><label>${esc(this._t("about"))}<select name="crop_id">${this._cropOptions("no_crop", d.crop_id)}</select></label>
        <label>${esc(this._t("language"))}<select name="language">${this._options(Object.entries(LANGUAGES), d.language)}</select></label></div>
      <p class="muted">${esc(this._t("public", this._status.member.name))}</p>
      <div class="buttons"><button class="primary">${esc(this._t(edit ? "save" : "post"))}</button></div></form>`;
  }

  _wireWrite() {
    const { edit } = this._view;
    const read = (form) => Object.fromEntries(new FormData(form));
    if (!edit) this._on("#message", "input", (form) => (this._draft = read(form)));
    this._on("#message", "submit", (form) =>
      this._do(form, async () => {
        const draft = read(form);
        const { message } = await this._change(edit ? "PUT" : "POST", edit ? `messages/${edit.id}` : "posts", { ...draft, crop_id: draft.crop_id || null });
        if (!edit) this._draft = null;
        await this._showPost(message.id);
        if (this._view.name === "post") {
          this._view.note = this._sent(message);
          this._draw();
        }
      })
    );
  }

  // ---------- the screen name ----------

  _member() {
    const { member } = this._status;
    const { blocks } = this._view;
    return `${this._back()}<form class="box" id="member"><h2 tabindex="-1">${esc(this._t(member ? "profile" : "join_title"))}</h2><p>${esc(this._t("join_text"))}</p>
      <label>${esc(this._t("name"))}<input name="name" required minlength="3" maxlength="30" autocomplete="nickname" value="${esc(member?.name)}"></label>
      <label class="tick"><input type="checkbox" name="zone" ${!member || member.zone ? "checked" : ""}>${esc(this._t("show_zone", this._t(this._zone)))}</label>
      ${member ? "" : `<div class="rules"><h3>${esc(this._t("rules_title"))}</h3><ul>${RULES.map((r) => `<li>${esc(this._t(r))}</li>`).join("")}</ul><p class="muted">${esc(this._t("rules_text"))}</p></div>
        <label class="tick"><input type="checkbox" name="agreed" required>${esc(this._t("agree"))}</label>`}
      <div class="buttons"><button class="primary">${esc(this._t(member ? "save" : "join"))}</button></div></form>
      ${blocks.length ? `<div class="box"><h3>${esc(this._t("blocked"))}</h3>${blocks.map((b) => `<p class="line"><b>${esc(b.name)}</b><button class="soft" data-unblock="${esc(b.id)}">${esc(this._t("unblock"))}</button></p>`).join("")}</div>` : ""}`;
  }

  _wireMember() {
    const { after } = this._view;
    this._on("#member", "submit", (form) =>
      this._do(form, async () => {
        const { name, zone, agreed } = form.elements;
        this._status = await this._change("PUT", "me", { name: name.value, zone: zone.checked ? this._zone : null, agreed: Boolean(agreed?.checked) });
        if (after) after();
        else await this._showList();
      })
    );
    this._on("[data-unblock]", "click", (el) =>
      this._do(el, async () => {
        await this._change("DELETE", `blocks/${el.dataset.unblock}`);
        await this._showMember(after);
      })
    );
  }
}

const STYLES = `
  :host { display: block; scroll-margin-top: 64px; --surface: #fff; --text: #263022; --muted: #626d59; --green: #3a8345; --green-dark: #2f6f38; --soft: #e3f2d9; --line: rgba(120,130,100,0.45); --bad: #a33a1c; }
  :host([dark]) { --surface: #2a2e23; --text: #eef0e4; --muted: #aab39b; --green: #7cc36d; --green-dark: #a5dc97; --soft: #34432b; --bad: #ff9d80; }
  * { box-sizing: border-box; }
  .micro { color: var(--text); }
  button, input, select, textarea { font: inherit; color: inherit; }
  button { cursor: pointer; }
  button:disabled { opacity: 0.6; }
  :focus-visible { outline: 3px solid var(--green); outline-offset: 2px; }
  h2:focus { outline: none; }
  h2 { margin: 0; font-size: 1.5rem; line-height: 1.2; overflow-wrap: anywhere; }
  h3 { margin: 18px 0 8px; font-size: 1.05rem; }
  p { margin: 0; line-height: 1.45; }
  small { font-size: 0.85rem; }
  .muted, .by { color: var(--muted); }
  .good { color: var(--green-dark); font-weight: 700; }
  .bad, .fault { color: var(--bad); font-weight: 700; }
  .empty, .box { background: var(--surface); border-radius: 18px; padding: 16px; box-shadow: 0 2px 8px rgba(60,70,40,0.08); }
  .box { display: grid; gap: 12px; margin-bottom: 12px; }
  .box h3 { margin: 0; }
  .narrow { max-width: 520px; }
  .best { box-shadow: 0 0 0 2px var(--green); }
  .top { display: flex; flex-wrap: wrap; gap: 12px 20px; justify-content: space-between; align-items: center; margin-bottom: 14px; }
  .buttons { display: flex; flex-wrap: wrap; gap: 8px; }
  .primary, .soft, .quiet { border: none; border-radius: 12px; padding: 9px 16px; min-height: 44px; font-weight: 700; }
  .primary { background: var(--green); color: #fff; }
  :host([dark]) .primary { color: #15200f; }
  .soft { background: var(--soft); color: var(--green-dark); }
  .quiet { background: none; color: var(--muted); font-weight: 400; padding-inline: 10px; }
  .link { background: none; border: none; color: var(--green-dark); font-weight: 700; padding: 6px 0; min-height: 44px; }
  .filters { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 12px; }
  .filters button { border: 1px solid var(--line); background: var(--surface); border-radius: 999px; padding: 6px 14px; min-height: 44px; font-weight: 700; }
  .filters button[aria-pressed="true"] { background: var(--soft); border-color: var(--green); color: var(--green-dark); }
  .filters small { background: #f0c33c; color: #263022; border-radius: 999px; padding: 1px 7px; }
  .tools { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 180px), 1fr)); gap: 10px; }
  #results { margin-top: 14px; }
  label { display: flex; flex-direction: column; gap: 4px; font-size: 0.88rem; color: var(--muted); }
  input, select, textarea { width: 100%; min-width: 0; padding: 10px 12px; border-radius: 12px; border: 1px solid var(--line); background: var(--surface); color: var(--text); font-size: 1rem; }
  textarea { resize: vertical; line-height: 1.45; }
  :host([dark]) :is(input, select, textarea) { color-scheme: dark; }
  .tick, .kinds label { flex-direction: row; align-items: center; gap: 10px; color: var(--text); font-size: 1rem; min-height: 44px; }
  .tick input, .kinds input { width: 20px; height: 20px; flex: none; accent-color: var(--green); }
  .kinds { border: none; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: 0 20px; }
  legend { padding: 0; font-size: 0.88rem; color: var(--muted); }
  .rules { background: var(--soft); border-radius: 14px; padding: 14px 16px; }
  .rules ul { margin: 6px 0; padding-left: 20px; line-height: 1.5; }
  .posts { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 380px), 1fr)); gap: 12px; }
  .post { display: grid; grid-template-columns: 52px 1fr; gap: 14px; align-content: start; text-align: left; border: none; border-radius: 18px; padding: 16px; background: var(--surface); box-shadow: 0 2px 8px rgba(60,70,40,0.08); }
  .post:hover { box-shadow: 0 0 0 2px var(--green); }
  .post img { width: 52px; height: 52px; }
  .post .in { display: grid; gap: 5px; align-content: start; min-width: 0; }
  .post b { font-size: 1.1rem; line-height: 1.25; overflow-wrap: anywhere; }
  .post small { color: var(--muted); }
  .post small.good { color: var(--green-dark); } .post small.bad { color: var(--bad); }
  .cut { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; overflow-wrap: anywhere; line-height: 1.4; }
  .tags { display: flex; flex-wrap: wrap; gap: 4px 10px; align-items: center; }
  .tag { font-style: normal; font-weight: 700; font-size: 0.85rem; border-radius: 8px; padding: 2px 9px; color: #14291f; }
  .question { background: #c4e6f5; } .experience { background: #c3e6b8; } .tip { background: #ffe59a; }
  .more { text-align: center; margin-top: 14px; }
  .account { margin-top: 20px; font-size: 0.9rem; overflow-wrap: anywhere; }
  .message { display: grid; gap: 10px; min-width: 0; }
  .body { white-space: pre-line; overflow-wrap: anywhere; max-width: 70ch; }
  .by { font-size: 0.9rem; }
  .ask { background: var(--soft); border-radius: 14px; padding: 14px; display: grid; gap: 12px; }
  .ask .soft { background: none; }
  .caution { background: #fdf0c8; color: #5c4400; border-radius: 14px; padding: 10px 14px; }
  .done { background: var(--soft); color: var(--green-dark); font-weight: 700; border-radius: 14px; padding: 10px 14px; margin-bottom: 12px; }
  .line { display: flex; justify-content: space-between; align-items: center; gap: 10px; }
`;

if (!customElements.get("moestuin-community")) customElements.define("moestuin-community", MoestuinCommunity);
