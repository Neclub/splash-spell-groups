const navList = document.getElementById("navList");
const spellList = document.getElementById("spell-list");
const card = document.getElementById("spell-card");
const spellPanel = document.getElementById("spell-panel");

let data = null;
let selectedClassId = "";
let selectedSpellId = "";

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

function renderTable(classInfo) {
  spellList.replaceChildren();
  spellList.append(el("h1", "", classInfo.label));
  const count = classInfo.spells.length;
  spellList.append(
    el("p", "spell-list-meta", `${count} castable splash spell${count === 1 ? "" : "s"}, highest level first.`)
  );

  const table = el("table", "spell-table");
  const thead = document.createElement("thead");
  const headRow = document.createElement("tr");
  headRow.append(el("th", "", "Spell Name"), el("th", "level-col", "Level"));
  thead.append(headRow);
  table.append(thead);

  const tbody = document.createElement("tbody");
  classInfo.spells.forEach((spell) => {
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

  if (!selectedSpellId && classInfo.spells.length) {
    const first = classInfo.spells[0];
    const firstRow = tbody.querySelector(".spell-row");
    selectSpell(first, firstRow);
  } else if (!classInfo.spells.some((spell) => spell.id === selectedSpellId)) {
    showEmptyCard();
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
  if (spellId && !match.spells.some((spell) => spell.id === spellId)) {
    selectedSpellId = "";
  }
  renderNav();
  renderTable(match);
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
  applyHash();
  window.addEventListener("hashchange", applyHash);
}

start();
