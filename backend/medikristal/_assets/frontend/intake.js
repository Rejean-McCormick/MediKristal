"use strict";

const choices = document.querySelector("#choices");
const selection = document.querySelector("#selection");
const feedback = document.querySelector("#feedback");
const legacyId = /^#[0-9a-f-]{36}$/i.test(location.hash) ? location.hash : null;
const tokenKey = "medikristalEpisodeToken";
const statuses = {draft: "Résumé prêt", submitted: "En attente de réception", received: "Reçu",
                  claimed: "Pris en charge", open: "Simulation en cours", closed: "Épisode clôturé"};
let catalogue;
let session = {};
let record;
let current = {screen: "home"};
let trail = [];
let chosen = new Set();
let unspecified = false;
let busy = false;
let pending;

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, char =>
    ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[char]));
}

function button(action, label, value = "", pressed) {
  const state = pressed === undefined ? "" : ` aria-pressed="${pressed}"`;
  return `<button type="button" data-action="${action}" data-value="${esc(value)}"${state}>${esc(label)}</button>`;
}

const options = (...items) => `<div class="intake-options">${items.join("")}</div>`;
const toolbar = (...items) => `<div class="actions">${items.join("")}</div>`;
const family = (id) => catalogue.families.find((item) => item.id === id);
const label = (id) => record?.motifs.find((item) => item.id === id)?.label ?? catalogue.motifs[id];

function notice(message = "") {
  feedback.hidden = !message;
  feedback.textContent = message;
}

async function request(path, method = "GET", body, revision) {
  const headers = {};
  const token = sessionStorage.getItem(tokenKey);
  if (token) headers.Authorization = `Bearer ${token}`;
  if (method !== "GET") {
    headers["Content-Type"] = "application/json";
    const signature = JSON.stringify([token, path, method, body, revision]);
    pending ??= {signature, key: crypto.randomUUID(), path, method, body, revision};
    if (pending.signature !== signature) throw new Error("La demande précédente reste à confirmer.");
    headers["Idempotency-Key"] = pending.key;
    if (revision !== undefined) headers["If-Match"] = `"${revision}"`;
  }
  const response = await fetch("/api/v2/intake" + path, {method, headers, body: JSON.stringify(body), cache: "no-store"});
  const data = await response.json();
  if (method !== "GET" && response.status < 500) pending = undefined;
  if (!response.ok) {
    const error = new Error(data.detail || "Action indisponible.");
    error.status = response.status;
    throw error;
  }
  return data;
}

function move(next) {
  trail.push(current);
  current = next;
  render();
}

function openFamilies(list) {
  move(list.length === 1 ? {screen: "family", id: list[0]} : {screen: "all", list});
}

function renderSelection() {
  selection.hidden = !["home", "all", "family", "guide"].includes(current.screen) || !(chosen.size || unspecified || record);
  if (selection.hidden) return;
  selection.innerHTML = `<h2 id="selection-heading">Problèmes signalés</h2><ul class="intake-selection">
    ${[...chosen].map(id => `<li>${button("remove", "Retirer · " + label(id), id)}</li>`).join("")}
    ${unspecified ? `<li>${button("unset", "Retirer · Problème non précisé")}</li>` : ""}</ul>
    ${toolbar(button("home", "Ajouter un problème"),
      chosen.size || unspecified ? button("save", record ? "Enregistrer les modifications" : "Préparer le résumé") : "")}`;
}

function renderSummary() {
  return `<h2>${esc(statuses[record.status])}</h2>
    ${record.in_simulation ? "<p>Le parcours fictif suit ce même épisode.</p>"
      : "<p>Une évaluation par un professionnel reste nécessaire pour déterminer la suite.</p>"}
    <h3>Ce que vous avez signalé</h3><ul>
      ${record.motifs.map(item => `<li>${esc(item.label)}</li>`).join("")}
      ${record.unspecified ? "<li>Problème non précisé</li>" : ""}</ul>
    ${toolbar(
      record.editable && !current.reviewer && !record.in_simulation ? button("edit", "Modifier les problèmes") : "",
      record.can_simulate ? button("simulate", "Démarrer le parcours fictif") : "",
      record.in_simulation ? `<a href="/episodes?atelier=1#${esc(record.id)}">Ouvrir le parcours</a>` : "",
      !current.reviewer && record.editable && session.submit && record.status === "draft" ? button("submit", "Transmettre à l’équipe") : "",
      current.reviewer && record.status === "submitted" ? button("receive", "Confirmer la réception") : "",
      current.reviewer && record.status === "received" ? button("claim", "Indiquer la prise en charge") : "",
      record.can_export ? button("casefile", "Dossier d’épisode privé") : "",
      current.reviewer ? button("queue", "Retour à la file") : button("refresh", "Actualiser l’état"))}
    <p><a href="https://sante.quebec/aide-et-ressources/services/811/">Québec · Info-Santé et Info-Social 811</a></p>`;
}

function renderFile() {
  const file = current.file;
  return `<p>Révision ${esc(file.episode.revision)} · accès privé</p>
  <h2>Motifs et observations déclarés</h2><ul>${file.observations.map(item => `<li>${esc(item.label)}</li>`).join("")}</ul>
  <h2>Chronologie</h2><ul class="rows">${file.timeline.map(item => `<li>Révision ${item.revision}
    · ${esc(new Date(item.recorded_at).toLocaleString("fr-CA"))}</li>`).join("")}</ul>
  ${file.workflow.mode ? `<p>${file.workflow.results.length} résultat(s) de simulation
    ${file.workflow.review_required ? " · Décision à revoir" : file.workflow.decision ? " · Décision signée" : ""}</p>` : ""}
  ${toolbar(button("back", "Retour au résumé"), button("download", "Télécharger le dossier privé"))}`;
}

function render(focus = true) {
  const back = trail.length ? button("back", "Retour") : "";
  let title;
  let content;
  if (current.screen === "home" || current.screen === "all") {
    const home = current.screen === "home";
    const groups = home ? catalogue.families.filter(item => item.shortcut)
      : current.list ? current.list.map(family) : catalogue.families;
    title = home ? "Qu’est-ce qui vous amène aujourd’hui ?" : "Catégories";
    content = options(...groups.map(item => button("family", item.label, item.id)))
      + toolbar(back, home ? button("all", "Toutes les catégories") : "", button("guide", "Aidez-moi à choisir"));
  } else if (current.screen === "family") {
    const group = family(current.id);
    title = group.label;
    content = options(...group.motifs.map(id => button("add", catalogue.motifs[id], id, chosen.has(id))))
      + toolbar(back, button("guide", "Je ne trouve pas mon problème"));
  } else if (current.screen === "guide") {
    title = "Qu’est-ce qui décrit le mieux la situation ?";
    content = options(...catalogue.guide.map(([name], index) => button("guided", name, index)))
      + toolbar(back, button("unknown", "Je ne sais toujours pas"));
  } else if (current.screen === "summary") {
    title = "Votre prochaine étape";
    content = renderSummary();
  } else if (current.screen === "casefile") {
    title = "Dossier d’épisode privé";
    content = renderFile();
  } else {
    title = current.screen === "queue" ? "File de reprise" : "Mes recueils";
    content = current.rows.length ? options(...current.rows.map(item => button("open",
      new Date(item.updated_at).toLocaleString("fr-CA") + " · " + statuses[item.status], item.id)))
      : "<p>Aucun recueil dans cet espace.</p>";
  }
  choices.innerHTML = `<h1 id="heading" tabindex="-1">${esc(title)}</h1>${content}`;
  renderSelection();
  if (focus) choices.querySelector("h1").focus();
}

function signIn() {
  choices.innerHTML = '<h1 id="heading">Accéder à MediKristal</h1><form id="token-form" class="fields">'
    + '<label>Jeton d’accès<input name="token" type="password" autocomplete="off" required></label>'
    + '<button type="submit">Ouvrir</button></form>';
  choices.querySelector("input").focus();
}

function download() {
  const file = current.file;
  const link = document.createElement("a");
  const url = URL.createObjectURL(new Blob([JSON.stringify(file, null, 2)], {type: "application/json"}));
  link.href = url;
  link.download = `episode-${file.episode.id}-r${file.episode.revision}.json`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

async function openRecord(id, reviewer = false) {
  record = await request("/episodes/" + id);
  current = {screen: "summary", reviewer};
  trail = [];
  render();
}

function reset() {
  chosen = new Set();
  unspecified = false;
  record = undefined;
  current = {screen: "home"};
  trail = [];
  history.replaceState(null, "", "/episodes");
  render();
}

async function perform(action, value, target) {
  if (action === "new") return reset();
  if (action === "auth") {
    if (sessionStorage.getItem(tokenKey) && session.read) {
      sessionStorage.removeItem(tokenKey);
      reset();
      return init();
    }
    return signIn();
  }
  if (["home", "all", "guide"].includes(action)) return move({screen: action});
  if (action === "family") return move({screen: "family", id: value});
  if (action === "guided") return openFamilies(catalogue.guide[Number(value)][1]);
  if (action === "back") {
    current = trail.pop() ?? {screen: "home"};
    return render();
  }
  if (action === "add") {
    chosen.add(value);
    target.setAttribute("aria-pressed", "true");
    notice(label(value) + " figure dans les problèmes signalés.");
    return renderSelection();
  }
  if (action === "remove" || action === "unset") {
    if (action === "remove") chosen.delete(value);
    else unspecified = false;
    return render();
  }
  if (action === "unknown") {
    unspecified = true;
    renderSelection();
    return selection.querySelector('[data-action="save"]').focus();
  }
  if (action === "list" || action === "queue") {
    current = {screen: action, rows: await request(action === "queue" ? "/episodes?queue=true" : "/episodes")};
    return render();
  }
  if (action === "open") return openRecord(value, current.screen === "queue");
  if (action === "refresh") return openRecord(record.id, current.reviewer);
  if (action === "edit") {
    chosen = new Set(record.motifs.map(item => item.id));
    unspecified = record.unspecified;
    return move({screen: "home"});
  }
  if (action === "casefile") {
    const file = await request(`/episodes/${record.id}/casefile?version=2&revision=${record.revision}`);
    return move({screen: "casefile", file});
  }
  if (action === "download") return download();
  if (action === "save") {
    if (!session.collect) return signIn();
    const body = {motifs: [...chosen], unspecified};
    record = record ? await request("/episodes/" + record.id, "PUT", body, record.revision)
      : await request("/episodes", "POST", body);
    current = {screen: "summary"};
    return render();
  }
  if (["simulate", "submit", "receive", "claim"].includes(action)) {
    const path = ["receive", "claim"].includes(action) ? "review/" + action : action;
    record = await request(`/episodes/${record.id}/${path}`, "POST", undefined, record.revision);
    if (action === "simulate") location.assign(`/episodes?atelier=1#${record.id}`);
    else render();
  }
}

async function init() {
  catalogue ??= await request("/catalog");
  try { session = await request("/session"); }
  catch (error) { if (error.status !== 401) throw error; session = {}; }
  document.querySelector('[data-action="list"]').hidden = !session.read;
  document.querySelector('[data-action="queue"]').hidden = !session.review;
  document.querySelector("#practice").hidden = !session.local;
  document.querySelector('[data-action="auth"]').textContent =
    sessionStorage.getItem(tokenKey) && session.read ? "Déconnexion" : "Connexion";
  render(false);
  const id = new URLSearchParams(location.search).get("recueil");
  if (id && session.read) await openRecord(id);
}

document.addEventListener("click", async event => {
  const target = event.target.closest("button[data-action]");
  if (!catalogue || !target || busy) return;
  busy = true;
  try {
    notice();
    if (target.dataset.action === "retry" && pending) {
      const {path, method, body, revision} = pending;
      record = await request(path, method, body, revision);
      if (path.endsWith("/simulate")) location.assign(`/episodes?atelier=1#${record.id}`);
      else {
        current = {screen: "summary", reviewer: current.reviewer};
        render();
      }
    } else if (!pending) {
      await perform(target.dataset.action, target.dataset.value, target);
    }
  } catch (error) {
    if (error.status === 401) signIn();
    if (error.status === 412 && record) await openRecord(record.id, current.reviewer).catch(() => {});
    notice(error.message);
  } finally {
    busy = false;
    if (pending) {
      notice("L’enregistrement reste à confirmer.");
      feedback.insertAdjacentHTML("beforeend", " " + button("retry", "Réessayer la même demande"));
    }
  }
});

document.addEventListener("submit", async event => {
  if (event.target.id !== "token-form") return;
  event.preventDefault();
  sessionStorage.setItem(tokenKey, String(new FormData(event.target).get("token")).trim());
  try { await init(); if (!session.read && !session.collect) { signIn(); notice("Accès indisponible."); } }
  catch (error) { notice(error.message); }
});

if (legacyId) location.replace("/episodes?atelier=1" + legacyId);
else init().catch(error => notice(error.message));
