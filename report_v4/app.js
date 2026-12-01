/* Local report client. Statistical results always come from the persisted draw. */
"use strict";
const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const number = new Intl.NumberFormat("en-GB");
const percent = new Intl.NumberFormat("en-GB", { maximumFractionDigits: 2 });
const state = { online: false, meta: {}, properties: [], propertyMap: new Map(), filters: {},
  property: null, display: "count", distribution: null, comparison: null, bios: [],
  search: { query: "", offset: 0, limit: 25, total: 0 }, person: null, requestId: 0,
  staticData: null, summary: null, summaryPromise: null, traceLoaded: false, searchRequestId: 0, comparisonRequestId: 0, personRequestId: 0 };
const BIO_FIELDS = [
  ["persona", "Porträtt"], ["cultural_background", "Bakgrund och sammanhang"],
  ["professional_persona", "Arbetsliv och vardag"], ["skills_and_expertise", "Kunskaper och färdigheter"],
  ["hobbies_and_interests", "Intressen"], ["career_goals_and_ambitions", "Planer och ambitioner"],
  ["sports_persona", "Rörelse och idrott"], ["arts_persona", "Konst och kultur"],
  ["travel_persona", "Resor och utflykter"], ["culinary_persona", "Mat och måltider"],
  ["healthcare_persona", "Hälsa och omsorg"]
];
const STAGES = {
  sources: { title: "Begin with evidence and its boundaries", kind: "Local source processing · no language model", text: "Cached statistical tables are accompanied by definitions, reference periods, eligible populations, retrieval receipts, and hashes. A current register state, an annual survey response, and a lifetime event are different observations.", input: "Frozen source tables, metadata, model policies, and reproducible seeds.", output: "A versioned registry. Published observations and model assumptions retain separate origins.", link: "pipeline.html" },
  identity: { title: "Draw names and family birthplaces together", kind: "Statistical joint model · experimental associations", text: "After demographic context, the names-only distribution is coupled to a joint person/mother/father birthplace state. Positive compatibility weights and iterative proportional fitting preserve the declared name and demographic margins. Unresolved name features retain the demographic prior.", input: "Age, registered sex, county, original name spellings, and reconciled SCB margins.", output: "One coherent state, uncertainty, draw probabilities, alternatives, and a replayable receipt. Unsupported parental countries remain unresolved.", link: "../docs/NAME_FAMILY_BIRTHPLACES.md" },
  population: { title: "Build a population before writing stories", kind: "Statistical sampling · full-population analysis", text: "The base record receives eligible properties and explicitly modeled dependencies. The full statistical draw is persisted and queried directly. The hundred biography IDs are selected from this population; their text does not define the population totals.", input: "Fixed demographic and identity context, eligible component distributions, and isolated random streams.", output: "Searchable records, a property dictionary, missingness, actual counts, and comparisons with declared targets.", link: "../docs/POPULATION_ACCEPTANCE_V4.md" },
  life: { title: "Give fixed circumstances a human context", kind: "Recorded language-model stages", text: "Optional plausibility editing retains original and selected values. Established work, family accounting, life history, and concrete details form the writer’s material. Major model inventions stay labeled as model assignments; ordinary fictional actions do not become measured facts.", input: "Fixed facts, measurement meanings, narrative priorities, optional personality interpretation, and original catalogue work tasks.", output: "A validated life record with household, timeline, significant attributes, details, and raw request/response evidence.", link: "pipeline.html" },
  prose: { title: "Write, preserve, and inspect all eleven fields", kind: "Kimi K3.1 requested · verify actual run receipts", text: "The writer receives fixed circumstances, editable everyday material, priorities, and silent constraints. Eleven Swedish fields and two lists are preserved in export. Shape validation checks completeness; content review separately examines chronology, source meaning, natural Swedish, and individuality.", input: "A versioned writer prompt and full per-person context, with recorded model identifier and request parameters.", output: "A complete biography, original model responses, traceable transformations, and explicit acceptance findings.", link: "../docs/RELEASE_NOTES_V4.md" }
};

function node(tag, attrs = {}, ...children) {
  const element = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (key === "class") element.className = value;
    else if (key === "text") element.textContent = value;
    else if (key === "on") Object.entries(value).forEach(([event, handler]) => element.addEventListener(event, handler));
    else if (value !== null && value !== undefined) element.setAttribute(key, value);
  }
  children.flat().forEach(child => { if (child !== null && child !== undefined) element.append(child instanceof Node ? child : document.createTextNode(String(child))); });
  return element;
}
function replace(selector, ...children) { const el = typeof selector === "string" ? $(selector) : selector; el.replaceChildren(...children.flat()); return el; }
function fmt(value) { return Number.isFinite(Number(value)) && value !== null && value !== "" ? number.format(Number(value)) : "—"; }
function labelValue(value, property = {}) {
  if (value === null || value === undefined) return "Unassigned / unavailable";
  const labels = property.value_labels || {};
  if (labels[String(value)] !== undefined) return String(labels[String(value)]);
  if (value === true) return "Yes";
  if (value === false) return "No";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}
function normalizeProperty(p) {
  const label = String(p.label || p.name || p.id || p.key), domain = String(p.domain || p.group || "Other properties").replaceAll("_", " ");
  return { ...p, id: p.id || p.key, label: label.charAt(0).toLocaleUpperCase() + label.slice(1), domain: domain.charAt(0).toLocaleUpperCase() + domain.slice(1), type: p.type || "categorical" };
}
function propertiesArray(value) { return Array.isArray(value) ? value : Object.values(value || {}); }
function completeBiography(bio) {
  const texts = bio.texts || bio.texter;
  if (!texts) return bio.status === "complete" || bio.complete === true;
  return BIO_FIELDS.every(([key, label]) => typeof (texts[key] || texts[label]) === "string" && (texts[key] || texts[label]).trim().split(/\s+/).length >= 8)
    && [bio.skills_and_expertise_list || bio.kunskaper, bio.hobbies_and_interests_list || bio.intressen].every(list => Array.isArray(list) && list.length > 0);
}
function message(selector, text, error = false) { replace(selector, node("div", { class: error ? "error" : "empty large", text })); }
function toast(text) { const el = $("#toast"); el.textContent = text; el.classList.remove("hidden"); clearTimeout(toast.timer); toast.timer = setTimeout(() => el.classList.add("hidden"), 5000); }
async function api(path, params = {}) {
  const base = window.REPORT_API_BASE || "/api";
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => { if (value !== undefined && value !== null && value !== "") query.set(key, typeof value === "object" ? JSON.stringify(value) : String(value)); });
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 120000);
  try {
    const response = await fetch(`${base}${path}${query.size ? `?${query}` : ""}`, { signal: controller.signal, headers: { Accept: "application/json" } });
    if (!response.ok) { let detail = `Dataset request failed (${response.status}).`; try { const body = await response.json(); detail = body.error || body.message || detail; } catch (_) {} throw new Error(detail); }
    return await response.json();
  } finally { clearTimeout(timer); }
}
async function init() {
  drawIllustration(); showStage("sources"); bindEvents();
  try {
    const meta = await api("/metadata");
    state.meta = meta;
    const properties = meta.properties || await api("/properties");
    state.properties = propertiesArray(Array.isArray(properties) ? properties : properties.properties || properties).map(normalizeProperty);
    state.online = true;
  } catch (error) {
    state.online = false;
    try { state.staticData = window.REPORT_DATA || await fetch("report-data.json").then(r => { if (!r.ok) throw new Error("No static summary"); return r.json(); }); }
    catch (_) { state.staticData = window.REPORT_DATA || null; }
    if (state.staticData) {
      state.meta = state.staticData.metadata || state.staticData.meta || state.staticData;
      state.properties = propertiesArray(state.staticData.properties || state.meta.properties).map(normalizeProperty);
    }
  }
  state.propertyMap = new Map(state.properties.map(p => [p.id, p]));
  renderMetadata(); renderPropertyControls();
  loadOverview();
  if (state.properties.length) await selectProperty(state.properties.find(p => p.id === "base.age")?.id || state.properties.find(p => p.role !== "identifier")?.id || state.properties[0].id);
  await loadBios();
  if (state.online) { $("#search-status").textContent = "Search all persisted records. Apply population filters to focus the results, or clear the checkbox for the full dataset."; await searchPeople(0); }
}
function renderMetadata() {
  const m = state.meta;
  const actual = m.materialized_count ?? m.record_count ?? (m.status === "complete" ? m.population_size : null);
  $("#metric-population").textContent = fmt(actual);
  $("#metric-population-note").textContent = actual === null ? "Target: 10,000,000" : `${m.status === "complete" ? "Complete" : "Materialized"} statistical draw · target 10,000,000`;
  $("#metric-properties").textContent = state.properties.length ? fmt(state.properties.filter(p => p.role !== "identifier").length) : "—";
  $("#metric-year").textContent = m.reference_year || m.population_reference_year || "2025";
  $("#connection").textContent = state.online ? "Dataset service connected" : state.staticData ? "Saved summary · service offline" : "Dataset service offline";
  $("#connection").classList.toggle("online", state.online);
  $("#dataset-notice").classList.toggle("offline", !state.online);
  if (state.online) $("#dataset-notice").textContent = `${actual === null ? "Dataset connected." : `${fmt(actual)} statistical records are available.`} Charts and search query the persisted draw. ${m.status && m.status !== "complete" ? `Population status: ${m.status}. ` : ""}Biography and release acceptance are separate checks.`;
  else $("#dataset-notice").textContent = state.staticData ? "You are viewing a saved dataset summary. Unfiltered saved charts and methodology remain available. Full-population filtering, cross-tabs, and name/ID search require the local dataset service; start it using the report instructions." : "The local dataset service is not connected. The methodology below remains readable. Start the report service to explore actual population statistics, search all records, and read saved biographies. No example numbers are being substituted.";
  const metadataParts = [m.recipe, m.name_model, m.seed !== undefined ? `Seed ${m.seed}` : null, m.build_date || m.created_at].filter(Boolean);
  if (metadataParts.length) $("#build-info").textContent = metadataParts.join(" · ");
  ["#filter-form", "#compare-button", "#person-search-form"].forEach(selector => $$("input,select,button", $(selector)).forEach(el => { el.disabled = !state.online; }));
  $("#compare-button").disabled = !state.online;
  $("#search-use-filters").disabled = !state.online;
}
function renderPropertyControls() {
  const list = state.properties.filter(p => p.role !== "identifier");
  for (const selector of ["#filter-property", "#compare-property"]) {
    const select = $(selector); const placeholder = select.options[0]?.textContent || "Choose a property";
    replace(select, node("option", { value: "", text: placeholder }));
    const groups = new Map();
    for (const p of list) { if (!groups.has(p.domain)) groups.set(p.domain, []); groups.get(p.domain).push(p); }
    for (const [domain, props] of groups) select.append(node("optgroup", { label: domain }, props.map(p => node("option", { value: p.id, text: p.label }))));
  }
  renderProperties();
}
function renderProperties() {
  const query = $("#property-search").value.trim().toLocaleLowerCase();
  const properties = state.properties.filter(p => p.role !== "identifier" && `${p.label} ${p.id} ${p.domain} ${p.notes || ""}`.toLocaleLowerCase().includes(query));
  $("#property-count").textContent = `${properties.length} of ${state.properties.filter(p => p.role !== "identifier").length} properties`;
  if (!properties.length) return message("#property-list", state.properties.length ? "No matching properties." : "Connect the dataset service to load its property dictionary.");
  const items = []; let domain = null;
  properties.forEach(p => {
    if (domain !== p.domain) { domain = p.domain; items.push(node("div", { class: "property-group-title", text: domain })); }
    items.push(node("button", { type: "button", class: `property-option${state.property?.id === p.id ? " selected" : ""}`, "aria-pressed": state.property?.id === p.id, on: { click: () => selectProperty(p.id) } }, p.label, node("small", { text: p.id })));
  });
  replace("#property-list", items);
}
async function selectProperty(id) {
  const p = state.propertyMap.get(id); if (!p) return;
  state.property = p; renderProperties();
  $("#property-title").textContent = p.label;
  $("#property-domain").textContent = p.domain;
  $("#property-description").textContent = p.id === "base.age" ? "100+ is stored as 100. The mean uses those stored values; exact ages within the 100+ group are unavailable." : p.description || (Array.isArray(p.notes) ? p.notes[0] : p.notes) || "A recorded statistical property. Consult its source scope and availability before interpreting the distribution.";
  const tags = [p.type, p.unit, (p.reference_period || p.reference_year) && `Reference: ${typeof (p.reference_period || p.reference_year) === "object" ? JSON.stringify(p.reference_period || p.reference_year) : p.reference_period || p.reference_year}`].filter(Boolean);
  replace("#property-evidence", tags.map(text => node("span", { class: "evidence-tag", text })));
  const notes = [];
  if (p.source_ids?.length) notes.push(node("p", {}, node("strong", { text: "Source / model: " }), (p.source_labels?.length ? p.source_labels : p.source_ids).join("; ")));
  const sourceLinks = [...new Set(p.source_urls || [])].flatMap(value => {
    try { const url = new URL(value); return ["https:", "http:"].includes(url.protocol) ? [node("a", { href: url.href, target: "_blank", rel: "noopener noreferrer", text: url.hostname })] : []; }
    catch (_) { return []; }
  });
  if (sourceLinks.length) notes.push(node("p", {}, node("strong", { text: "Publisher links: " }), sourceLinks.flatMap((link, index) => index ? [" · ", link] : [link])));
  if (p.measurement_scale) notes.push(node("p", {}, node("strong", { text: "Measurement: " }), p.measurement_scale));
  const eligibility = p.eligible_population || p.eligibility;
  if (eligibility) notes.push(node("p", {}, node("strong", { text: "Eligibility: " }), typeof eligibility === "string" ? eligibility : JSON.stringify(eligibility)));
  if (p.notes) notes.push(node("p", { text: Array.isArray(p.notes) ? p.notes.join(" ") : String(p.notes) }));
  replace("#property-notes", notes);
  await loadDistribution();
}
async function loadDistribution() {
  if (!state.property) return;
  const requestId = ++state.requestId;
  const propertyId = state.property.id;
  const filters = structuredClone(state.filters);
  state.distribution = null;
  replace("#distribution-summary");
  replace("#distribution-table");
  $("#chart-caption").textContent = "";
  $("#download-distribution").disabled = true;
  replace("#distribution-chart", node("p", { class: "quiet", text: `Loading ${state.property.label}…` }));
  $("#distribution-chart").setAttribute("aria-busy", "true");
  $("#distribution-chart").classList.add("loading");
  try {
    let result;
    // These are precomputed counts of the same persisted draw, not a sample.
    // Reuse them so browsing the full population never queues 10M-row scans.
    if (!Object.keys(filters).length) result = (await loadSummary())?.properties?.[propertyId];
    if (!result && state.online) result = await api("/distribution", { property: propertyId, filters, limit: 1000 });
    if (!result && !state.online) result = state.staticData?.distributions?.[propertyId];
    if (requestId !== state.requestId) return;
    if (!result) { state.distribution = null; message("#distribution-chart", "A saved distribution is not available for this property. Start the dataset service to query it."); return; }
    if (result.property?.id && result.property.id !== propertyId) throw new Error("The dataset returned a different property. Please retry.");
    state.distribution = normalizeDistribution(result);
    renderDistribution();
  } catch (error) { if (requestId === state.requestId) { state.distribution = null; message("#distribution-chart", error.message, true); } }
  finally { if (requestId === state.requestId) { $("#distribution-chart").classList.remove("loading"); $("#distribution-chart").setAttribute("aria-busy", "false"); } }
}
function normalizeDistribution(result) {
  const values = (result.values || result.buckets || result.categories || []).map(row => ({ ...row, value: row.value === undefined ? null : row.value, count: Number(row.count || 0) }));
  const total = Number(result.total ?? result.population_size ?? values.reduce((n, r) => n + r.count, 0));
  const missing = Number(result.missing ?? values.filter(r => r.value === null).reduce((n, r) => n + r.count, 0));
  if (missing > 0 && !values.some(r => r.value === null)) values.push({ value: null, label: "Unassigned / unavailable", count: missing });
  return { ...result, values, total, missing, assigned: Number(result.assigned ?? total - missing), distinct: result.distinct ?? values.filter(r => r.value !== null).length };
}
function share(row, d = state.distribution) {
  const assignedOnly = $("#denominator").value === "assigned";
  const denominator = assignedOnly ? d.assigned : d.total;
  return assignedOnly && row.value === null ? null : denominator ? row.count / denominator * 100 : 0;
}
function sortedValues() {
  const values = [...state.distribution.values];
  return values.sort($("#chart-order").value === "count" ? (a, b) => b.count - a.count : (a, b) => a.value === null ? 1 : b.value === null ? -1 : typeof a.value === "number" && typeof b.value === "number" ? a.value - b.value : labelValue(a.value, state.property).localeCompare(labelValue(b.value, state.property), "sv"));
}
function chartValues(values) {
  if ((state.distribution.bins?.length || state.distribution.histogram?.length) &&
      (state.distribution.truncated || (state.distribution.bins || state.distribution.histogram).length <= 30)) {
    const bins = state.distribution.bins || state.distribution.histogram;
    const rows = bins.map(bin => {
      const lower = bin.min ?? bin.lower, upper = bin.max ?? bin.upper;
      return { value: lower, count: bin.count, label: bin.label || (lower === upper ? String(lower) : `${percent.format(lower)}–${percent.format(upper)}`), range: { min: lower, max: upper, ...(bin.max_exclusive ? { max_exclusive: true } : {}) }, histogram: true };
    });
    if (values.some(v => v.value === null)) rows.push(values.find(v => v.value === null));
    return rows;
  }
  if (state.property.type !== "number" || values.filter(v => v.value !== null).length <= 30) return values.slice(0, 24);
  const numeric = values.filter(v => Number.isFinite(Number(v.value)) && v.value !== null);
  const min = Math.min(...numeric.map(v => Number(v.value))), max = Math.max(...numeric.map(v => Number(v.value)));
  const span = max - min;
  const step = state.property.id === "base.age" ? 5 : span <= 5 ? .25 : span <= 20 ? 1 : span <= 100 ? 5 : Math.pow(10, Math.floor(Math.log10(span / 15)));
  const buckets = new Map();
  numeric.forEach(row => { const lo = Math.floor(Number(row.value) / step) * step; if (!buckets.has(lo)) buckets.set(lo, { value: lo, count: 0, range: { min: lo, max: lo + step, max_exclusive: true }, label: `${percent.format(lo)}–${percent.format(lo + step - (Number.isInteger(step) ? 1 : 0))}` }); buckets.get(lo).count += row.count; });
  if (state.property.id === "base.age" && buckets.has(100)) { buckets.get(100).label = "100+"; buckets.get(100).range = { min: 100 }; }
  const result = [...buckets.values()].sort((a, b) => a.value - b.value);
  if (values.some(v => v.value === null)) result.push(values.find(v => v.value === null));
  return result;
}
function renderDistribution() {
  const d = state.distribution; if (!d) return;
  const stats = [[d.total, "Matching records"], [d.assigned, "Assigned"], [d.missing, "Unassigned"], [d.distinct, "Distinct assigned values"]];
  if (state.property.type === "number" && d.mean !== null && d.mean !== undefined) stats.push([d.mean, state.property.id === "base.age" ? "Mean coded age" : "Mean among assigned"]);
  replace("#distribution-summary", stats.map(([value, label]) => node("div", {}, node("strong", { text: fmt(value) }), label)));
  if (!d.total) { message("#distribution-chart", "No records match these filters. Remove a filter or reset the population view."); replace("#distribution-table"); return; }
  const children = d.property?.children || state.property.children || d.children || [];
  if ((d.presentation || d.property?.presentation || state.property.presentation) === "structured") {
    replace("#distribution-chart", node("p", { class: "quiet", text: "This property contains a structured collection. Explore each recorded part below; complete objects remain available on individual records." }), node("div", { class: "filter-chips" }, children.map(id => node("button", { type: "button", class: "filter-chip", text: state.propertyMap.get(id)?.label || id, on: { click: () => selectProperty(id) } }))));
    $("#chart-caption").textContent = `${fmt(d.assigned)} of ${fmt(d.total)} matching records have this structured property. Its child properties have their own distributions and availability.`;
    message("#distribution-table", "Choose a child property for its value distribution. Structured objects can be inspected on each person's statistical record.");
    $("#download-distribution").disabled = true; return;
  }
  const values = sortedValues(), rows = chartValues(values), maxCount = Math.max(1, ...rows.map(row => row.count));
  replace("#distribution-chart", rows.map(row => {
    const title = row.label || labelValue(row.value, state.property), percentage = share(row);
    const button = node("button", { type: "button", class: `bar-track${row.value === null ? " missing" : ""}`, "aria-label": `Filter ${state.property.label}: ${title}, ${fmt(row.count)} records`, title: `${title}: ${fmt(row.count)} records`, on: { click: () => { if (state.online) setFilter(state.property.id, row.range || [row.value]); else toast("Filtering requires the local dataset service."); } } }, node("span", { class: "bar-fill", style: `width:${Math.max(.15, row.count / maxCount * 100)}%` }));
    return node("div", { class: "bar-row" }, node("span", { class: "bar-label", text: title }), button, node("span", { class: "bar-value" }, state.display === "count" ? fmt(row.count) : percentage === null ? "Excluded" : `${percent.format(percentage)}%`, node("small", { text: state.display === "count" ? percentage === null ? "outside denominator" : `${percent.format(percentage)}%` : `${fmt(row.count)} records` })));
  }));
  const displayed = rows.reduce((n, r) => n + r.count, 0);
  if (displayed < d.total) $("#distribution-chart").append(node("p", { class: "chart-more", text: `Showing ${rows.length} categories covering ${fmt(displayed)} of ${fmt(d.total)} matching records. ${d.truncated ? `The service returned ${values.length} of ${d.distinct} distinct values; the table and CSV are also bounded. Add filters to narrow this property.` : "The complete table and CSV include every value."}` }));
  const denominator = $("#denominator").value === "assigned" ? d.assigned : d.total;
  $("#chart-caption").textContent = `Shares use ${fmt(denominator)} ${$("#denominator").value === "assigned" ? "assigned" : "matching"} records. ${rows.some(r => r.range) ? "Numeric values are grouped for this chart; the table retains exact values. " : ""}${state.online ? "Select a bar to filter the population." : "Saved, unfiltered full-population summary."}`;
  const table = node("table", {}, node("caption", { class: "sr-only", text: `${state.property.label}, ${d.truncated ? "bounded returned values" : "complete value distribution"}` }), node("thead", {}, node("tr", {}, node("th", { scope: "col", text: "Value" }), node("th", { scope: "col", class: "numeric", text: "Records" }), node("th", { scope: "col", class: "numeric", text: "Share" }))), node("tbody", {}, values.map(row => node("tr", {}, node("td", { text: row.label || labelValue(row.value, state.property) }), node("td", { class: "numeric", text: fmt(row.count) }), node("td", { class: "numeric", text: share(row) === null ? "Excluded from denominator" : `${percent.format(share(row))}%` })))));
  replace("#distribution-table", table);
  if (d.unavailable?.length) $("#distribution-table").append(node("p", { class: "source-note", text: `Unassigned reasons: ${d.unavailable.map(row => `${row.reason}: ${fmt(row.count)}`).join("; ")}. These states are not negative measurements.` }));
  $("#download-distribution").disabled = false;
}
function renderFilters() {
  const entries = Object.entries(state.filters);
  replace("#filter-chips", entries.length ? entries.map(([id, value]) => {
    const p = state.propertyMap.get(id) || { label: id };
    const display = Array.isArray(value) ? value.map(v => labelValue(v, p)).join(" or ") : `${value.min ?? "any"} to ${value.max_exclusive ? "less than " : ""}${value.max ?? "any"}`;
    return node("button", { type: "button", class: "filter-chip", "aria-label": `Remove filter ${p.label}: ${display}`, on: { click: () => { delete state.filters[id]; refreshFilters(); } } }, `${p.label}: ${display}`, node("span", { "aria-hidden": true, text: "×" }));
  }) : node("span", { class: "quiet", text: "No filters. Showing the full statistical draw." }));
  $("#reset-filters").disabled = !entries.length;
}
function setFilter(id, value) { state.filters[id] = value; refreshFilters(); }
function refreshFilters() { renderFilters(); loadDistribution(); if (state.comparison) loadComparison(); if ($("#search-use-filters").checked && state.online) searchPeople(0); }
async function updateFilterInput() {
  const property = state.propertyMap.get($("#filter-property").value);
  const numeric = property?.type === "number";
  $("#filter-max-label").classList.toggle("hidden", !numeric);
  $("#filter-value-label").firstChild.textContent = numeric ? "Minimum" : "Value";
  $("#filter-value").type = numeric ? "number" : "text";
  $("#filter-value").value = ""; $("#filter-max").value = "";
  $("#filter-value").placeholder = numeric ? "No lower bound" : property ? "Enter an exact value" : "Choose a property first";
  replace("#filter-suggestions");
  $("#filter-value").dataset.values = "[]";
  if (!property || numeric || !state.online) return;
  try {
    const d = normalizeDistribution(await api("/distribution", { property: property.id, filters: state.filters, limit: 1000 }));
    if ($("#filter-property").value !== property.id) return;
    $("#filter-value").dataset.values = JSON.stringify(d.values.map(r => ({ value: r.value, label: r.label || labelValue(r.value, property) })));
    replace("#filter-suggestions", d.values.filter(r => r.value !== null).map(row => node("option", { value: row.label || labelValue(row.value, property) })));
  } catch (_) { if ($("#filter-property").value === property.id) $("#filter-value").dataset.values = "[]"; }
}
function submitFilter(event) {
  event.preventDefault(); const id = $("#filter-property").value, p = state.propertyMap.get(id); if (!p) return toast("Choose a property first.");
  const raw = $("#filter-value").value.trim();
  if (p.type === "number") {
    const max = $("#filter-max").value.trim(), value = {};
    if (raw !== "") value.min = Number(raw); if (max !== "") value.max = Number(max);
    if (!Object.keys(value).length) return toast("Enter a minimum, a maximum, or select unassigned.");
    if (value.min !== undefined && value.max !== undefined && value.min > value.max) return toast("The minimum must not exceed the maximum.");
    setFilter(id, value);
  } else {
    if (!raw) return toast("Enter a value or select unassigned.");
    let options = []; try { options = JSON.parse($("#filter-value").dataset.values || "[]"); } catch (_) {}
    const matched = options.find(r => String(r.label).toLocaleLowerCase() === raw.toLocaleLowerCase() || String(r.value) === raw);
    let value = matched ? matched.value : raw;
    if (!matched && p.type === "boolean") {
      if (/^(true|yes|1)$/i.test(raw)) value = true;
      else if (/^(false|no|0)$/i.test(raw)) value = false;
      else return toast("Enter true/yes/1 or false/no/0, or select unassigned.");
    }
    const prior = Array.isArray(state.filters[id]) ? state.filters[id] : [];
    setFilter(id, [...prior.filter(v => JSON.stringify(v) !== JSON.stringify(value)), value]);
  }
}
async function loadComparison() {
  const x = state.property?.id, y = $("#compare-property").value;
  if (!x || !y) return toast("Choose two properties to compare.");
  if (!state.online) return message("#comparison-chart", "Cross-tabulation requires the local dataset service.");
  const requestId = ++state.comparisonRequestId;
  state.comparison = { x, y }; $("#comparison-chart").classList.add("loading");
  try { const result = await api("/crosstab", { x, y, filters: state.filters, limit: 10000 }); if (requestId !== state.comparisonRequestId) return; state.comparison.result = result; renderComparison(); }
  catch (error) { if (requestId === state.comparisonRequestId) message("#comparison-chart", error.message, true); }
  finally { if (requestId === state.comparisonRequestId) $("#comparison-chart").classList.remove("loading"); }
}
function renderComparison() {
  const c = state.comparison; if (!c?.result) return;
  const result = c.result, cells = result.cells || [], total = Number(result.total || 0);
  if (!cells.length) return message("#comparison-chart", "No matching joint values.");
  const rowTotals = new Map(), colTotals = new Map(), lookup = new Map();
  cells.forEach(cell => { const x = JSON.stringify(cell.x), y = JSON.stringify(cell.y); rowTotals.set(x, (rowTotals.get(x) || 0) + cell.count); colTotals.set(y, (colTotals.get(y) || 0) + cell.count); lookup.set(`${x}\u0000${y}`, cell.count); });
  const rows = [...rowTotals].sort((a, b) => b[1] - a[1]).slice(0, 14), cols = [...colTotals].sort((a, b) => b[1] - a[1]).slice(0, 10);
  const rowOption = $('#comparison-mode option[value="row"]');
  rowOption.disabled = Boolean(result.truncated);
  if (result.truncated && $("#comparison-mode").value === "row") $("#comparison-mode").value = "count";
  const mode = $("#comparison-mode").value;
  const valueFor = (count, row) => mode === "row" ? count / rowTotals.get(row) * 100 : mode === "total" ? total ? count / total * 100 : 0 : count;
  const max = Math.max(1, ...rows.flatMap(([x]) => cols.map(([y]) => valueFor(lookup.get(`${x}\u0000${y}`) || 0, x))));
  const table = node("table", { class: "heatmap" }, node("caption", { class: "sr-only", text: `${state.propertyMap.get(c.x)?.label || c.x} by ${state.propertyMap.get(c.y)?.label || c.y}` }));
  table.append(node("thead", {}, node("tr", {}, node("th", { scope: "col", text: `${state.propertyMap.get(c.x)?.label || c.x} / ${state.propertyMap.get(c.y)?.label || c.y}` }), cols.map(([y]) => node("th", { scope: "col", text: labelValue(JSON.parse(y), state.propertyMap.get(c.y)) })))));
  table.append(node("tbody", {}, rows.map(([x]) => node("tr", {}, node("th", { scope: "row", text: labelValue(JSON.parse(x), state.propertyMap.get(c.x)) }), cols.map(([y]) => {
    const count = lookup.get(`${x}\u0000${y}`) || 0, value = valueFor(count, x);
    return node("td", { style: `background:rgba(26,151,143,${.06 + .55 * value / max})` }, node("button", { type: "button", title: `${fmt(count)} records; select to filter both properties`, "aria-label": `${labelValue(JSON.parse(x), state.propertyMap.get(c.x))}, ${labelValue(JSON.parse(y), state.propertyMap.get(c.y))}: ${fmt(count)} records. Filter to this combination.`, on: { click: () => { state.filters[c.x] = [JSON.parse(x)]; state.filters[c.y] = [JSON.parse(y)]; refreshFilters(); } }, text: mode === "count" ? fmt(count) : `${percent.format(value)}%` }));
  })))));
  const displayed = rows.reduce((n, [x]) => n + cols.reduce((m, [y]) => m + (lookup.get(`${x}\u0000${y}`) || 0), 0), 0);
  replace("#comparison-chart", table, node("p", { class: "heatmap-note", text: `${fmt(total)} matching records. Showing ${rows.length} of ${rowTotals.size} returned row values and ${cols.length} of ${colTotals.size} returned column values, covering ${fmt(displayed)} records. ${result.truncated ? "The service limited the returned cells. Full-row shares are disabled; add filters to narrow the comparison. " : mode === "row" ? "Row shares use the entire row, including columns not displayed. " : ""}Select a cell to filter both properties.` }));
}
async function searchPeople(offset = 0) {
  if (!state.online) return;
  const requestId = ++state.searchRequestId;
  state.search.query = $("#person-search").value.trim(); state.search.offset = offset;
  $("#search-results").classList.add("loading"); $("#search-status").textContent = "Querying the full population…";
  try {
    const result = await api("/search", { q: state.search.query, filters: $("#search-use-filters").checked ? state.filters : {}, offset, limit: state.search.limit });
    if (requestId !== state.searchRequestId) return;
    const rows = result.results || result.rows || []; state.search.total = Number(result.total || 0);
    $("#search-status").textContent = `${fmt(state.search.total)} matching synthetic ${state.search.total === 1 ? "person" : "people"}${state.search.query ? ` for “${state.search.query}”` : ""}. ${$("#search-use-filters").checked && Object.keys(state.filters).length ? "Population filters applied." : "Searching the full population."}`;
    if (!rows.length) message("#search-results", "No matching people. Try a shorter name, check the exact ID, or remove population filters.");
    else replace("#search-results", node("table", {}, node("caption", { class: "sr-only", text: "Population search results" }), node("thead", {}, node("tr", {}, ["Name / ID", "Age", "Registered sex", "Municipality", "County", "Text"].map(label => node("th", { scope: "col", text: label })))), node("tbody", {}, rows.map(person => {
      const base = person.base || person, id = person.uuid || person.id || person.index;
      const hasBio = person.has_biography ?? state.bios.some(b => String(b.uuid || b.id || b.index) === String(id));
      return node("tr", {}, node("td", {}, node("button", { type: "button", class: "name-button", text: person.name || base.name || "Unnamed record", on: { click: () => openPerson(id) } }), node("span", { class: "person-id", text: String(id) })), node("td", { text: base.age === 100 ? "100+" : fmt(base.age) }), node("td", { text: base.sex || "Unassigned" }), node("td", { text: base.kommun || "Unassigned" }), node("td", { text: base.lan || "Unassigned" }), node("td", {}, node("span", { class: `status-badge${hasBio ? "" : " pending"}`, text: hasBio ? "Biography" : "Statistical record" })));
    }))));
    $("#search-page").textContent = state.search.total ? `${fmt(offset + 1)}–${fmt(Math.min(offset + rows.length, state.search.total))} of ${fmt(state.search.total)}` : "0 results";
    $("#search-prev").disabled = offset === 0; $("#search-next").disabled = offset + rows.length >= state.search.total;
  } catch (error) { if (requestId === state.searchRequestId) { message("#search-results", error.message, true); $("#search-status").textContent = "Search could not be completed. The results are not a substitute sample."; } }
  finally { if (requestId === state.searchRequestId) $("#search-results").classList.remove("loading"); }
}
async function loadBios() {
  try {
    const data = state.online ? await api("/biographies") : state.staticData?.biographies || state.staticData?.bios || [];
    state.bios = Array.isArray(data) ? data : data.items || data.results || data.biographies || data.profiles || [];
    const completed = data.completed_count ?? state.bios.filter(completeBiography).length;
    $("#metric-bios").textContent = state.online || state.bios.length || data.completed_count !== undefined ? fmt(completed) : "—";
    $("#metric-bios-note").textContent = `${fmt(completed)} available · target 100 selected people`;
    const model = data.model || data.manifest?.model || state.meta.biography_model || state.meta.model;
    if (model) $("#bio-model").textContent = model;
    renderBios();
  } catch (error) { message("#bio-grid", "The biography index is not available yet. Statistical exploration remains available."); $("#bio-count").textContent = "Biography index unavailable"; }
}
function renderBios() {
  const query = $("#bio-search").value.toLocaleLowerCase().trim();
  const bios = state.bios.filter(p => `${p.name || p.base?.name || ""} ${p.kommun || p.base?.kommun || ""} ${p.occupation || p.base?.occupation || ""}`.toLocaleLowerCase().includes(query));
  $("#bio-count").textContent = `${bios.length} of ${state.bios.length} saved biography records`;
  if (!bios.length) return message("#bio-grid", state.bios.length ? "No biographies match this search." : "No saved biographies are available yet. Completed portraits will appear here with their generation status and original population ID.");
  replace("#bio-grid", bios.map(p => {
    const base = p.base || p, name = p.name || base.name || "Synthetic person", id = p.uuid || p.id || p.index || base.uuid;
    const excerpt = p.excerpt || p.texts?.persona || p.persona || "Open the full portrait, statistical circumstances, and generation trace.";
    const initials = name.split(/\s+/).slice(0, 2).map(s => s[0]).join("");
    return node("article", { class: "bio-card" }, node("div", { class: "bio-card-head" }, node("span", { class: "avatar", "aria-hidden": true, text: initials }), node("div", {}, node("h3", { text: name }), node("p", { class: "bio-context", text: [base.age !== undefined ? `${base.age === 100 ? "100+" : base.age} years` : null, base.kommun].filter(Boolean).join(" · ") }))), node("p", { class: "bio-excerpt", lang: "sv", text: excerpt }), node("span", { class: "bio-status", text: p.status ? `Generation: ${p.status}` : "Saved biography · inspect evidence for acceptance" }), node("button", { class: "button text small", type: "button", text: "Read the full portrait", on: { click: () => openPerson(id, p) } }));
  }));
}
async function openPerson(id, known = null) {
  const requestId = ++state.personRequestId;
  const dialog = $("#person-dialog"); state.person = null; state.traceLoaded = false;
  $("#dialog-title").textContent = known?.name || known?.base?.name || "Loading person…"; $("#dialog-subtitle").textContent = String(id);
  ["#person-biography", "#person-record", "#person-trace"].forEach(s => message(s, "Loading saved record…"));
  setPersonTab("biography"); if (!dialog.open) dialog.showModal();
  try {
    const response = state.online ? await api(`/person/${encodeURIComponent(id)}`) : known;
    if (requestId !== state.personRequestId) return;
    if (!response) throw new Error("The full record requires the local dataset service.");
    const person = response.person || response.record || response;
    const savedBio = state.bios.find(b => String(b.uuid || b.id || b.index || b.base?.uuid) === String(id));
    const bio = response.biography || response.profile || (person.texts ? person : known?.texts ? known : savedBio?.texts ? savedBio : null);
    const base = person.base || {}, name = person.name || base.name || bio?.base?.name || known?.name || "Synthetic person";
    state.person = { id, person, bio, trace: response.trace || null };
    $("#dialog-title").textContent = name;
    $("#dialog-subtitle").textContent = [base.age !== undefined ? `${base.age === 100 ? "100+" : base.age} years` : null, base.kommun, base.lan, String(person.uuid || person.id || id)].filter(Boolean).join(" · ");
    renderBiography(bio); renderRecord(person); renderTracePlaceholder();
    if (!bio) setPersonTab("record");
  } catch (error) { message("#person-biography", error.message, true); message("#person-record", error.message, true); message("#person-trace", "A generation trace requires a saved biography."); }
}
function renderBiography(bio) {
  if (!bio) return message("#person-biography", "This person has a statistical record but no written biography. Only the preselected biography sample receives text; every statistical record remains searchable.");
  const texts = bio.texts || bio.texter || bio;
  const sections = BIO_FIELDS.filter(([key, label]) => typeof (texts[key] || texts[label]) === "string");
  const content = [];
  if (sections.length !== 11) content.push(node("div", { class: "mini-warning", text: `${sections.length} of eleven fields are available. This record is incomplete; it must not be counted as a complete biography.` }));
  const editorial = bio.editorial_revision;
  if (editorial) {
    const layers = editorial.layers?.length || 0;
    const revised = editorial.text_source === "reviewed_revision";
    content.push(node("aside", { class: "record-intro editorial-note", "aria-label": "Editorial evidence" },
      node("strong", { text: revised ? "Reviewed narrative revision" : "Reviewed original narrative" }),
      node("p", { text: revised ? `Codex editorial review accepted ${layers} recorded revision ${layers === 1 ? "layer" : "layers"}. All statistical values are unchanged. The original generation and each exact correction remain available in the trace.` : "Codex editorial review read all eleven texts, both lists, the life record and assigned statistical facts. No narrative corrections were required." }),
      node("button", { class: "button text small", type: "button", text: "Inspect the evidence", on: { click: () => setPersonTab("trace") } })));
    if (editorial.life_only_warnings?.length) content.push(node("details", { class: "record-group" },
      node("summary", { text: "Original life-record limitations" }),
      node("p", { class: "quiet", text: "These issues remain in the preserved original life material. Accepted final-text corrections are recorded separately; the original evidence has not been rewritten." }),
      node("ul", {}, editorial.life_only_warnings.map(text => node("li", { text })))));
    if (editorial.statistical_assignment_warnings?.length) content.push(node("details", { class: "record-group statistical-warnings" },
      node("summary", { text: "Statistical assignment overlaps" }),
      node("p", { class: "quiet", text: "A bounded audit of the 100 selected statistical records found these overlaps between activity measures. They are limitations of the combined assignments, separate from narrative corrections. Values remain unchanged; this audit does not estimate their frequency across all 10 million records." }),
      node("ul", {}, editorial.statistical_assignment_warnings.map(warning => node("li", { text: warning.message })))));
  }
  content.push(node("nav", { class: "biography-toc", "aria-label": "Biography sections" }, sections.map(([key, label]) => node("button", { type: "button", text: label, on: { click: () => $(`#bio-${key}`).scrollIntoView({ behavior: "smooth", block: "start" }) } }))));
  content.push(...sections.map(([key, label]) => node("section", { class: "biography-field", id: `bio-${key}`, lang: "sv" }, node("h3", { text: label }), ...String(texts[key] || texts[label]).split(/\n\s*\n/).map(text => node("p", { text })))));
  const lists = [["Kunskaper", bio.skills_and_expertise_list || bio.kunskaper], ["Intressen", bio.hobbies_and_interests_list || bio.intressen]];
  content.push(node("div", { class: "bio-lists", lang: "sv" }, lists.map(([label, list]) => node("section", {}, node("h3", { text: label }), Array.isArray(list) ? node("ul", {}, list.map(item => node("li", { text: String(item) }))) : node("p", { class: "quiet", text: "List unavailable" })))));
  replace("#person-biography", content);
}
function renderRecord(person) {
  const content = [node("p", { class: "record-intro", text: "This is the original statistical record. Model edits and fictional biography details do not silently replace the full-population draw. Unassigned and unavailable values retain their own meanings." })];
  const search = node("input", { type: "search", placeholder: "Find a property in this record", "aria-label": "Find a property in this record", class: "record-search" });
  content.push(search);
  const entries = [];
  Object.entries(person.base || {}).forEach(([key, value]) => entries.push([`base.${key}`, value]));
  Object.entries(person.properties || {}).forEach(([key, value]) => { if (!entries.some(([id]) => id === key)) entries.push([key, value]); });
  if (person.components?.assignments) person.components.assignments.forEach(a => entries.push([`component.${a.id}`, a.value]));
  if (!entries.length) Object.entries(person).filter(([key]) => !["biography", "trace"].includes(key)).forEach(entry => entries.push(entry));
  const groups = new Map();
  entries.forEach(([id, value]) => { const p = state.propertyMap.get(id) || { id, label: id.replace(/^base\./, "").replaceAll("_", " "), domain: id.startsWith("base.") ? "Base record" : "Recorded properties" }; if (!groups.has(p.domain)) groups.set(p.domain, []); groups.get(p.domain).push([p, value]); });
  for (const [domain, values] of groups) {
    const group = node("details", { class: "record-group", open: "" }, node("summary", { text: domain }), node("dl", { class: "record-grid" }, values.map(([p, value]) => {
      const component = p.id.startsWith("component.") ? p.id.split(".")[1] : p.id;
      const origin = person.origins?.[p.id] || person.origins?.[component];
      const unavailable = person.availability?.[p.id] || person.availability?.[p.id.replace(/^component\./, "")] || person.availability?.[component];
      return node("div", { class: "record-item", "data-search": `${p.label} ${p.id} ${labelValue(value, p)}`.toLocaleLowerCase() }, node("dt", { text: p.label }), node("dd", { class: typeof value === "object" && value !== null ? "json-value" : "", text: labelValue(value, p) }), node("small", { text: [p.id, origin ? `Origin: ${typeof origin === "string" ? origin : JSON.stringify(origin)}` : null, unavailable ? `Availability: ${typeof unavailable === "string" ? unavailable : JSON.stringify(unavailable)}` : null].filter(Boolean).join(" · ") }));
    })));
    content.push(group);
  }
  if (Object.keys(person.availability || {}).length) content.push(node("details", { class: "record-group" }, node("summary", { text: "Availability and unresolved reasons" }), node("pre", { class: "raw-record", text: JSON.stringify(person.availability, null, 2) })));
  content.push(node("details", { class: "record-group" }, node("summary", { text: "Inspect the complete saved record" }), node("pre", { class: "raw-record", text: JSON.stringify(person, null, 2) })));
  replace("#person-record", content);
  search.addEventListener("input", () => { const query = search.value.toLocaleLowerCase(); $$(".record-item", $("#person-record")).forEach(item => item.classList.toggle("hidden", !item.dataset.search.includes(query))); });
}
function renderTracePlaceholder() {
  if (!state.person?.bio) return message("#person-trace", "This statistical record has no biography-generation stages. Its properties and source origins can be inspected in the Statistical record view.");
  message("#person-trace", "Open this tab to load the saved generation trace. Requests may be large.");
}
async function loadTrace() {
  if (!state.person?.bio || state.traceLoaded) return;
  const person = state.person;
  state.traceLoaded = true;
  message("#person-trace", "Loading exact prompts and saved responses…");
  try {
    const trace = state.person.trace || (state.online ? await api(`/trace/${encodeURIComponent(state.person.id)}`) : null);
    if (state.person !== person) return;
    if (!trace) throw new Error("Exact generation requests require the local dataset service.");
    const stages = Array.isArray(trace) ? trace : trace.stages || trace.requests || [];
    const content = [node("p", { class: "record-intro", text: "These are the saved requests and outputs for this person. Model IDs, parameters, validation, retries, and dispatch status belong to the run. A structurally valid result is not a judgment of literary or statistical quality." })];
    if (trace.editorial_revision) content.push(node("details", { class: "trace-stage" }, node("summary", { text: "Editorial acceptance and revision history" }), node("pre", { class: "raw-record", text: JSON.stringify(trace.editorial_revision, null, 2) })));
    if (!stages.length) content.push(node("div", { class: "empty", text: "No generation-stage receipts were supplied for this record." }));
    stages.forEach((stage, index) => {
      const receipt = stage.receipt || stage, request = receipt.request || stage.request || {}, messages = request.messages || stage.messages || [];
      const meta = [request.model || receipt.model || stage.model, request.temperature !== undefined ? `Temperature ${request.temperature}` : null, request.max_tokens ? `Max output ${fmt(request.max_tokens)} tokens` : null, stage.status, receipt.finish_reason ? `Finish: ${receipt.finish_reason}` : null].filter(Boolean);
      const body = node("div", { class: "trace-stage-body" }, node("div", { class: "trace-meta" }, meta.map(text => node("span", { text }))));
      if (stage.note || stage.validation) body.append(node("p", { class: "quiet", text: stage.note || JSON.stringify(stage.validation) }));
      messages.forEach((message, i) => body.append(node("section", { class: "trace-message" }, node("h4", { text: `${message.role || "message"} · ${i + 1}` }), node("pre", { text: typeof message.content === "string" ? message.content : JSON.stringify(message.content, null, 2) }))));
      const response = receipt.text ?? stage.response ?? receipt.response ?? stage.output;
      if (response !== undefined) body.append(node("section", { class: "trace-message" }, node("h4", { text: "Saved response" }), node("pre", { text: typeof response === "string" ? response : JSON.stringify(response, null, 2) })));
      body.append(node("details", {}, node("summary", { text: "Complete stage receipt" }), node("pre", { class: "raw-record", text: JSON.stringify(stage, null, 2) })));
      content.push(node("details", { class: "trace-stage" }, node("summary", { text: stage.stage || stage.name || `Stage ${index + 1}` }), body));
    });
    replace("#person-trace", content);
  } catch (error) { message("#person-trace", error.message, true); state.traceLoaded = false; }
}
function setPersonTab(name) {
  $$('[data-person-tab]').forEach(button => { const selected = button.dataset.personTab === name; button.setAttribute("aria-selected", selected); button.tabIndex = selected ? 0 : -1; });
  ["biography", "record", "trace"].forEach(tab => $(`#person-${tab}`).classList.toggle("hidden", tab !== name));
  if (name === "trace") loadTrace();
}
function showStage(key) {
  const s = STAGES[key];
  $$("[data-stage]").forEach(button => { button.classList.toggle("selected", button.dataset.stage === key); button.setAttribute("aria-pressed", button.dataset.stage === key); });
  replace("#stage-detail", node("div", {}, node("span", { class: "stage-detail-meta", text: s.kind }), node("h3", { text: s.title }), node("p", { text: s.text }), node("a", { href: s.link, text: "Read the method and evidence" })), node("div", {}, node("div", { class: "stage-artifact" }, node("strong", { text: "Inputs" }), node("span", { text: s.input })), node("div", { class: "stage-artifact" }, node("strong", { text: "Outputs and evidence" }), node("span", { text: s.output }))));
}
function drawIllustration() {
  const group = $("#illustration-dots"), ns = "http://www.w3.org/2000/svg";
  for (let row = 0; row < 15; row++) for (let col = 0; col < 14; col++) {
    const circle = document.createElementNS(ns, "circle"), offset = row % 2 ? 6 : 0;
    circle.setAttribute("cx", String(34 + col * 15 + offset)); circle.setAttribute("cy", String(49 + row * 17));
    circle.setAttribute("r", String((row * 3 + col) % 13 === 0 ? 3.8 : 2.8));
    circle.setAttribute("fill", (row * 17 + col * 7) % 23 < 3 ? "#e69b75" : (row + col) % 4 === 0 ? "#bed8d5" : "#61a9a5");
    circle.setAttribute("opacity", String(.45 + ((row * 5 + col * 3) % 6) / 10)); group.append(circle);
  }
}
function downloadDistribution() {
  if (!state.distribution) return;
  const quote = value => `"${String(value ?? "").replaceAll('"', '""')}"`;
  const csv = [["property", "value", "label", "count", "share_percent", "denominator", "filters"], ...sortedValues().map(row => [state.property.id, typeof row.value === "object" ? JSON.stringify(row.value) : row.value, row.label || labelValue(row.value, state.property), row.count, share(row), $("#denominator").value === "assigned" ? state.distribution.assigned : state.distribution.total, JSON.stringify(state.filters)])].map(row => row.map(quote).join(",")).join("\r\n");
  const url = URL.createObjectURL(new Blob(["\ufeff", csv], { type: "text/csv;charset=utf-8" }));
  const a = node("a", { href: url, download: `${state.property.id.replaceAll(".", "-")}-distribution.csv` }); a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function bindEvents() {
  $("#property-search").addEventListener("input", renderProperties);
  $("#filter-property").addEventListener("change", updateFilterInput);
  $("#filter-form").addEventListener("submit", submitFilter);
  $("#filter-missing").addEventListener("click", () => { const id = $("#filter-property").value; if (!id) return toast("Choose a property first."); setFilter(id, [null]); });
  $("#reset-filters").addEventListener("click", () => { state.filters = {}; refreshFilters(); });
  ["#denominator", "#chart-order"].forEach(s => $(s).addEventListener("change", renderDistribution));
  $$("[data-display]").forEach(button => button.addEventListener("click", () => { state.display = button.dataset.display; $$("[data-display]").forEach(b => b.setAttribute("aria-pressed", b === button)); renderDistribution(); }));
  $("#download-distribution").addEventListener("click", downloadDistribution);
  $("#compare-button").addEventListener("click", loadComparison);
  $("#comparison-mode").addEventListener("change", renderComparison);
  $("#person-search-form").addEventListener("submit", event => { event.preventDefault(); searchPeople(0); });
  $("#search-prev").addEventListener("click", () => searchPeople(Math.max(0, state.search.offset - state.search.limit)));
  $("#search-next").addEventListener("click", () => searchPeople(state.search.offset + state.search.limit));
  $("#search-use-filters").addEventListener("change", () => searchPeople(0));
  $("#bio-search").addEventListener("input", renderBios);
  $("#dialog-close").addEventListener("click", () => $("#person-dialog").close());
  $("#person-dialog").addEventListener("click", event => { if (event.target === $("#person-dialog")) { const r = event.target.getBoundingClientRect(); if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) event.target.close(); } });
  $$("[data-person-tab]").forEach(button => {
    button.addEventListener("click", () => setPersonTab(button.dataset.personTab));
    button.addEventListener("keydown", event => { if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return; event.preventDefault(); const tabs = $$("[data-person-tab]"), index = tabs.indexOf(button), next = event.key === "Home" ? 0 : event.key === "End" ? tabs.length - 1 : (index + (event.key === "ArrowRight" ? 1 : -1) + tabs.length) % tabs.length; tabs[next].focus(); setPersonTab(tabs[next].dataset.personTab); });
  });
  $$("[data-stage]").forEach(button => button.addEventListener("click", () => showStage(button.dataset.stage)));
  renderFilters();
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(entries => entries.forEach(entry => { if (entry.isIntersecting) $$(".topbar nav a").forEach(a => a.classList.toggle("active", a.hash === `#${entry.target.id}`)); }), { rootMargin: "-20% 0px -65% 0px" });
    ["population", "people", "biographies", "method"].forEach(id => observer.observe($(`#${id}`)));
  }
}
init();

async function loadSummary() {
  if (state.summary) return state.summary;
  if (!state.summaryPromise) state.summaryPromise = (async () => {
    try {
      const summary = state.online ? await api('/summary') : state.staticData?.summary;
      if (summary?.properties) state.summary = summary;
      return state.summary;
    } catch (_) { return null; }
    finally { state.summaryPromise = null; }
  })();
  return state.summaryPromise;
}
async function loadOverview() {
  try {
    const summary = await loadSummary();
    if (!summary?.properties) return;
    const distributions = summary.properties;
    const county = distributions['base.lan'];
    if (county) {
      const rows = [...county.values].sort((a, b) => b.count - a.count);
      const maximum = Math.max(1, ...rows.map(row => row.count));
      replace('#county-overview', rows.map(row => node('button', { type: 'button', class: 'county-row', on: { click: () => jumpToProperty('base.lan') }, 'aria-label': `${row.label || row.value}: ${fmt(row.count)} synthetic residents. Explore county.` },
        node('span', { text: row.label || row.value }), node('span', { class: 'county-track', 'aria-hidden': 'true' }, node('span', { style: `width:${row.count / maximum * 100}%` })),
        node('strong', { text: `${percent.format(row.count / county.total * 100)}%` }))));
    }
    const measures = [['base.background', 'Birthplace background'], ['base.marital_status', 'Registered marital status'], ['base.education_level', 'Completed education'], ['component.person_registered_housing_form', 'Housing form']];
    const cards = [];
    for (const [key, title] of measures) {
      const d = distributions[key]; if (!d) continue;
      const top = [...d.values].sort((a, b) => b.count - a.count).slice(0, 3);
      cards.push(node('section', { class: 'context-card' }, node('h4', { text: title }),
        top.map(row => node('div', { class: 'context-line' }, node('span', { text: labelValue(row.value, d.property) }), node('strong', { text: `${percent.format(row.count / d.total * 100)}%` }))),
        node('p', { class: 'quiet', text: `${fmt(d.assigned)} assigned · ${fmt(d.missing)} unassigned. Shares use all ${fmt(d.total)} records; three largest categories shown.` }),
        node('button', { class: 'button text small', type: 'button', text: 'Explore this measure →', on: { click: () => jumpToProperty(key) } })));
    }
    replace('#context-overview', cards.length ? cards : node('p', { class: 'empty', text: 'No completed overview distributions are available yet.' }));
    let ageSex = summary.age_by_registered_sex;
    if (!ageSex && state.online) ageSex = await api('/crosstab', { x: 'base.age', y: 'base.sex', limit: 1000 });
    if (ageSex) renderAgePyramid(ageSex);
    else message('#age-pyramid', 'The saved summary has no age-by-sex cross-tab. Start the dataset service to calculate it.');
  } catch (error) {
    message('#age-pyramid', `Population overview unavailable: ${error.message}`);
  }
}
function jumpToProperty(id) {
  if (!state.propertyMap.has(id)) return;
  selectProperty(id); $('#population').scrollIntoView({ behavior: 'smooth', block: 'start' });
}
function renderAgePyramid(result) {
  if (result.truncated) return message('#age-pyramid', 'The age-by-sex response is incomplete. Refusing to draw a partial population pyramid.');
  const groups = new Map(), sexes = [...new Set(result.cells.map(cell => cell.y))].sort();
  for (const cell of result.cells) {
    if (cell.x === null || !Number.isFinite(Number(cell.x))) continue;
    const lower = Number(cell.x) >= 100 ? 100 : Math.floor(Number(cell.x) / 5) * 5;
    if (!groups.has(lower)) groups.set(lower, {});
    const row = groups.get(lower); row[cell.y] = (row[cell.y] || 0) + cell.count;
  }
  if (sexes.length !== 2) return message('#age-pyramid', 'This chart requires two registered-sex source categories. Use the complete property explorer for this dataset.');
  const left = sexes.includes('Man') ? 'Man' : sexes[0], right = sexes.find(value => value !== left);
  const rows = [...groups].sort((a, b) => b[0] - a[0]);
  const maximum = Math.max(1, ...rows.flatMap(([, values]) => [values[left] || 0, values[right] || 0]));
  const title = lower => lower === 100 ? '100+' : `${lower}–${lower + 4}`;
  const chart = node('div', { class: 'pyramid', role: 'img', 'aria-label': `Full synthetic population age pyramid, ${left} on the left and ${right} on the right. Counts available in the table below.` },
    node('div', { class: 'pyramid-legend' }, node('span', { text: left }), node('span', { text: 'Age' }), node('span', { text: right })),
    rows.map(([lower, values]) => node('div', { class: 'pyramid-row' },
      node('div', { class: 'pyramid-half left', title: `${left}, ${title(lower)} years: ${fmt(values[left] || 0)}` }, node('span', { style: `width:${(values[left] || 0) / maximum * 100}%` })),
      node('span', { class: 'pyramid-age', text: title(lower) }),
      node('div', { class: 'pyramid-half right', title: `${right}, ${title(lower)} years: ${fmt(values[right] || 0)}` }, node('span', { style: `width:${(values[right] || 0) / maximum * 100}%` })))),
    node('div', { class: 'pyramid-axis' }, node('span', { text: fmt(maximum) }), node('span', { text: '0' }), node('span', { text: fmt(maximum) })));
  replace('#age-pyramid', chart, node('p', { class: 'quiet', text: `${fmt(result.total)} synthetic people. Both sides use the same count scale. Source age 100 is a lower bound.` }));
  replace('#age-pyramid-table', node('table', {}, node('caption', { class: 'sr-only', text: 'Full population age groups and registered sex' }),
    node('thead', {}, node('tr', {}, ['Age', left, right, 'Total'].map(label => node('th', { scope: 'col', text: label })))),
    node('tbody', {}, rows.map(([lower, values]) => node('tr', {}, node('th', { scope: 'row', text: title(lower) }),
      node('td', { text: fmt(values[left] || 0) }), node('td', { text: fmt(values[right] || 0) }), node('td', { text: fmt((values[left] || 0) + (values[right] || 0)) }))))));
}
