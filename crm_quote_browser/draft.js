/* Streamlit 1.52.1 has no public client callback for the native data editor.
 * This bridge observes only the explicitly registered quotation widget.
 */
const QuoteDraft = (() => {
  function canonical(value) {
    if (Array.isArray(value)) return value.map(canonical);
    if (value && typeof value === "object") {
      return Object.fromEntries(Object.keys(value).sort().map(key => [key, canonical(value[key])]));
    }
    return value;
  }

  function managerFor(document) {
    const app = document.querySelector('[data-testid="stApp"]');
    const key = Object.keys(app ?? {}).find(name => name.startsWith("__reactFiber$"));
    for (let fiber = app?.[key]; fiber; fiber = fiber.return) {
      const manager = fiber.stateNode?.widgetMgr;
      if (typeof manager?.setStringValue === "function" &&
          typeof manager.getStringValue === "function") return manager;
    }
    throw new Error("Streamlit widget manager unavailable");
  }

  function attach(host) {
    const manager = managerFor(host.document);
    if (manager.__aplQuoteDraft) return manager.__aplQuoteDraft;
    const storage = host.localStorage;
    const prefix = `apl-quote-grid-v1:${host.location.pathname}:`;
    storage.setItem(prefix + "probe", "1");
    storage.removeItem(prefix + "probe");
    let registered;
    const storageKey = (scope, writer) => `${prefix}${scope}:${writer}`;
    const setStringValue = manager.setStringValue;
    manager.setStringValue = function (widget, value, source, fragmentId) {
      if (source?.fromUi && registered && widget?.id?.endsWith("-" + registered.editor.widget)) {
        try {
          const delta = JSON.parse(value);
          if (delta?.edited_rows && Array.isArray(delta.added_rows) && Array.isArray(delta.deleted_rows)) {
            const {scope, editor} = registered;
            if (!storage.getItem(storageKey(scope, "closed:" + editor.draft))) {
              storage.setItem(storageKey(scope, editor.writer + ":" + editor.draft), JSON.stringify({
                ...editor, delta, editedAt: Date.now(),
              }));
            }
          }
        } catch (error) {
          console.warn("Quotation browser draft write failed", error);
          const app = host.document.querySelector('[data-testid="stApp"]');
          if (app && !app.querySelector("#apl-quote-draft-error")) {
            const notice = host.document.createElement("div");
            notice.id = "apl-quote-draft-error";
            notice.setAttribute("role", "alert");
            notice.textContent = "Không lưu được nháp trên trình duyệt. Hãy đợi đồng bộ trước khi tải lại trang.";
            notice.style.cssText = "position:fixed;bottom:1rem;right:1rem;z-index:1000;padding:0.75rem;background:#fff4e5;color:#5c2900";
            app.appendChild(notice);
          }
        }
      }
      return setStringValue.call(this, widget, value, source, fragmentId);
    };
    const bridge = {
      acknowledge(scope, ack) {
        const key = storageKey(scope, ack.writer + ":" + ack.draft);
        const entry = JSON.parse(storage.getItem(key));
        if (entry?.widget === ack.widget &&
            JSON.stringify(canonical(entry.delta)) === JSON.stringify(canonical(ack.delta))) {
          storage.removeItem(key);
        }
      },
      register(scope, editor) {
        registered = {scope, editor};
      },
      read(scope) {
        const entries = [];
        const scopePrefix = storageKey(scope, "");
        for (let i = 0; i < storage.length; i++) {
          const key = storage.key(i);
          if (!key?.startsWith(scopePrefix) || key.startsWith(scopePrefix + "closed:")) continue;
          try {
            const entry = JSON.parse(storage.getItem(key));
            if (entry?.delta && !storage.getItem(storageKey(scope, "closed:" + entry.draft))) entries.push(entry);
          } catch (error) {
            console.warn("Quotation browser draft could not be read", error);
          }
        }
        return {entries: entries.sort((a, b) => b.editedAt - a.editedAt)};
      },
      remove(scope, draft) {
        storage.setItem(storageKey(scope, "closed:" + draft), "1");
        for (let i = storage.length - 1; i >= 0; i--) {
          const key = storage.key(i);
          if (!key?.startsWith(storageKey(scope, "")) || key.includes(":closed:")) continue;
          try {
            if (JSON.parse(storage.getItem(key))?.draft === draft) storage.removeItem(key);
          } catch (error) {
            console.warn("Quotation browser draft could not be removed", error);
          }
        }
      },
    };
    manager.__aplQuoteDraft = bridge;
    return bridge;
  }

  return {attach};
})();

if (typeof module !== "undefined") module.exports = QuoteDraft;
