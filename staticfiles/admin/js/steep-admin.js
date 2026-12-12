// Steep admin theme — small progressive-enhancement touches that CSS alone
// can't do.
(function () {
  "use strict";

  // The ClearableFileInput's "Currently: <a>filename</a>" link is truncated
  // with an ellipsis on narrow screens (see steep-admin.css); expose the
  // full filename as a native tooltip via `title` so it's never fully lost.
  function addFullNameTitles() {
    document.querySelectorAll("p.file-upload > a").forEach(function (a) {
      if (!a.title) {
        a.title = a.textContent.trim();
      }
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", addFullNameTitles);
  } else {
    addFullNameTitles();
  }
})();
