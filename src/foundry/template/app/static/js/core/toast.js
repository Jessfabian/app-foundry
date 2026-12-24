// Toast notifications: `toast("Saved")` or `toast("Could not save", { tone: "error" })`.
// Tones: info, success, warning, error. Messages stay 5s (longer while hovered or focused).

const CLOSE_ICON =
  '<svg class="c-icon" data-component="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" ' +
  'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M6 6l12 12M18 6L6 18"/></svg>';

function announce(message) {
  if (typeof document.ariaNotify === "function") {
    document.ariaNotify(message);
    return;
  }
  const live = document.querySelector("[data-toast-live]");
  if (!live) return;
  live.textContent = "";
  requestAnimationFrame(() => {
    live.textContent = message;
  });
}

function showStack(stack) {
  if (typeof stack.showPopover !== "function") return;
  // Re-showing moves the stack to the top of the top layer, above any dialog opened since.
  if (stack.matches(":popover-open")) stack.hidePopover();
  stack.showPopover();
}

export function toast(message, { tone = "info", timeout = 5000 } = {}) {
  const stack = document.querySelector("[data-toast-stack]");
  if (!stack) return null;

  const item = document.createElement("div");
  item.className = `c-toast__item c-toast__item--${tone}`;
  const text = document.createElement("span");
  text.className = "c-toast__message";
  text.textContent = message;
  const close = document.createElement("button");
  close.type = "button";
  close.className = "c-icon-button c-icon-button--ghost c-icon-button--sm";
  close.dataset.component = "icon-button";
  close.setAttribute("aria-label", "Dismiss");
  close.title = "Dismiss";
  close.innerHTML = CLOSE_ICON;
  item.append(text, close);

  let timer = 0;
  const dismiss = () => {
    clearTimeout(timer);
    const next = item.nextElementSibling || item.previousElementSibling;
    const hadFocus = item.contains(document.activeElement);
    item.remove();
    if (hadFocus && next) next.querySelector("button")?.focus();
    if (!stack.children.length && typeof stack.hidePopover === "function" && stack.matches(":popover-open")) {
      stack.hidePopover();
    }
  };
  const schedule = () => {
    clearTimeout(timer);
    if (timeout > 0) timer = setTimeout(dismiss, timeout);
  };
  close.addEventListener("click", dismiss);
  item.addEventListener("pointerenter", () => clearTimeout(timer));
  item.addEventListener("pointerleave", schedule);
  item.addEventListener("focusin", () => clearTimeout(timer));
  item.addEventListener("focusout", schedule);

  stack.append(item);
  showStack(stack);
  announce(message);
  schedule();
  return item;
}
