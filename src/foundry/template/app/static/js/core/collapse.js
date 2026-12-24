// Collapsible sections: [data-collapsible] with an id, a [data-action="toggle"] button and a [data-collapse-body].
import { load, save } from "./persist.js";

const wired = new WeakSet();

function own(root, selector) {
  return [...root.querySelectorAll(selector)].find((el) => el.closest("[data-collapsible]") === root);
}

export function wireCollapse(scope = document) {
  for (const section of scope.querySelectorAll("[data-collapsible]")) {
    if (wired.has(section)) continue;
    const toggle = own(section, '[data-action="toggle"]');
    const body = own(section, "[data-collapse-body]");
    if (!toggle || !body) continue;
    wired.add(section);

    const key = `collapse:${section.id}`;
    const apply = (collapsed) => {
      section.toggleAttribute("data-collapsed", collapsed);
      body.hidden = collapsed;
      toggle.setAttribute("aria-expanded", String(!collapsed));
    };

    apply(section.id ? load(key, false) === true : false);
    toggle.addEventListener("click", () => {
      const collapsed = !section.hasAttribute("data-collapsed");
      apply(collapsed);
      if (section.id) save(key, collapsed);
    });
  }
}
