(function () {
  function openWhatsApp(text) {
    var url = "https://wa.me/" + window.SHOP.whatsapp + "?text=" + encodeURIComponent(text);
    window.open(url, "_blank", "noopener");
  }

  // Buy: opens WhatsApp with product name, price and link
  document.querySelectorAll(".buy[data-name]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      openWhatsApp(
        "Hello " + window.SHOP.name + ", I want to buy this bag:\n" +
        "Product: " + btn.dataset.name + "\n" +
        "Price: " + btn.dataset.price + "\n" +
        (btn.dataset.url ? "Link: " + btn.dataset.url + "\n" : "") +
        "Is it available?"
      );
    });
  });

  // Product page: thumbnails switch the big photo
  var stage = document.getElementById("stage");
  document.querySelectorAll(".thumb").forEach(function (t) {
    t.addEventListener("click", function () {
      if (stage) stage.src = t.dataset.src;
      document.querySelectorAll(".thumb").forEach(function (x) { x.classList.remove("on"); });
      t.classList.add("on");
    });
  });

  // Moving product strip: auto-scrolls, no scrollbar, drag or swipe to move it
  var reel = document.getElementById("reel");
  if (reel) {
    var box = reel.parentElement;
    var originals = Array.prototype.slice.call(reel.children);
    var addCopies = function (list) {
      list.forEach(function (n) {
        var c = n.cloneNode(true);
        c.setAttribute("aria-hidden", "true");
        c.tabIndex = -1;
        reel.appendChild(c);
      });
    };
    var guard = 0;
    while (reel.scrollWidth < box.clientWidth + 400 && guard++ < 30) addCopies(originals);
    var base = Array.prototype.slice.call(reel.children);
    addCopies(base);
    addCopies(base);                       // three identical sets = endless loop
    var period = reel.children[base.length].offsetLeft - reel.children[0].offsetLeft;
    var pos = period, holdUntil = 0, hovering = false, pressed = false, drag = null, suppress = false, last = 0;
    var SPEED = 45;                        // pixels per second, change to go faster or slower
    box.scrollLeft = pos;

    var held = function () { return pressed || drag || performance.now() < holdUntil; };
    var hold = function (ms) { holdUntil = performance.now() + ms; };
    var wrap = function () {
      if (box.scrollLeft >= 2 * period) box.scrollLeft -= period;
      else if (box.scrollLeft < period) box.scrollLeft += period;
      pos = box.scrollLeft;
    };

    var tick = function (t) {
      var dt = Math.min(0.05, (t - last) / 1000);
      last = t;
      if (!hovering && !held()) {
        pos += SPEED * dt;
        if (pos >= 2 * period) pos -= period;
        box.scrollLeft = pos;
      }
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(function (t) { last = t; requestAnimationFrame(tick); });

    box.addEventListener("scroll", function () { if (held()) { hold(1500); wrap(); } }, { passive: true });
    box.addEventListener("touchstart", function () { pressed = true; }, { passive: true });
    box.addEventListener("touchend", function () { pressed = false; hold(1500); }, { passive: true });
    box.addEventListener("touchcancel", function () { pressed = false; hold(1500); }, { passive: true });
    box.addEventListener("wheel", function () { hold(1500); }, { passive: true });
    box.addEventListener("focusin", function () { hold(3000); });
    box.addEventListener("dragstart", function (e) { e.preventDefault(); });

    box.addEventListener("pointerenter", function (e) { if (e.pointerType === "mouse") hovering = true; });
    box.addEventListener("pointerleave", function (e) { if (e.pointerType === "mouse") hovering = false; });
    box.addEventListener("pointerdown", function (e) {
      if (e.pointerType !== "mouse" || e.button !== 0) return;
      drag = { x: e.clientX, left: box.scrollLeft, moved: false, id: e.pointerId };
    });
    box.addEventListener("pointermove", function (e) {
      if (!drag) return;
      var dx = e.clientX - drag.x;
      if (!drag.moved && Math.abs(dx) > 5) {
        drag.moved = true;
        box.classList.add("dragging");
        box.setPointerCapture(drag.id);
      }
      if (drag.moved) { box.scrollLeft = drag.left - dx; wrap(); drag.left = box.scrollLeft + dx; }
    });
    var endDrag = function () {
      if (!drag) return;
      suppress = drag.moved;
      drag = null;
      box.classList.remove("dragging");
      hold(1500);
      setTimeout(function () { suppress = false; }, 0);
    };
    box.addEventListener("pointerup", endDrag);
    box.addEventListener("pointercancel", endDrag);
    box.addEventListener("click", function (e) {
      if (suppress) { e.preventDefault(); e.stopPropagation(); }
    }, true);
  }

  // Search + sort + CATEGORY FILTER
  var grid = document.getElementById("grid");
  var search = document.getElementById("search");
  var form = document.getElementById("searchForm");
  var activeCategory = "all"; // Tracks clicked category

  function apply() {
    if (!grid) return;
    var q = (search.value || "").trim().toLowerCase();
    var cards = Array.prototype.slice.call(grid.children);
    var mode = document.getElementById("sort").value;
    
    if (!grid._orig) grid._orig = cards.slice();
    var list = grid._orig.slice();
    
    if (mode === "low") list.sort(function (a, b) { return a.dataset.price - b.dataset.price; });
    if (mode === "high") list.sort(function (a, b) { return b.dataset.price - a.dataset.price; });
    
    var shown = 0;
    list.forEach(function (c) {
      // Check both search text and category
      var matchesSearch = !q || c.dataset.name.indexOf(q) !== -1;
      var matchesCategory = (activeCategory === "all") || (c.dataset.category === activeCategory);
      
      var ok = matchesSearch && matchesCategory;
      c.hidden = !ok;
      if (ok) shown++;
      grid.appendChild(c);
    });
    
    document.getElementById("count").textContent = shown;
    document.getElementById("noMatch").hidden = shown !== 0;
  }

  if (form) {
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      if (grid) { apply(); }
      else if (search.value.trim()) { location.href = "/?q=" + encodeURIComponent(search.value.trim()); }
    });
    if (grid) {
      search.addEventListener("input", apply);
      document.getElementById("sort").addEventListener("change", apply);
      
      // Category Button Click Logic
      document.querySelectorAll('.cat-btn').forEach(function(btn) {
        btn.addEventListener('click', function() {
          // Update active state on buttons
          document.querySelectorAll('.cat-btn').forEach(function(b) { b.classList.remove('active'); });
          this.classList.add('active');
          
          // Set category and apply filter
          activeCategory = this.dataset.cat;
          apply();
        });
      });

      var q0 = new URLSearchParams(location.search).get("q");
      if (q0) { search.value = q0; apply(); }
    }
  }

  // Contact pop-up
  var panel = document.getElementById("waPanel");
  var openBtn = document.getElementById("waOpen");
  if (panel && openBtn) {
    var text = document.getElementById("waText");
    function toggle(show) {
      panel.hidden = !show;
      openBtn.setAttribute("aria-expanded", show);
      if (show) text.focus();
    }
    openBtn.addEventListener("click", function () { toggle(panel.hidden); });
    document.getElementById("waClose").addEventListener("click", function () { toggle(false); });
    document.getElementById("waSend").addEventListener("click", function () {
      var msg = text.value.trim();
      if (!msg) { text.focus(); return; }
      openWhatsApp(msg);
    });
  }

  // Confirm before delete / remove
  document.querySelectorAll("form[data-confirm]").forEach(function (f) {
    f.addEventListener("submit", function (e) {
      if (!confirm(f.dataset.confirm)) e.preventDefault();
    });
  });
})();