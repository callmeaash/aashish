(function () {
  var root = document.documentElement, mode = document.getElementById("mode");
  function show() { mode.textContent = root.dataset.theme === "dark" ? "light" : "dark"; }
  mode.onclick = function () { root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark"; localStorage.setItem("theme", root.dataset.theme); show(); };
  show();

  var find = document.getElementById("find"), found = document.getElementById("found"), posts = null;
  function esc(s) { return s.replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function draw() {
    var words = find.value.toLowerCase().split(/\s+/).filter(Boolean);
    if (!words.length || !posts) { found.hidden = true; return; }
    var hits = posts.filter(function (p) { var text = (p.t + " " + p.s + " " + p.k).toLowerCase(); return words.every(function (w) { return text.indexOf(w) >= 0; }); }).slice(0, 8);
    found.innerHTML = hits.length ? hits.map(function (p) { return '<a href="' + p.u + '"><b>' + esc(p.t) + "</b><span>" + esc(p.d) + (p.k ? " · " + esc(p.k) : "") + "</span></a>"; }).join("") : '<p>No post matches "' + esc(find.value) + '".</p>';
    found.hidden = false;
  }
  find.addEventListener("focus", function () { if (!posts) fetch("/search.json").then(function (r) { return r.json(); }).then(function (list) { posts = list; draw(); }); });
  find.addEventListener("input", draw);
  find.addEventListener("keydown", function (e) { if (e.key === "Escape") { find.value = ""; draw(); find.blur(); } if (e.key === "Enter") { var first = found.querySelector("a"); if (first) location.href = first.href; } });
  document.addEventListener("keydown", function (e) { if (e.key === "/" && !/INPUT|TEXTAREA/.test(document.activeElement.tagName)) { e.preventDefault(); find.focus(); } });
  document.addEventListener("click", function (e) { if (!e.target.closest(".find")) found.hidden = true; });

  var links = [].slice.call(document.querySelectorAll(".toc a"));
  if (links.length) {
    var heads = links.map(function (a) { return document.getElementById(decodeURIComponent(a.hash.slice(1))); });
    var mark = function () {
      var at = 0;
      heads.forEach(function (h, i) { if (h && h.getBoundingClientRect().top < 120) at = i; });
      links.forEach(function (a, i) { a.classList.toggle("on", i === at); });
    };
    addEventListener("scroll", mark, { passive: true }); mark();
  }
})();
