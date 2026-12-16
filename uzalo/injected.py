"""Minimalist CSS overrides and JS bridge for chat.zalo.me inside WebKit2GTK."""

from __future__ import annotations

LITE_CSS = """
/* Ultra-slim scrollbars & crisp typography */
::-webkit-scrollbar {
  width: 5px !important;
  height: 5px !important;
}
::-webkit-scrollbar-track {
  background: transparent !important;
}
::-webkit-scrollbar-thumb {
  background: rgba(130, 140, 155, 0.35) !important;
  border-radius: 999px !important;
}
::-webkit-scrollbar-thumb:hover {
  background: rgba(130, 140, 155, 0.6) !important;
}

body {
  -webkit-font-smoothing: antialiased !important;
}

/* Clean mode: hide non-essential PC download upsells while keeping QR login untouched */
html.uzalo-clean .zl-banner-download,
html.uzalo-clean [class*="banner-download"],
html.uzalo-clean [class*="pc-banner"] {
  display: none !important;
}

/* Focus Mode (Ctrl+Shift+M): hide far-left blue nav rail to maximize chat space */
html.uzalo-focus #main-tab,
html.uzalo-focus nav#main-tab,
html.uzalo-focus [data-id="div_Main_Tab"] {
  display: none !important;
}
"""


def build_bridge_js(lite_mode: bool, focus_mode: bool, dark_mode: bool) -> str:
    """Build DOCUMENT_START user script that syncs state, title, notifications, and paste."""
    lite_str = "true" if lite_mode else "false"
    focus_str = "true" if focus_mode else "false"
    dark_str = "true" if dark_mode else "false"
    return f"""
(function () {{
  if (window.__uzaloInitialized) return;
  window.__uzaloInitialized = true;

  function postToHost(payload) {{
    try {{
      var h = window.webkit && window.webkit.messageHandlers && window.webkit.messageHandlers.uzalo;
      if (h && typeof h.postMessage === "function") {{
        h.postMessage(JSON.stringify(payload));
      }}
    }} catch (e) {{}}
  }}

  function syncThemeStorage(isDark) {{
    try {{
      var targetTheme = isDark ? "dark" : "light";
      var raw = window.localStorage.getItem("za_theme");
      if (!raw) {{
        window.localStorage.setItem("za_theme", JSON.stringify({{ theme: targetTheme }}));
        return true;
      }}
      return false;
    }} catch (e) {{
      return false;
    }}
  }}

  // Apply initial preferences before page scripts initialize
  syncThemeStorage({dark_str});
  document.documentElement.classList.toggle("uzalo-clean", {lite_str});
  document.documentElement.classList.toggle("uzalo-focus", {focus_str});

  window.__uzaloApplyState = function (opts) {{
    opts = opts || {{}};
    if ("liteMode" in opts) {{
      document.documentElement.classList.toggle("uzalo-clean", !!opts.liteMode);
    }}
    if ("focusMode" in opts) {{
      document.documentElement.classList.toggle("uzalo-focus", !!opts.focusMode);
    }}
    if ("darkMode" in opts) {{
      try {{
        var nextTheme = opts.darkMode ? "dark" : "light";
        window.localStorage.setItem("za_theme", JSON.stringify({{ theme: nextTheme }}));
      }} catch (e) {{}}
    }}
  }};

  // Bridge Web Notifications cleanly to Attention-governed native desktop notifications
  var notifByKey = Object.create(null);
  window.__uzaloOpenThread = function (key) {{
    var n = notifByKey[String(key || "")];
    if (!n) return false;
    var invoked = false;
    var evt = {{ type: "click", target: n, currentTarget: n, preventDefault: function () {{}} }};
    if (typeof n.onclick === "function") {{
      try {{ n.onclick.call(n, evt); invoked = true; }} catch (e) {{}}
    }}
    var list = (n._clickListeners || []).slice();
    for (var i = 0; i < list.length; i++) {{
      try {{
        if (typeof list[i] === "function") {{
          list[i].call(n, evt);
          invoked = true;
        }} else if (list[i] && typeof list[i].handleEvent === "function") {{
          list[i].handleEvent(evt);
          invoked = true;
        }}
      }} catch (e) {{}}
    }}
    return invoked;
  }};

  if (typeof window.Notification === "function") {{
    var NativeNotification = window.Notification;
    var WrappedNotification = function (title, options) {{
      var opts = options || {{}};
      this.title = String(title || "UZalo");
      this.body = opts.body ? String(opts.body) : "";
      this.tag = opts.tag ? String(opts.tag) : "";
      this.silent = !!opts.silent;
      this.onclick = null;
      this._clickListeners = [];
      var key = this.tag || this.title;
      notifByKey[key] = this;
      postToHost({{
        type: "notify",
        title: this.title,
        body: this.body,
        tag: this.tag,
        key: key,
        silent: this.silent
      }});
    }};
    WrappedNotification.prototype.close = function () {{}};
    WrappedNotification.prototype.addEventListener = function (type, fn) {{
      if (type === "click" && (typeof fn === "function" || (fn && typeof fn.handleEvent === "function"))) {{
        if (this._clickListeners.indexOf(fn) === -1) {{
          this._clickListeners.push(fn);
        }}
      }}
    }};
    WrappedNotification.prototype.removeEventListener = function (type, fn) {{
      if (type === "click" && this._clickListeners) {{
        this._clickListeners = this._clickListeners.filter(function (item) {{ return item !== fn; }});
      }}
    }};
    WrappedNotification.prototype.dispatchEvent = function () {{ return false; }};
    try {{
      Object.defineProperty(WrappedNotification, "permission", {{
        get: function () {{ return NativeNotification.permission; }}
      }});
    }} catch (e) {{
      WrappedNotification.permission = NativeNotification.permission;
    }}
    if (typeof NativeNotification.requestPermission === "function") {{
      WrappedNotification.requestPermission = function (cb) {{
        return NativeNotification.requestPermission(cb);
      }};
    }}
    window.Notification = WrappedNotification;
  }}

  // Watch document.title for unread message counts
  var lastTitle = "";
  function emitTitleIfChanged() {{
    var current = document.title || "";
    if (current !== lastTitle) {{
      lastTitle = current;
      postToHost({{ type: "title", title: current }});
    }}
  }}

  function attachTitleObserver() {{
    emitTitleIfChanged();
    var titleEl = document.querySelector("title");
    if (titleEl && typeof MutationObserver === "function") {{
      var obs = new MutationObserver(emitTitleIfChanged);
      obs.observe(titleEl, {{ childList: true, characterData: true, subtree: true }});
    }}
  }}

  if (document.readyState === "loading") {{
    document.addEventListener("DOMContentLoaded", attachTitleObserver, {{ once: true }});
  }} else {{
    attachTitleObserver();
  }}
  window.setInterval(emitTitleIfChanged, 2000);

  // Detect Zalo Web "Hãy tải Zalo PC" call upsell modal and notify host to launch Desktop call engine
  var lastCallPromptAt = 0;
  function maybeReportCallUpsell(node) {{
    if (!node || node.nodeType !== 1) return;
    var now = Date.now();
    if (now - lastCallPromptAt < 1500) return;
    var target = node.matches && node.matches('.zl-modal, [role="dialog"], [class*="modal"], [class*="popup"]')
      ? node
      : (node.querySelector ? node.querySelector('.zl-modal, [role="dialog"], [class*="modal"], [class*="popup"]') : null);
    var text = ((target || node).innerText || "").toLowerCase();
    if (!text || text.length > 900) return;
    var mentionsPc = text.indexOf("tải zalo pc") !== -1 || text.indexOf("download zalo pc") !== -1 || text.indexOf("use zalo pc") !== -1;
    var mentionsCall = text.indexOf("video call") !== -1 || text.indexOf("trò chuyện video") !== -1 || text.indexOf("gọi") !== -1 || text.indexOf("call") !== -1;
    if (mentionsPc && mentionsCall) {{
      lastCallPromptAt = now;
      postToHost({{ type: "call_requested" }});
    }}
  }}

  function attachCallModalObserver() {{
    if (!document.body || typeof MutationObserver !== "function") return;
    var modalObs = new MutationObserver(function (mutations) {{
      for (var i = 0; i < mutations.length; i++) {{
        var added = mutations[i].addedNodes;
        for (var j = 0; j < added.length; j++) {{
          maybeReportCallUpsell(added[j]);
        }}
      }}
    }});
    modalObs.observe(document.body, {{ childList: true, subtree: true }});
  }}

  if (document.readyState === "loading") {{
    document.addEventListener("DOMContentLoaded", attachCallModalObserver, {{ once: true }});
  }} else {{
    attachCallModalObserver();
  }}

  // Paste PNG screenshot directly into active chat input
  window.__uzaloPastePngBase64 = function (b64) {{
    try {{
      var bin = window.atob(b64);
      var bytes = new Uint8Array(bin.length);
      for (var i = 0; i < bin.length; i++) {{
        bytes[i] = bin.charCodeAt(i);
      }}
      var file = new File([bytes], "screenshot-" + Date.now() + ".png", {{ type: "image/png" }});
      var dt = new DataTransfer();
      dt.items.add(file);
      var target = document.activeElement || document.body || document.documentElement;
      var evt = new ClipboardEvent("paste", {{
        bubbles: true,
        cancelable: true,
        clipboardData: dt
      }});
      target.dispatchEvent(evt);
      return true;
    }} catch (e) {{
      return false;
    }}
  }};
}})();
"""
