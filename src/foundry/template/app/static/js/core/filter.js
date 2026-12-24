// Filterable tables: [data-filterable] with a [data-filter-input]; rows whose text doesn't match are hidden.
// After changing rows from page code, dispatch `foundry:rows-changed` on the table root.

const wired = new WeakSet();

function rowText(row) {
  return [...row.querySelectorAll("td[data-key]")]
    .map((cell) => cell.textContent)
    .join(" ")
    .toLocaleLowerCase();
}

export function wireFilter(scope = document) {
  for (const table of scope.querySelectorAll("[data-filterable]")) {
    if (wired.has(table)) continue;
    const input = table.querySelector("[data-filter-input]");
    const body = table.querySelector("tbody");
    if (!input || !body) continue;
    wired.add(table);

    const count = table.querySelector("[data-filter-count]");
    const empty = table.querySelector("[data-filter-empty]");
    let texts = new WeakMap();
    let timer = 0;

    const apply = () => {
      const query = input.value.trim().toLocaleLowerCase();
      const rows = [...body.rows];
      let shown = 0;
      for (const row of rows) {
        if (!texts.has(row)) texts.set(row, rowText(row));
        const match = !query || texts.get(row).includes(query);
        row.hidden = !match;
        if (match) shown += 1;
      }
      if (count) {
        count.textContent = query ? `${shown} of ${rows.length}` : `${rows.length} ${rows.length === 1 ? "row" : "rows"}`;
      }
      if (empty) empty.hidden = !(query && shown === 0);
    };

    input.addEventListener("input", () => {
      clearTimeout(timer);
      timer = setTimeout(apply, 80);
    });
    input.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && input.value) {
        event.preventDefault();
        input.value = "";
        apply();
      }
    });
    table.addEventListener("click", (event) => {
      if (!event.target.closest('[data-action="clear-filter"]')) return;
      input.value = "";
      apply();
      input.focus();
    });
    table.addEventListener("foundry:rows-changed", () => {
      texts = new WeakMap();
      apply();
    });
  }
}
