/*
 * Moestuin step by step: what to do with a plant, from seed to harvest, for beginners.
 * <moestuin-steps> is a small part inside the card: the plants that need something now (mode "today"),
 * or where one plant is (mode "line"). Both open a window with all steps of that plant.
 * The steps themselves are worked out in guidance.py.
 */

const TEXTS = {
  nl: {
    title: "Stap voor stap", intro: "Dit kun je nu doen. Tik op een plant voor uitleg.",
    next: "Nu is er niets te doen. Hierna komt:", all: (n) => `Toon alle ${n}`, less: "Toon minder", no_bed: "Zonder bed",
    now: "Nu", from: (d) => `vanaf ${d}`, about: (d) => `rond ${d}`, until: (d) => `kan tot en met ${d}`, step_of: (n, total) => `Stap ${n} van ${total}`,
    done: "Gedaan", done_on: (d) => `Gedaan op ${d}`, passed: "Voorbij", undo: "Ongedaan maken", other_day: "Wanneer deed je dit?",
    need: "Dit heb je nodig", ready: "Klaar als", weekly: "Elke week", all_steps: "Alle stappen", close: "Sluiten",
    how_to_start: "Hoe wil je beginnen?", routes: { indoors: "Binnen zaaien", outdoors: "Buiten zaaien", young_plant: "Jonge plant kopen", set_out: "Poten", tray: "Binnen kweken" },
    emerged: "Het is opgekomen", harvest: "Ik heb geoogst", finish: "Alles is opgeruimd", well_done: "Goed zo!", upcoming: "Volgende stap", all_done: "Je hebt alle stappen gehad.",
    loading: "Stappen laden…", failed: "De stappen konden niet geladen worden.", retry: "Opnieuw proberen", save_failed: "Vastleggen is niet gelukt. Probeer het nog eens.",
    unknown: "Van deze plant is geen kalender bekend, dus we kunnen er geen stappen bij geven.", feed_next: (d) => `Volgende keer: ${d}`,
    waiting: "Je hoeft nu nog niets te doen.",
  },
  en: {
    title: "Step by step", intro: "This is what you can do now. Tap a plant to see how.",
    next: "There is nothing to do now. Coming up:", all: (n) => `Show all ${n}`, less: "Show less", no_bed: "Without a bed",
    now: "Now", from: (d) => `from ${d}`, about: (d) => `around ${d}`, until: (d) => `possible until ${d}`, step_of: (n, total) => `Step ${n} of ${total}`,
    done: "Done", done_on: (d) => `Done on ${d}`, passed: "Behind you", undo: "Undo", other_day: "When did you do this?",
    need: "What you need", ready: "Ready when", weekly: "Every week", all_steps: "All steps", close: "Close",
    how_to_start: "How do you want to start?", routes: { indoors: "Sow indoors", outdoors: "Sow outdoors", young_plant: "Buy a young plant", set_out: "Plant bulbs or tubers", tray: "Grow indoors" },
    emerged: "It has come up", harvest: "I have harvested", finish: "Everything is cleared up", well_done: "Well done!", upcoming: "Next step", all_done: "You have done all the steps.",
    loading: "Loading the steps…", failed: "The steps could not be loaded.", retry: "Try again", save_failed: "Saving did not work. Please try again.",
    unknown: "There is no calendar for this plant, so we can't give any steps.", feed_next: (d) => `Next time: ${d}`,
    waiting: "There is nothing you need to do yet.",
  },
  fr: {
    title: "Pas à pas", intro: "Voici ce que vous pouvez faire maintenant. Touchez une plante pour l'explication.",
    next: "Rien à faire pour le moment. Ensuite :", all: (n) => `Tout afficher (${n})`, less: "Afficher moins", no_bed: "Sans parcelle",
    now: "Maintenant", from: (d) => `à partir du ${d}`, about: (d) => `vers le ${d}`, until: (d) => `possible jusqu'au ${d}`, step_of: (n, total) => `Étape ${n} sur ${total}`,
    done: "Fait", done_on: (d) => `Fait le ${d}`, passed: "Passé", undo: "Annuler", other_day: "Quand l'avez-vous fait ?",
    need: "Ce qu'il vous faut", ready: "C'est prêt quand", weekly: "Chaque semaine", all_steps: "Toutes les étapes", close: "Fermer",
    how_to_start: "Comment voulez-vous commencer ?", routes: { indoors: "Semer à l'intérieur", outdoors: "Semer dehors", young_plant: "Acheter un jeune plant", set_out: "Mettre en terre", tray: "Cultiver à l'intérieur" },
    emerged: "C'est levé", harvest: "J'ai récolté", finish: "Tout est nettoyé", well_done: "Bravo !", upcoming: "Étape suivante", all_done: "Vous avez terminé toutes les étapes.",
    loading: "Chargement des étapes…", failed: "Les étapes n'ont pas pu être chargées.", retry: "Réessayer", save_failed: "L'enregistrement a échoué. Veuillez réessayer.",
    unknown: "Aucun calendrier n'est connu pour cette plante, nous ne pouvons donc pas proposer d'étapes.", feed_next: (d) => `Prochaine fois : ${d}`,
    waiting: "Vous n'avez encore rien à faire.",
  },
  de: {
    title: "Schritt für Schritt", intro: "Das kannst du jetzt tun. Tippe auf eine Pflanze für die Anleitung.",
    next: "Gerade ist nichts zu tun. Als Nächstes:", all: (n) => `Alle ${n} anzeigen`, less: "Weniger anzeigen", no_bed: "Ohne Beet",
    now: "Jetzt", from: (d) => `ab ${d}`, about: (d) => `um den ${d}`, until: (d) => `möglich bis ${d}`, step_of: (n, total) => `Schritt ${n} von ${total}`,
    done: "Erledigt", done_on: (d) => `Erledigt am ${d}`, passed: "Vorbei", undo: "Rückgängig machen", other_day: "Wann hast du das gemacht?",
    need: "Das brauchst du", ready: "Fertig, wenn", weekly: "Jede Woche", all_steps: "Alle Schritte", close: "Schließen",
    how_to_start: "Wie möchtest du anfangen?", routes: { indoors: "Drinnen säen", outdoors: "Draußen säen", young_plant: "Jungpflanze kaufen", set_out: "Stecken", tray: "Drinnen ziehen" },
    emerged: "Es ist aufgegangen", harvest: "Ich habe geerntet", finish: "Alles ist aufgeräumt", well_done: "Gut gemacht!", upcoming: "Nächster Schritt", all_done: "Du hast alle Schritte geschafft.",
    loading: "Schritte werden geladen…", failed: "Die Schritte konnten nicht geladen werden.", retry: "Erneut versuchen", save_failed: "Speichern hat nicht geklappt. Bitte versuche es noch einmal.",
    unknown: "Für diese Pflanze ist kein Kalender bekannt, deshalb gibt es keine Schritte.", feed_next: (d) => `Nächstes Mal: ${d}`,
    waiting: "Du musst noch nichts tun.",
  },
};

const SHORT_LIST = 5;

const esc = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const langOf = (context) => (TEXTS[context.language] ? context.language : "en");
const isoToday = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
};

// A day like "3 June", with the year when it is not this year.
const dayText = (iso, lang) => {
  const options = { day: "numeric", month: "long" };
  if (iso.slice(0, 4) !== isoToday().slice(0, 4)) options.year = "numeric";
  return new Date(`${iso}T12:00:00`).toLocaleDateString(lang === "en" ? "en-GB" : lang, options);
};

const whenText = (step, lang) => {
  const t = TEXTS[lang];
  if (step.state === "now") return t.now;
  if (step.state === "passed") return t.passed;
  if (step.state === "done") return t.done_on(dayText(step.done_on, lang));
  return (step.about ? t.about : t.from)(dayText(step.from, lang));
};

// Where every plant is: asked once for all parts on the screen, and again when the garden changes.
const store = { key: null, data: null, promise: null };
const sameKey = (a, b) => a && a.length === b.length && a.every((value, i) => value === b[i]);

const loadAll = (context) => {
  const key = [langOf(context), isoToday(), ...context.states];
  if (!sameKey(store.key, key)) {
    store.key = key;
    store.promise = context.hass.connection
      .sendMessagePromise({ type: "moestuin/guidance", language: langOf(context) })
      .then((result) => {
        if (store.key === key) store.data = result.plants;
        return result.plants;
      }, (err) => {
        if (store.key === key) store.key = null; // ask again next time
        throw err;
      });
  }
  return store.promise;
};

let showAll = false;

class MoestuinSteps extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    // Set before the element was defined? Then run it through the setter now.
    if (Object.prototype.hasOwnProperty.call(this, "context")) {
      const context = this.context;
      delete this.context;
      this.context = context;
    }
  }

  // context: { hass, language, dark, states, icon }
  set context(context) {
    this._context = context;
    this.toggleAttribute("dark", context.dark);
    if (store.data) this._render(); // what we knew, so nothing jumps
    loadAll(context).then(() => this._render(), (err) => console.error("Moestuin: could not load the steps", err));
  }

  get context() {
    return this._context;
  }

  _render() {
    const lang = langOf(this._context);
    const html = this.getAttribute("mode") === "line" ? this._line(lang) : this._today(lang);
    this.hidden = !html;
    this.shadowRoot.innerHTML = `<style>${BASE}${INLINE}</style>${html}`;
    this.shadowRoot.querySelectorAll("[data-plant]").forEach((el) =>
      el.addEventListener("click", () => openPlant(this._context, el.dataset.plant))
    );
    this.shadowRoot.querySelector("#more")?.addEventListener("click", () => {
      showAll = !showAll;
      this._render();
      this.shadowRoot.querySelector("#more")?.focus();
    });
  }

  _line(lang) {
    const t = TEXTS[lang];
    const plant = (store.data || []).find((p) => p.uid === this.getAttribute("plant"));
    if (!plant?.step) return "";
    const { step } = plant;
    return `<button class="line ${step.state}" data-plant="${esc(plant.uid)}">
      <ha-icon icon="mdi:shoe-print"></ha-icon>
      <span class="who"><b>${esc(t.title)}</b><span>${esc(step.state === "now" ? `${t.now}: ${step.title}` : `${step.title}, ${whenText(step, lang)}`)}</span></span>
      <span class="count">${step.number}/${plant.steps}</span></button>`;
  }

  _row(plant, lang) {
    const { step } = plant;
    const when = step.state === "now" ? "" : `, ${whenText(step, lang)}`;
    return `<li><button data-plant="${esc(plant.uid)}">${this._context.icon(plant)}
      <span class="who"><b>${esc(plant.name)}</b><span>${esc(step.title)}${esc(when)}</span></span>
      <span class="go" aria-hidden="true">›</span></button></li>`;
  }

  _today(lang) {
    const t = TEXTS[lang];
    const plants = (store.data || []).filter((p) => p.step);
    if (!plants.length) return "";
    const head = `<h3><ha-icon icon="mdi:shoe-print"></ha-icon>${esc(t.title)}</h3>`;
    const now = plants.filter((p) => p.step.state === "now");
    if (!now.length) {
      const first = plants.reduce((a, b) => (b.step.from < a.step.from ? b : a));
      return `<section>${head}<p class="muted">${esc(t.next)}</p><ul>${this._row(first, lang)}</ul></section>`;
    }
    // Per bed, so you can do everything in one spot. Plants without a bed come last.
    const ordered = [...new Set(now.map((p) => p.bed))].sort((a, b) => !a - !b).flatMap((bed) => now.filter((p) => p.bed === bed));
    const shown = showAll ? ordered : ordered.slice(0, SHORT_LIST);
    const beds = [...new Set(shown.map((p) => p.bed))];
    const lists = beds.map((bed) => {
      const title = bed || (beds.length > 1 ? t.no_bed : "");
      return `${title ? `<h4>${esc(title)}</h4>` : ""}<ul>${shown.filter((p) => p.bed === bed).map((p) => this._row(p, lang)).join("")}</ul>`;
    }).join("");
    const more = ordered.length > SHORT_LIST
      ? `<button id="more" aria-expanded="${showAll}">${esc(showAll ? t.less : t.all(ordered.length))}</button>` : "";
    return `<section>${head}<p class="muted">${esc(t.intro)}</p>${lists}${more}</section>`;
  }
}

// ---------- the window with all steps of one plant ----------

let open = null; // there is only one

const openPlant = (context, uid) => {
  open?.close();
  open = document.createElement("moestuin-steps-window");
  document.body.appendChild(open);
  open.show(context, uid);
};

// The card passes a changed garden on to the open window.
export const updateWindow = (context) => open?.update(context);

class MoestuinStepsWindow extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._route = null;
    this._message = "";
    this._error = false;
    this._busy = false;
  }

  show(context, uid) {
    this._context = context;
    this._uid = uid;
    this.shadowRoot.innerHTML = `<style>${BASE}${WINDOW}</style><dialog><div id="content"></div></dialog>`;
    this._dialog = this.shadowRoot.querySelector("dialog");
    this._dialog.addEventListener("close", () => {
      this.remove();
      if (open === this) open = null;
    });
    // A click next to the window closes it.
    this._dialog.addEventListener("click", (ev) => ev.target === this._dialog && this.close());
    this._dialog.showModal();
    this._load();
  }

  close() {
    this._dialog.close();
  }

  update(context) {
    const changed = context.states.some((state, i) => state !== this._context.states[i]);
    this._context = context;
    if (changed && !this._busy) this._load();
  }

  get _lang() {
    return langOf(this._context);
  }

  async _load() {
    const t = TEXTS[this._lang];
    this.toggleAttribute("dark", this._context.dark);
    this._dialog.setAttribute("aria-label", t.title);
    if (!this._data) this._frame(`<p class="muted">${esc(t.loading)}</p>`);
    const request = (this._request = (this._request || 0) + 1);
    try {
      const data = await this._context.hass.connection.sendMessagePromise({ type: "moestuin/guidance", plant: this._uid, language: this._lang });
      if (request !== this._request) return; // a newer answer is on its way
      this._data = data;
      this._render();
    } catch (err) {
      console.error("Moestuin: could not load the steps", err);
      if (request !== this._request) return;
      this._frame(`<p>${esc(t.failed)}</p><button class="primary" id="retry">${esc(t.retry)}</button>`);
      this.shadowRoot.querySelector("#retry").addEventListener("click", () => this._load());
    }
  }

  _frame(html, head = "") {
    const t = TEXTS[this._lang];
    const content = this.shadowRoot.querySelector("#content");
    content.innerHTML = `<header>${head || `<h2>${esc(t.title)}</h2>`}<button class="close" aria-label="${esc(t.close)}">✕</button></header><div class="body">${html}</div>`;
    content.querySelector(".close").addEventListener("click", () => this.close());
  }

  _render() {
    const t = TEXTS[this._lang];
    const { name, bed, routes, started, weekly } = this._data;
    const head = `${this._context.icon(this._data)}<div class="who"><h2>${esc(name)}</h2><span class="muted">${esc([t.title, bed].filter(Boolean).join(" · "))}</span></div>`;
    if (!routes.length) {
      this._frame(`<p>${esc(t.unknown)}</p>`, head);
      return;
    }
    const route = routes.find((r) => r.id === this._route) || routes[0];
    const chips = !started && routes.length > 1
      ? `<fieldset><legend>${esc(t.how_to_start)}</legend>${routes.map((r) => `<button class="chip" data-route="${r.id}" aria-pressed="${r === route}">${esc(t.routes[r.id])}</button>`).join("")}</fieldset>` : "";
    const index = route.steps.findIndex((s) => s.id === route.current);
    const current = route.steps[index];
    const behind = route.steps.filter((s) => s.state === "done" || s.state === "passed").length;
    const bar = `<div class="bar" role="img" aria-label="${esc(t.step_of(index < 0 ? route.steps.length : index + 1, route.steps.length))}">${route.steps
      .map((s, i) => `<i class="${i === index ? "current" : i < behind || s.state === "done" ? "done" : ""}"></i>`).join("")}</div>`;
    const message = `<div role="status">${this._message ? `<div class="cheer">${esc(this._message)}</div>` : ""}</div>
      <div role="alert">${this._error ? `<div class="caution">${esc(t.save_failed)}</div>` : ""}</div>`;
    const main = current
      ? `<section class="current ${current.state}"><div class="label">${esc(t.step_of(index + 1, route.steps.length))} · ${esc(whenText(current, this._lang))}</div>
          <h3><ha-icon icon="${esc(current.icon)}"></ha-icon>${esc(current.title)}</h3>
          ${current.state === "later" ? `<p class="muted">${esc(t.waiting)}</p>` : ""}${this._how(current)}</section>`
      : `<section class="current"><p>${esc(t.all_done)}</p></section>`;
    const every = weekly.length
      ? `<h4>${esc(t.weekly)}</h4><ul class="weekly">${weekly.map((item) => `<li><ha-icon icon="${esc(item.icon)}"></ha-icon><div class="who"><b>${esc(item.title)}</b>${item.due ? ` <em>${esc(t.now)}</em>` : ""}
          <p>${esc(item.text)}</p>${item.date && !item.due ? `<p class="muted">${esc(t.feed_next(dayText(item.date, this._lang)))}</p>` : ""}</div>
          ${item.action ? `<button class="tick" data-weekly="${esc(item.id)}" ${this._busy ? "disabled" : ""} aria-label="${esc(`${t.done}: ${item.title}`)}">${esc(t.done)}</button>` : ""}</li>`).join("")}</ul>` : "";
    const list = route.steps.map((step) => `<li class="${step.state}"><details data-step="${esc(step.id)}"><summary>
        <span class="mark"><ha-icon icon="${step.state === "done" ? "mdi:check" : esc(step.icon)}"></ha-icon></span>
        <span class="who"><b>${esc(step.title)}</b><span class="muted">${esc(whenText(step, this._lang))}</span></span></summary>
        <div class="inside">${this._how(step)}</div></details></li>`).join("");
    const kept = [...this.shadowRoot.querySelectorAll("details[open]")].map((el) => el.dataset.step);
    this._frame(`${chips}${bar}${message}${main}${every}<h4>${esc(t.all_steps)}</h4><ol>${list}</ol>`, head);
    this.shadowRoot.querySelectorAll("details").forEach((el) => (el.open = kept.includes(el.dataset.step)));
    this._wire(route);
  }

  _how(step) {
    const t = TEXTS[this._lang];
    const buttons = { emerged: t.emerged, harvest: t.harvest, finish: t.finish };
    const until = step.state === "now" && step.until ? `<p class="muted">${esc(t.until(dayText(step.until, this._lang)))}</p>` : "";
    // Harvesting goes on after the first basket.
    const open_ = !["done", "passed"].includes(step.state);
    const finish = step.id === "finish";
    const act = open_
      ? `<div class="act">${finish ? "" : `<label>${esc(t.other_day)}<input type="date" value="${isoToday()}" max="${isoToday()}"></label>`}
          <button class="primary" data-done="${esc(step.id)}" ${this._busy ? "disabled" : ""}><ha-icon icon="mdi:check"></ha-icon>${esc(buttons[step.id] || t.done)}</button></div>` : "";
    // "start" is the date a plant was added with, not something that was ticked off here.
    const undo = step.entry_id && step.entry_id !== "start"
      ? `<button class="undo" data-undo="${esc(step.entry_id)}" ${this._busy ? "disabled" : ""}>${esc(t.undo)}</button>` : "";
    return `${until}${step.need ? `<p><b>${esc(t.need)}:</b> ${esc(step.need)}</p>` : ""}
      <ul class="how">${step.how.map((line) => `<li>${esc(line)}</li>`).join("")}</ul>
      ${step.ready ? `<p><b>${esc(t.ready)}:</b> ${esc(step.ready)}</p>` : ""}${act}${undo}`;
  }

  _wire(route) {
    const on = (selector, handler) => this.shadowRoot.querySelectorAll(selector).forEach((el) => el.addEventListener("click", () => handler(el)));
    on("[data-route]", (el) => {
      this._route = el.dataset.route;
      this._message = "";
      this._render();
      this.shadowRoot.querySelector(`[data-route="${this._route}"]`)?.focus();
    });
    on("[data-done]", (el) => {
      const step = route.steps.find((s) => s.id === el.dataset.done);
      if (step.id === "finish") this._finish();
      else this._log(step, el.closest(".act").querySelector("input").value || isoToday());
    });
    on("[data-weekly]", (el) => this._log(this._data.weekly.find((item) => item.id === el.dataset.weekly), isoToday()));
    on("[data-undo]", (el) => this._save("remove_log_entry", { plant: this._uid, entry_id: el.dataset.undo }, ""));
  }

  _log(item, date) {
    const data = { plant: this._uid, action: item.action, date };
    // The diary knows "cared for"; the job and the note say what it was.
    if (item.job) Object.assign(data, { job: item.job, notes: item.title });
    return this._save("log_action", data, TEXTS[this._lang].well_done);
  }

  async _save(service, data, message) {
    const { hass } = this._context;
    this._busy = true;
    this._error = false;
    this._message = "";
    this._render();
    try {
      await hass.callService("moestuin", service, data);
      this._message = message;
    } catch (err) {
      console.error("Moestuin: could not record the step", err);
      this._error = true;
    }
    this._busy = false;
    if (this._error) {
      this._render();
      return;
    }
    await this._load();
    this.shadowRoot.querySelector(".body")?.scrollTo({ top: 0 });
  }

  async _finish() {
    const { hass, garden } = this._context;
    this._busy = true;
    this._error = false;
    this._render();
    try {
      await hass.callService("todo", "update_item", { item: this._uid, status: "completed" }, { entity_id: garden });
      this.close();
    } catch (err) {
      console.error("Moestuin: could not finish the plant", err);
      this._busy = false;
      this._error = true;
      this._render();
    }
  }
}

const BASE = `
  :host { --surface: #fff; --back: #fbf7ec; --text: #263022; --muted: #626d59; --green: #3a8345; --green-dark: #2f6f38; --soft: #e3f2d9; --line: rgba(120,130,100,0.25); color: var(--text); }
  :host([dark]) { --surface: #2a2e23; --back: #1f2219; --text: #eef0e4; --muted: #aab39b; --green: #7cc36d; --green-dark: #a5dc97; --soft: #34432b; }
  :host([hidden]) { display: none; }
  * { box-sizing: border-box; }
  button { font: inherit; color: inherit; cursor: pointer; background: none; border: none; padding: 0; text-align: left; }
  button:disabled { cursor: default; opacity: 0.45; }
  :focus-visible { outline: 3px solid var(--green); outline-offset: 2px; }
  h2, h3, h4, p { margin: 0; }
  p { line-height: 1.45; }
  ul, ol { list-style: none; margin: 0; padding: 0; }
  .muted { color: var(--muted); }
  .who { flex: 1; min-width: 0; line-height: 1.3; }
  .who > span { display: block; font-size: 0.88rem; }
`;

const INLINE = `
  :host { display: block; }
  section { background: var(--surface); border-radius: 18px; padding: 14px 16px; margin-top: 14px; box-shadow: 0 2px 8px rgba(60,70,40,0.08); }
  h3 { display: flex; align-items: center; gap: 8px; font-size: 1.05rem; color: var(--green-dark); --mdc-icon-size: 20px; }
  section > p { font-size: 0.88rem; margin: 2px 0 4px; }
  h4 { font-size: 0.86rem; color: var(--muted); margin: 10px 0 0; }
  li + li { border-top: 1px solid var(--line); }
  li button { display: flex; align-items: center; gap: 12px; width: 100%; min-height: 52px; padding: 5px 2px; }
  li img { width: 36px; height: 36px; flex: none; }
  .go { flex: none; font-size: 1.5rem; line-height: 1; color: var(--green); }
  #more { margin-top: 6px; min-height: 40px; font-weight: 700; color: var(--green-dark); }
  .line { display: flex; align-items: center; gap: 10px; width: 100%; min-height: 48px; padding: 7px 12px; border-radius: 12px; background: var(--back); --mdc-icon-size: 20px; }
  .line.now { background: var(--soft); color: var(--green-dark); }
  .line .count { flex: none; font-size: 0.82rem; font-weight: 700; }
`;

const WINDOW = `
  dialog { border: none; padding: 0; width: min(620px, 100vw); max-width: none; height: fit-content; max-height: min(92dvh, 1000px); border-radius: 22px; background: var(--back); color: var(--text); font-family: var(--paper-font-body1_-_font-family, Roboto, sans-serif); overflow: hidden; }
  dialog::backdrop { background: rgba(20, 28, 14, 0.55); }
  #content { display: flex; flex-direction: column; max-height: inherit; }
  header { flex: none; display: flex; align-items: center; gap: 12px; padding: 14px 16px; background: var(--surface); }
  header img { width: 48px; height: 48px; flex: none; }
  h2 { font-size: 1.25rem; line-height: 1.2; }
  .close { flex: none; margin-left: auto; width: 44px; height: 44px; border-radius: 50%; text-align: center; font-size: 1.1rem; background: var(--back); }
  .body { overflow-y: auto; padding: 14px 16px 24px; }
  fieldset { border: none; margin: 0 0 14px; padding: 0; display: flex; flex-wrap: wrap; gap: 8px; }
  legend { font-weight: 700; padding: 0; margin-bottom: 8px; }
  .chip { min-height: 40px; padding: 8px 14px; border-radius: 999px; background: var(--surface); border: 1.5px solid var(--line); }
  .chip[aria-pressed="true"] { background: var(--soft); border-color: var(--green); color: var(--green-dark); font-weight: 700; }
  .bar { display: flex; gap: 4px; margin-bottom: 14px; }
  .bar i { flex: 1; height: 7px; border-radius: 4px; background: var(--line); }
  .bar .done { background: var(--green); }
  .bar .current { background: #e8a317; }
  .cheer { background: var(--soft); color: var(--green-dark); font-weight: 700; border-radius: 14px; padding: 10px 14px; margin-bottom: 12px; }
  .caution { background: #fdf0c8; color: #5c4400; border-radius: 14px; padding: 10px 14px; margin-bottom: 12px; }
  .current { background: var(--surface); }
  section { border-radius: 18px; padding: 16px; box-shadow: 0 2px 8px rgba(60,70,40,0.08); }
  .label { font-size: 0.86rem; font-weight: 700; color: var(--muted); }
  .now .label { color: var(--green-dark); }
  h3 { display: flex; align-items: center; gap: 10px; font-size: 1.3rem; margin: 4px 0 8px; --mdc-icon-size: 26px; }
  h3 ha-icon { color: var(--green); }
  section p, .inside p { margin: 8px 0; }
  .how { display: grid; gap: 8px; margin: 10px 0; padding-left: 20px; list-style: disc; line-height: 1.45; }
  .how li::marker { color: var(--green); }
  .act { display: flex; flex-wrap: wrap; align-items: end; gap: 12px; margin-top: 14px; }
  label { font-size: 0.86rem; color: var(--muted); display: grid; gap: 4px; }
  input { font: inherit; font-size: 1rem; color: var(--text); background: var(--back); border: 1.5px solid var(--line); border-radius: 12px; min-height: 46px; padding: 8px 12px; color-scheme: light; }
  :host([dark]) input { color-scheme: dark; }
  .primary { display: inline-flex; align-items: center; gap: 8px; background: var(--green); color: #fff; border-radius: 12px; min-height: 46px; padding: 9px 18px; font-weight: 700; --mdc-icon-size: 20px; }
  :host([dark]) .primary { color: #15200f; }
  .undo { min-height: 40px; color: var(--muted); text-decoration: underline; }
  h4 { font-size: 1.02rem; margin: 22px 0 8px; }
  .weekly, ol { background: var(--surface); border-radius: 18px; padding: 4px 16px; box-shadow: 0 2px 8px rgba(60,70,40,0.08); }
  .weekly li { display: flex; gap: 12px; padding: 12px 0; --mdc-icon-size: 22px; }
  .weekly ha-icon { flex: none; color: var(--green); }
  .weekly p { font-size: 0.92rem; margin-top: 2px; }
  .weekly li + li, ol > li + li { border-top: 1px solid var(--line); }
  em { font-style: normal; font-size: 0.78rem; font-weight: 700; background: #fdf0c8; color: #5c4400; border-radius: 999px; padding: 2px 8px; }
  .tick { flex: none; align-self: center; border-radius: 12px; min-height: 40px; padding: 7px 13px; font-weight: 700; font-size: 0.88rem; background: var(--soft); color: var(--green-dark); }
  summary { display: flex; align-items: center; gap: 12px; min-height: 56px; cursor: pointer; list-style: none; }
  summary::-webkit-details-marker { display: none; }
  summary::after { content: "›"; font-size: 1.4rem; color: var(--muted); transform: rotate(90deg); }
  details[open] summary::after { transform: rotate(-90deg); }
  .mark { flex: none; width: 34px; height: 34px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; background: var(--back); color: var(--muted); --mdc-icon-size: 19px; }
  .done .mark { background: var(--green); color: #fff; }
  .now .mark { background: #e8a317; color: #2b1d00; }
  .passed summary b { color: var(--muted); font-weight: 400; }
  .inside { padding: 0 0 14px 46px; }
  @media (max-width: 640px) {
    dialog { margin: auto 0 0; border-radius: 22px 22px 0 0; }
    .inside { padding-left: 0; }
  }
`;

if (!customElements.get("moestuin-steps")) customElements.define("moestuin-steps", MoestuinSteps);
if (!customElements.get("moestuin-steps-window")) customElements.define("moestuin-steps-window", MoestuinStepsWindow);
