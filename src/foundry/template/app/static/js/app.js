// Shared behaviors for every page. Page scripts can import helpers from here:
//   import { toast, confirmDialog, openModal, closeModal, wire } from "../app.js";
import { wireCollapse } from "./core/collapse.js";
import { installDemo, isDemo } from "./core/demo.js";
import { closeModal, confirmDialog, openModal, wireModals } from "./core/modal.js";
import { load, save } from "./core/persist.js";
import { wireResize } from "./core/resize.js";
import { wireFilter } from "./core/filter.js";
import { wireSort } from "./core/sort.js";
import { toast } from "./core/toast.js";

// Wire every [data-collapsible], [data-resizable], [data-filterable], [data-sortable] and
// [data-modal-open] inside `scope`. Safe to call again after inserting new markup.
export function wire(scope = document) {
  wireCollapse(scope);
  wireResize(scope);
  wireFilter(scope);
  wireSort(scope);
  wireModals();
}

installDemo();
wire();

export { closeModal, confirmDialog, isDemo, load, openModal, save, toast };
