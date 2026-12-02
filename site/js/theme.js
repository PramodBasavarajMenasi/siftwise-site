// Runs in <head> before the page paints: applies a remembered theme, so there is no flash.
// No stored choice (or no storage): the system setting decides, through CSS.
(function () {
  var root = document.documentElement;
  root.classList.add("js");
  try {
    var t = window.localStorage.getItem("siftwise-theme");
    if (t === "light" || t === "dark") root.setAttribute("data-theme", t);
  } catch (e) { /* storage blocked: follow the system setting */ }
})();
