// Modal dialogs (native <dialog>): open with [data-modal-open="<id>"], close with [data-modal-close],
// Escape, or code. `confirmDialog(id)` resolves true only when the confirm button was used.

let wired = false;

export function openModal(id) {
  const dialog = document.getElementById(id);
  if (dialog instanceof HTMLDialogElement && !dialog.open) dialog.showModal();
  return dialog;
}

export function closeModal(id, value = "") {
  const dialog = document.getElementById(id);
  if (dialog instanceof HTMLDialogElement && dialog.open) dialog.close(value);
}

export function confirmDialog(id) {
  const dialog = document.getElementById(id);
  if (!(dialog instanceof HTMLDialogElement)) return Promise.resolve(false);
  dialog.returnValue = "";
  return new Promise((resolve) => {
    dialog.addEventListener(
      "close",
      () => {
        const confirmed = dialog.returnValue === "confirm";
        dialog.returnValue = "";
        resolve(confirmed);
      },
      { once: true },
    );
    if (!dialog.open) dialog.showModal();
  });
}

export function wireModals() {
  if (wired) return;
  wired = true;
  document.addEventListener("click", (event) => {
    const opener = event.target.closest("[data-modal-open]");
    if (opener) {
      event.preventDefault();
      openModal(opener.dataset.modalOpen);
      return;
    }
    const closer = event.target.closest("[data-modal-close]");
    if (closer) closer.closest("dialog")?.close();
  });
  // Modal dialogs close on Escape natively; this also covers dialogs opened without showModal().
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || event.defaultPrevented) return;
    for (const dialog of document.querySelectorAll("dialog[open]")) {
      if (!dialog.matches(":modal")) dialog.close();
    }
  });
}
