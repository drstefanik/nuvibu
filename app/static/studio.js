"use strict";

const byId = id => document.getElementById(id);
const all = (selector, root=document) => Array.from(root.querySelectorAll(selector));
document.documentElement.classList.add("js");

function setupComposer(form) {
  const idea = byId("idea");
  const starters = all("[data-starter]");
  const options = byId("options");
  const theme = byId("theme");
  const bpm = byId("bpm");
  const seconds = byId("seconds");
  const duration = byId("duration");
  const starterField = form.elements.starter_id;
  const starter = () => starters.find(link => link.dataset.starter === starterField.value);

  function syncOptions() {
    byId("customize").setAttribute("aria-expanded", String(options.open));
    const selected = starter();
    const preset = Array.from(theme.options).find(option =>
      option.value === (theme.value || selected?.dataset.theme));
    bpm.placeholder = preset ? "Automatico · " + preset.dataset.bpm : "Automatico";
    bpm.min = preset?.dataset.min || 60;
    bpm.max = preset?.dataset.max || 160;
    byId("direction").placeholder = preset?.dataset.direction || "Adattata al genere. Scrivi qui solo se vuoi personalizzarla.";
    theme.options[0].textContent = selected ? "Automatico · " + theme.querySelector('[value="' + selected.dataset.theme + '"]').textContent : "Automatico";
    const look = byId("look-id");
    look.options[0].textContent = selected ? "Automatico · " + look.querySelector('[value="' + selected.dataset.look + '"]').textContent : "Automatico";
  }

  function selectStarter(link) {
    starterField.value = link?.dataset.starter || "";
    starters.forEach(item => item.setAttribute("aria-pressed", String(item === link)));
    byId("preset-note").hidden = !link;
    syncOptions();
  }
  starters.forEach(link => link.addEventListener("click", event => {
    event.preventDefault();
    if (link === starter()) {
      selectStarter(null);
    } else {
      idea.value = link.dataset.idea;
      selectStarter(link);
    }
    idea.focus();
  }));
  all("[data-use]").forEach(card => card.addEventListener("click", event => {
    event.preventDefault();
    const link = starters.find(item => item.dataset.starter === card.dataset.use);
    idea.value = link.dataset.idea;
    selectStarter(link);
    form.scrollIntoView({block: "start"});
    idea.focus({preventScroll: true});
  }));
  idea.addEventListener("input", () => {
    if (starter() && starter().dataset.idea !== idea.value) selectStarter(null);
  });
  const toggle = byId("customize");
  toggle.addEventListener("click", () => {
    options.open = !options.open;
    if (options.open) options.scrollIntoView({block:"nearest"});
  });
  options.addEventListener("toggle", syncOptions);
  theme.addEventListener("change", syncOptions);
  duration.addEventListener("change", () => {
    const custom = duration.value === "custom";
    byId("custom-length").hidden = !custom;
    seconds.disabled = !custom;
    if (custom) {
      options.open = true;
      seconds.focus();
    }
  });
  seconds.addEventListener("change", () => {
    if (seconds.checkValidity()) duration.selectedOptions[0].textContent = seconds.value + " s";
  });
  form.addEventListener("formdata", ({formData}) => {
    if (!seconds.disabled) formData.set("duration_seconds", seconds.value);
  });
  syncOptions();
}

function setupShelf() {
  const search = byId("search");
  const filter = byId("filter");
  const cards = all(".episode-card");
  const normalize = value => value.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
  function filterEpisodes() {
    const term = normalize(search.value.trim());
    let visible = 0;
    for (const card of cards) {
      card.hidden = !normalize(card.dataset.search).includes(term) ||
        Boolean(filter.value && card.dataset.group !== filter.value);
      if (!card.hidden) visible++;
    }
    byId("results").textContent = visible;
    byId("no-results").hidden = visible !== 0;
  }
  search.addEventListener("input", filterEpisodes);
  filter.addEventListener("change", filterEpisodes);
  byId("reset").addEventListener("click", () => {
    search.value = filter.value = "";
    filterEpisodes();
    search.focus();
  });
  all("img[data-fallback]").forEach(img => {
    function fallback() { img.src = "/static/nuvibu-avatar.png"; }
    if (img.complete && !img.naturalWidth) fallback();
    else img.addEventListener("error", fallback, {once:true});
  });
  window.addEventListener("pageshow", filterEpisodes);
}

function setupStages(nav) {
  const links = all("a",nav);
  const panels = all(".stage");
  function showStage() {
    const hash = location.hash.slice(1);
    const target = byId(hash)?.closest(".stage");
    const id = target && (links.some(link => link.hash === "#" + target.id) ||
      target.id === "character-reference") ? target.id : nav.dataset.current;
    for (const panel of panels) {
      panel.hidden = panel.id !== id;
      if (panel.hidden) all("audio,video", panel).forEach(player => player.pause());
    }
    for (const link of links) {
      if (link.hash === "#" + id) link.setAttribute("aria-current","step");
      else link.removeAttribute("aria-current");
    }
    if (hash === "records") byId("records").open = true;
  }
  showStage();
  window.addEventListener("hashchange", () => {
    showStage();
    if (location.hash !== "#records") nav.scrollIntoView({block:"start"});
  });
  if (panels.some(panel => "#" + panel.id === location.hash)) {
    window.addEventListener("load", () => window.scrollTo(0,0), {once:true});
  }
}

function setupStoryboard(form) {
  const expected = Number(form.dataset.length);
  const total = byId("total");
  const scenes = all(".scene", form);
  const lines = all("#lines option").map(line => line.value).join("\n");
  function validate() {
    let time = 0;
    for (const scene of scenes) {
      const field = name => scene.querySelector('[name="scene_' + name + '"]');
      const cue = field("lyric_cue");
      const action = field("action");
      const start = time;
      time += Number(field("duration_seconds").value);
      scene.querySelector(".timing").textContent = start + "–" + time + " s";
      scene.querySelector(".cue").textContent = cue.value;
      scene.querySelector(".direction").textContent = action.value;
      cue.setCustomValidity(!cue.value.trim() || !lines.includes(cue.value.trim()) ?
        "Scegli un verso del testo approvato." : "");
    }
    const error = time !== expected;
    total.textContent = time + " / " + expected + " s" +
      (error ? " · " + (time < expected ? "Aggiungi " : "Togli ") + Math.abs(time - expected) + " s" : "");
    total.classList.toggle("wrong", error);
    all("button[type=submit]", form).forEach(button => button.disabled = error);
  }
  form.addEventListener("input", validate);
  validate();
}

function pollJob(banner) {
  const message = byId("job-message");
  const stages = {lyrics:"Testo", storyboard:"Scene", music:"Canzone", scenes:"Animazione", render:"Montaggio", qc:"Controllo finale"};
  async function poll() {
    if (!document.hidden) {
      try {
        const response = await fetch("/api/jobs/" + banner.dataset.job, {cache:"no-store"});
        if (response.status === 401) return location.reload();
        if (!response.ok) throw new Error();
        const job = await response.json();
        if (job.retryable || !["pending","running"].includes(job.status)) {
          history.replaceState(null, "", location.pathname);
          return location.reload();
        }
        const stage = stages[job.result?.current_step] || "Produzione";
        message.textContent = job.status === "pending" ? "In coda. La pagina si aggiorna automaticamente." :
          stage + " in corso. Puoi chiudere la pagina e tornare più tardi.";
      } catch {
        message.textContent = "Connessione interrotta. Riprovo a leggere lo stato tra poco.";
      }
    }
    window.setTimeout(poll, 5000);
  }
  window.setTimeout(poll, 3500);
}

// A form error must never wipe the editor or silently resubmit a paid request.
let submitting = false;
const dirty = new Set();
window.addEventListener("beforeunload", event => {
  if (dirty.size) {
    event.preventDefault();
    event.returnValue = "";
  }
});
function formError(form, text) {
  const alert = document.createElement("div");
  alert.className = "form-error alert";
  alert.role = "alert";
  alert.tabIndex = -1;
  form.prepend(alert);
  alert.textContent = text;
  alert.focus();
  alert.scrollIntoView({block:"center"});
}

async function submit(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const button = event.submitter;
  if (submitting) return;
  if ([...dirty].some(other => other !== form) &&
      !window.confirm("Hai modifiche non salvate in un’altra sezione. Vuoi scartarle e continuare?")) return;
  const data = new FormData(form, button || undefined);
  const endpoint = button?.getAttribute("formaction") || form.action;
  submitting = true;
  form.setAttribute("aria-busy","true");
  form.querySelector(".form-error")?.remove();
  const savedLabel = button?.innerHTML;
  if (button && !button.querySelector("img")) button.textContent = "Attendi…";
  try {
    const response = await fetch(endpoint, {method:"POST", body:data, headers:{"X-Studio-Form":"1"}});
    const result = await response.json();
    if (response.ok && result.next?.startsWith("/episodes/")) {
      dirty.clear();
      const next = new URL(result.next, location.origin);
      if (next.pathname === location.pathname && next.search === location.search) {
        history.replaceState(null,"",next);
        location.reload();
      } else location.assign(next);
      return;
    }
    const detail = typeof result.detail === "string" ? result.detail : "";
    if (response.status === 401) {
      formError(form,"Sessione scaduta. Accedi in un’altra scheda e riprova qui per conservare le modifiche.");
    } else if (response.status === 503) {
      formError(form,"L’avvio non è confermato. Aggiorna la pagina per controllare lo stato prima di riprovare.");
    } else if (detail.includes("MAX_ESTIMATED_COST") || detail.includes("MAX_DAILY_ESTIMATED_COST")) {
      formError(form,"La spesa stimata supera il limite configurato. Nessuna nuova generazione avviata. " + detail);
    } else {
      formError(form,detail || "Controlla i valori inseriti. Le modifiche sono ancora qui.");
    }
  } catch {
    formError(form, "Impossibile confermare l’esito. Controlla lo stato dell’episodio prima di ripetere l’operazione.");
  }
  if (button) button.innerHTML = savedLabel;
  form.removeAttribute("aria-busy");
  submitting = false;
}

if (byId("composer")) setupComposer(byId("composer"));
if (byId("search")) setupShelf();
if (document.querySelector(".steps")) setupStages(document.querySelector(".steps"));
if (document.querySelector(".storyboard-edit-form")) setupStoryboard(document.querySelector(".storyboard-edit-form"));
if (document.querySelector("[data-job]")) pollJob(document.querySelector("[data-job]"));
for (const form of all("form[data-studio]")) {
  if (form.hasAttribute("data-editor")) form.addEventListener("input", () => dirty.add(form));
  form.addEventListener("invalid", event => {
    const details = event.target.closest("details");
    if (details) details.open = true;
  }, true);
  form.addEventListener("submit", submit);
}
window.addEventListener("pageshow", event => {
  if (event.persisted) location.reload();
});
