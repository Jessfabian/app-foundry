// Static demo mode (<body data-static-demo>): writes can't reach a server, so they are answered locally
// with a `{"demo": true}` JSON response (header X-Foundry-Demo: 1) and a toast explains it.
import { toast } from "./toast.js";

export const DEMO_MESSAGE = "Demo — changes aren't saved";
const WRITES = new Set(["POST", "PUT", "PATCH", "DELETE"]);

export function isDemo() {
  return document.body.hasAttribute("data-static-demo");
}

function demoResponse() {
  return new Response(JSON.stringify({ demo: true }), {
    status: 200,
    headers: { "Content-Type": "application/json", "X-Foundry-Demo": "1" },
  });
}

export function installDemo() {
  if (!isDemo() || window.fetch.foundryDemo) return;
  const realFetch = window.fetch.bind(window);
  const demoFetch = (input, init = {}) => {
    const method = (init.method || (input instanceof Request ? input.method : "GET")).toUpperCase();
    if (!WRITES.has(method)) return realFetch(input, init);
    toast(DEMO_MESSAGE);
    return Promise.resolve(demoResponse());
  };
  demoFetch.foundryDemo = true;
  window.fetch = demoFetch;

  // Plain form posts would navigate to a page the static host doesn't have.
  document.addEventListener("submit", (event) => {
    const form = event.target;
    if (event.defaultPrevented || form.method !== "post") return;
    event.preventDefault();
    toast(DEMO_MESSAGE);
  });
}
