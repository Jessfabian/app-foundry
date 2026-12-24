// Resizable split panes: [data-resizable] with an id and a [data-resize-handle] divider.
// The start pane's share is stored as a fraction and applied through the --split-start custom property.
import { load, save } from "./persist.js";

const MIN = 0.2;
const MAX = 0.8;
const wired = new WeakSet();

const clamp = (value) => Math.min(MAX, Math.max(MIN, value));

export function wireResize(scope = document) {
  for (const pane of scope.querySelectorAll("[data-resizable]")) {
    if (wired.has(pane)) continue;
    const handle = [...pane.children].find((el) => el.hasAttribute("data-resize-handle"));
    if (!handle) continue;
    wired.add(pane);

    const key = `resize:${pane.id}`;
    let fraction = null;

    const apply = (value) => {
      fraction = clamp(value);
      pane.style.setProperty("--split-start", `${(fraction * 100).toFixed(2)}%`);
      handle.setAttribute("aria-valuenow", String(Math.round(fraction * 100)));
    };
    const current = () => {
      if (fraction !== null) return fraction;
      const start = handle.previousElementSibling;
      return start ? start.getBoundingClientRect().width / pane.getBoundingClientRect().width : 0.5;
    };
    const remember = () => {
      if (pane.id && fraction !== null) save(key, fraction);
    };

    const stored = pane.id ? load(key, null) : null;
    if (typeof stored === "number") apply(stored);

    handle.addEventListener("pointerdown", (event) => {
      if (event.button !== 0) return;
      event.preventDefault();
      handle.setPointerCapture(event.pointerId);
      pane.setAttribute("data-resizing", "");
    });
    handle.addEventListener("pointermove", (event) => {
      if (!pane.hasAttribute("data-resizing")) return;
      const box = pane.getBoundingClientRect();
      apply((event.clientX - box.left - handle.offsetWidth / 2) / box.width);
    });
    const stop = (event) => {
      if (!pane.hasAttribute("data-resizing")) return;
      pane.removeAttribute("data-resizing");
      if (handle.hasPointerCapture(event.pointerId)) handle.releasePointerCapture(event.pointerId);
      remember();
    };
    handle.addEventListener("pointerup", stop);
    handle.addEventListener("pointercancel", stop);

    handle.addEventListener("keydown", (event) => {
      const step = event.shiftKey ? 0.1 : 0.02;
      const moves = {
        ArrowLeft: () => current() - step,
        ArrowRight: () => current() + step,
        Home: () => MIN,
        End: () => MAX,
      };
      if (!(event.key in moves)) return;
      event.preventDefault();
      apply(moves[event.key]());
      remember();
    });

    handle.addEventListener("dblclick", () => {
      fraction = null;
      pane.style.setProperty("--split-start", "");
      handle.setAttribute("aria-valuenow", "50");
      if (pane.id) save(key, null);
    });
  }
}
