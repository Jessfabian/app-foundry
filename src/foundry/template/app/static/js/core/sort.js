// Sortable tables: [data-sortable] header buttons [data-action="sort"] reorder the existing body rows.
// Column type comes from th[data-type] (text, number, date); empty values always sort last.
import { load, save } from "./persist.js";

const collator = new Intl.Collator(undefined, { numeric: true, sensitivity: "base" });
const wired = new WeakSet();

function cellValue(row, index) {
  const cell = row.cells[index];
  return cell ? (cell.dataset.value ?? cell.textContent.trim()) : "";
}

function compare(type, a, b) {
  if (type === "number") return Number(a) - Number(b);
  return collator.compare(a, b);
}

export function wireSort(scope = document) {
  for (const table of scope.querySelectorAll("[data-sortable]")) {
    if (wired.has(table)) continue;
    const element = table.querySelector("table");
    if (!element || !element.tHead || !element.tBodies[0]) continue;
    wired.add(table);

    const body = element.tBodies[0];
    const status = table.querySelector("[data-table-status]");
    const key = `sort:${table.id}`;
    let active = null;

    const sortBy = (th, direction, announce = true) => {
      for (const header of element.tHead.rows[0].cells) header.removeAttribute("aria-sort");
      th.setAttribute("aria-sort", direction);
      const factor = direction === "ascending" ? 1 : -1;
      const type = th.dataset.type || "text";
      const rows = [...body.rows].map((row) => [cellValue(row, th.cellIndex), row]);
      rows.sort(([a], [b]) => {
        if (a === "" || b === "") return (a === "") - (b === "");
        return factor * compare(type, a, b);
      });
      body.append(...rows.map(([, row]) => row));
      active = { key: th.dataset.key, direction };
      if (announce && status) {
        status.textContent = `Sorted by ${th.textContent.trim()}, ${direction}`;
      }
    };

    const headerFor = (columnKey) =>
      [...element.tHead.rows[0].cells].find((th) => th.dataset.key === columnKey && th.querySelector('[data-action="sort"]'));

    element.tHead.addEventListener("click", (event) => {
      const button = event.target.closest('[data-action="sort"]');
      if (!button) return;
      const th = button.closest("th");
      const direction = th.getAttribute("aria-sort") === "ascending" ? "descending" : "ascending";
      sortBy(th, direction);
      if (table.id) save(key, active);
    });

    table.addEventListener("foundry:rows-changed", () => {
      const th = active && headerFor(active.key);
      if (th) sortBy(th, active.direction, false);
    });

    const stored = table.id ? load(key, null) : null;
    const th = stored && headerFor(stored.key);
    if (th && (stored.direction === "ascending" || stored.direction === "descending")) {
      sortBy(th, stored.direction, false);
    }
  }
}
