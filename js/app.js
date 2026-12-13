const navList = document.getElementById("navList");
const spellList = document.getElementById("spell-list");
const card = document.getElementById("spell-card");
const spellPanel = document.getElementById("spell-panel");

let data = null;
let selectedClassId = "";
let selectedSpellId = "";
let selectedLineId = "all";
const lineByClass = {};

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
}

function openInNewTab(link) {
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  return link;
}

function detailText(value) {
  return String(value || "")
    .replace(/\s*function degreesToRadians[\s\S]*$/, "")
    .replace(/&deg;/g, "°")
    .replace(/&amp;/g, "&");
}

function showEmptyCard() {
  card.replaceChildren(el("p", "spell-panel-empty", "Select a spell to see its details."));
}

function fillCard(spell) {
  card.replaceChildren();
  const block = el("article", "spell-card-spell");
  const head = el("div", "spell-card-head");
  if (spell.icon) {
    const img = document.createElement("img");
    img.src = spell.icon;
    img.alt = "";
    head.append(img);
  }
  const title = el("div");
  const nameLink = openInNewTab(document.createElement("a"));
  nameLink.className = "spell-card-name";
  nameLink.href = spell.url;
  nameLink.textContent = spell.name;
  const idLink = openInNewTab(document.createElement("a"));
  idLink.className = "spell-card-id";
  idLink.href = spell.url;
  idLink.textContent = `Live ${spell.id}`;
  title.append(nameLink, idLink);
  head.append(title);
  block.append(head);

  const slots = spell.slots && spell.slots.length ? spell.slots : [];
  if (slots.length) {
    const list = el("ul", "spell-card-slots");
    slots.forEach((text) => list.append(el("li", "", text)));
    block.append(list);
  }

  if (spell.details && spell.details.length) {
    const details = el("dl", "spell-card-details");
    spell.details.forEach((row) => {
      details.append(el("dt", "", row.label));
      details.append(el("dd", "", detailText(row.value)));
    });
    block.append(details);
  }

  card.append(block);
  spellPanel.scrollTop = 0;
}

function classById(id) {
  return (data.classes || []).find((item) => item.id === id) || data.classes[0];
}

function classLines(classInfo) {
  if (classInfo.lines && classInfo.lines.length) return classInfo.lines;
  const ordered = [];
  const seen = new Set();
  classInfo.spells.forEach((spell) => {
    const lineId = String(spell.group_id || "");
    if (!lineId || seen.has(lineId)) return;
    seen.add(lineId);
    ordered.push({ id: lineId, name: spell.group || lineId });
  });
  return ordered.sort((a, b) => Number(a.id) - Number(b.id));
}

function filteredSpells(classInfo) {
  if (selectedLineId === "all") return classInfo.spells;
  return classInfo.spells.filter((spell) => String(spell.group_id) === selectedLineId);
}

function selectSpell(spell, row) {
  selectedSpellId = spell.id;
  document.querySelectorAll(".spell-row.is-open").forEach((node) => node.classList.remove("is-open"));
  if (row) row.classList.add("is-open");
  fillCard(spell);
  const hash = `#${selectedClassId}/${spell.id}`;
  if (location.hash !== hash) {
    history.replaceState(null, "", hash);
  }
}

function renderLineFilter(classInfo) {
  const lines = classLines(classInfo);
  if (lines.length <= 1) return null;

  const bar = el("div", "line-filter");
  bar.setAttribute("role", "group");
  bar.setAttribute("aria-label", "Spell line filter");

  const options = [{ id: "all", name: "All lines" }, ...lines];
  options.forEach((line) => {
    const button = el("button", "line-filter-btn", line.name);
    button.type = "button";
    if (line.id === selectedLineId) button.classList.add("active");
    button.addEventListener("click", () => {
      selectedLineId = line.id;
      lineByClass[classInfo.id] = selectedLineId;
      selectedSpellId = "";
      renderTable(classInfo);
    });
    bar.append(button);
  });
  return bar;
}

function renderTable(classInfo) {
  const lines = classLines(classInfo);
  if (selectedLineId !== "all" && !lines.some((line) => line.id === selectedLineId)) {
    selectedLineId = "all";
  }
  lineByClass[classInfo.id] = selectedLineId;

  const visible = filteredSpells(classInfo);
  spellList.replaceChildren();
  spellList.append(el("h1", "", classInfo.label));

  const filter = renderLineFilter(classInfo);
  if (filter) spellList.append(filter);

  const count = visible.length;
  const total = classInfo.spells.length;
  const meta =
    selectedLineId === "all" || lines.length <= 1
      ? `${count} castable splash spell${count === 1 ? "" : "s"}, highest level first.`
      : `${count} of ${total} spells in this line, highest level first.`;
  spellList.append(el("p", "spell-list-meta", meta));

  const table = el("table", "spell-table");
  const thead = document.createElement("thead");
  const headRow = document.createElement("tr");
  headRow.append(el("th", "", "Spell Name"), el("th", "level-col", "Level"));
  thead.append(headRow);
  table.append(thead);

  const tbody = document.createElement("tbody");
  visible.forEach((spell) => {
    const row = document.createElement("tr");
    row.className = "spell-row";
    row.tabIndex = 0;
    row.dataset.spellId = spell.id;

    const nameCell = document.createElement("td");
    const wrap = el("div", "spell-row-name");
    if (spell.icon) {
      const img = document.createElement("img");
      img.src = spell.icon;
      img.alt = "";
      wrap.append(img);
    }
    const link = openInNewTab(document.createElement("a"));
    link.className = "spell-row-link";
    link.href = spell.url;
    link.textContent = spell.name;
    link.addEventListener("click", (event) => {
      event.stopPropagation();
      selectSpell(spell, row);
    });
    wrap.append(link);
    nameCell.append(wrap);

    const levelCell = el("td", "level-col", String(spell.level));
    row.append(nameCell, levelCell);

    const open = () => selectSpell(spell, row);
    row.addEventListener("mouseenter", open);
    row.addEventListener("focus", open);
    row.addEventListener("click", (event) => {
      if (event.target.closest("a")) return;
      open();
    });
    row.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        open();
      }
    });

    if (spell.id === selectedSpellId) {
      row.classList.add("is-open");
      fillCard(spell);
    }
    tbody.append(row);
  });
  table.append(tbody);
  spellList.append(table);

  if (!visible.length) {
    selectedSpellId = "";
    showEmptyCard();
    return;
  }

  if (!selectedSpellId || !visible.some((spell) => spell.id === selectedSpellId)) {
    const first = visible[0];
    const firstRow = tbody.querySelector(".spell-row");
    selectSpell(first, firstRow);
  }
}

function renderNav() {
  navList.replaceChildren();
  data.classes.forEach((classInfo) => {
    const button = el("button", "nav-btn", classInfo.label);
    button.type = "button";
    if (classInfo.id === selectedClassId) button.classList.add("active");
    button.addEventListener("click", () => {
      selectedClassId = classInfo.id;
      selectedSpellId = "";
      selectedLineId = lineByClass[classInfo.id] || "all";
      history.replaceState(null, "", `#${classInfo.id}`);
      renderNav();
      renderTable(classInfo);
    });
    navList.append(button);
  });
}

function parseHash() {
  const raw = (location.hash || "").replace(/^#/, "");
  if (!raw) return { classId: "", spellId: "" };
  const [classId, spellId = ""] = raw.split("/");
  return { classId, spellId };
}

function applyHash() {
  const { classId, spellId } = parseHash();
  const match = data.classes.find((item) => item.id === classId) || data.classes[0];
  selectedClassId = match.id;
  selectedSpellId = spellId;
  selectedLineId = lineByClass[match.id] || "all";
  if (spellId) {
    const spell = match.spells.find((item) => item.id === spellId);
    if (!spell) {
      selectedSpellId = "";
    } else if (spell.group_id) {
      // Keep All unless the user already picked a line for this class.
      if (selectedLineId !== "all" && String(spell.group_id) !== selectedLineId) {
        selectedLineId = "all";
        lineByClass[match.id] = "all";
      }
    }
  }
  renderNav();
  renderTable(match);
}

function showUpdated(value) {
  const node = document.getElementById("last-updated");
  if (!node || !value) return;
  node.textContent = `Last updated ${value}`;
}

async function start() {
  try {
    const response = await fetch("data/spells.json");
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    data = await response.json();
  } catch (error) {
    spellList.replaceChildren(
      el("p", "loading", "Could not load data/spells.json. Open this site through GitHub Pages or a local web server.")
    );
    showEmptyCard();
    return;
  }
  if (!data.classes || !data.classes.length) {
    spellList.replaceChildren(el("p", "loading", "No splash spells are in the catalog yet."));
    showEmptyCard();
    return;
  }
  showUpdated(data.updated);
  applyHash();
  window.addEventListener("hashchange", applyHash);
}

start();
