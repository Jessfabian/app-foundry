// Remember small UI choices (panel open/closed, pane sizes, sort order) per app in localStorage.
// Keys are stored as `foundry:<app-slug>:<key>`; the slug comes from <body data-app-slug>.

function storageKey(key) {
  const slug = document.body?.dataset.appSlug || "app";
  return `foundry:${slug}:${key}`;
}

export function save(key, value) {
  try {
    if (value === undefined || value === null) {
      localStorage.removeItem(storageKey(key));
    } else {
      localStorage.setItem(storageKey(key), JSON.stringify(value));
    }
  } catch {
    // Storage can be full or disabled; remembering choices is a nicety, never an error.
  }
}

export function load(key, fallback) {
  try {
    const raw = localStorage.getItem(storageKey(key));
    return raw === null ? fallback : JSON.parse(raw);
  } catch {
    return fallback;
  }
}
