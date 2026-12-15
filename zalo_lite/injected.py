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

/* Lite cleanup: hide non-essential PC download upsells while keeping QR login untouched */
html.zalo-lite-clean .zl-banner-download,
html.zalo-lite-clean [class*="banner-download"],
html.zalo-lite-clean [class*="pc-banner"] {
  display: none !important;
}

/* Focus Mode (Ctrl+Shift+M): hide far-left blue nav rail to maximize chat space */
html.zalo-lite-focus #main-tab,
html.zalo-lite-focus nav#main-tab,
html.zalo-lite-focus [data-id="div_Main_Tab"] {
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
  if (window.__zaloLiteInitialized) return;
  window.__zaloLiteInitialized = true;

  function postToHost(payload) {{
    try {{
      var h = window.webkit && window.webkit.messageHandlers && window.webkit.messageHandlers.zaloLite;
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
  document.documentElement.classList.toggle("zalo-lite-clean", {lite_str});
  document.documentElement.classList.toggle("zalo-lite-focus", {focus_str});

  window.__zaloLiteApplyState = function (opts) {{
    opts = opts || {{}};
    if ("liteMode" in opts) {{
      document.documentElement.classList.toggle("zalo-lite-clean", !!opts.liteMode);
    }}
    if ("focusMode" in opts) {{
      document.documentElement.classList.toggle("zalo-lite-focus", !!opts.focusMode);
    }}
    if ("darkMode" in opts) {{
      try {{
        var nextTheme = opts.darkMode ? "dark" : "light";
        window.localStorage.setItem("za_theme", JSON.stringify({{ theme: nextTheme }}));
      }} catch (e) {{}}
    }}
  }};

  // Bridge Web Notifications to native desktop notifications
  if (typeof window.Notification === "function") {{
    var NativeNotification = window.Notification;
    var WrappedNotification = function (title, options) {{
      postToHost({{
        type: "notify",
        title: String(title || "Zalo"),
        body: options && options.body ? String(options.body) : ""
      }});
      try {{
        return new NativeNotification(title, options);
      }} catch (e) {{
        return {{ close: function () {{}} }};
      }}
    }};
    WrappedNotification.prototype = NativeNotification.prototype;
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

  // Paste PNG screenshot directly into active chat input
  window.__zaloLitePastePngBase64 = function (b64) {{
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
