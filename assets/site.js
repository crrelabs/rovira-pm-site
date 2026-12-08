(function () {
  var header = document.querySelector(".site-header");
  var toggle = document.querySelector(".nav-toggle");
  if (toggle && header) {
    toggle.addEventListener("click", function () {
      var open = header.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }

  document.querySelectorAll("form[data-form]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      var status = form.querySelector(".form-status");
      var trap = form.querySelector("[name='company_website']");
      if (trap && trap.value) {
        if (status) status.textContent = "Thank you. Your message was received.";
        form.reset();
        return;
      }
      var endpoint = window.FORM_ENDPOINT || "";
      var placeholder = !endpoint || /example\.com|placeholder/i.test(endpoint);
      if (placeholder) {
        if (status) {
          status.textContent = "This form is not connected yet. It will post to FORM_ENDPOINT in assets/config.js once that placeholder is replaced. Nothing was sent.";
        }
        return;
      }
      var body = new FormData(form);
      if (status) status.textContent = "Sending…";
      fetch(endpoint, { method: "POST", body: body, headers: { Accept: "application/json" } })
        .then(function (response) {
          if (!response.ok) throw new Error("Request failed");
          var next = form.getAttribute("data-success");
          if (next) {
            window.location.href = next;
            return;
          }
          if (status) status.textContent = "Thank you. Your message was sent.";
          form.reset();
        })
        .catch(function () {
          if (status) status.textContent = "The form could not be sent. Please call (888) 669-0096 or email info@rovirapm.com.";
        });
    });
  });

  var search = document.querySelector("[data-blog-search]");
  if (search) {
    var cards = Array.prototype.slice.call(document.querySelectorAll("[data-post]"));
    var empty = document.querySelector("[data-search-empty]");
    search.addEventListener("input", function () {
      var q = search.value.trim().toLowerCase();
      var shown = 0;
      cards.forEach(function (card) {
        var hit = !q || card.getAttribute("data-post").toLowerCase().indexOf(q) !== -1;
        card.hidden = !hit;
        if (hit) shown += 1;
      });
      if (empty) empty.hidden = shown !== 0;
    });
  }

  var calc = document.querySelector("[data-calculator]");
  if (calc) {
    var step1 = calc.querySelector("[data-step='1']");
    var step2 = calc.querySelector("[data-step='2']");
    var results = calc.querySelector("[data-results]");
    function money(n) {
      return n.toLocaleString("en-US", { style: "currency", currency: "USD" });
    }
    function compute() {
      var price = parseFloat(calc.querySelector("[name='price']").value);
      var rate = parseFloat(calc.querySelector("[name='ir']").value);
      var years = parseFloat(calc.querySelector("[name='term']").value);
      var down = parseFloat(calc.querySelector("[name='dp']").value || "0");
      if (!(price > 0) || !(rate >= 0) || !(years > 0) || down < 0 || down >= price) return null;
      var principal = price - down;
      var n = years * 12;
      var r = rate / 100 / 12;
      var pmt = r === 0 ? principal / n : (principal * r) / (1 - Math.pow(1 + r, -n));
      return { principal: principal, payments: n, pmt: pmt };
    }
    function show(which) {
      step1.hidden = which !== 1;
      step2.hidden = which !== 2;
      results.hidden = which !== 3;
    }
    calc.querySelector("[data-next]").addEventListener("click", function () {
      var fields = ["price", "ir", "term"];
      for (var i = 0; i < fields.length; i++) {
        var input = calc.querySelector("[name='" + fields[i] + "']");
        if (!input.checkValidity()) {
          input.reportValidity();
          return;
        }
      }
      show(2);
    });
    calc.querySelector("[data-prev]").addEventListener("click", function () { show(1); });
    calc.querySelector("[data-restart]").addEventListener("click", function () {
      calc.reset();
      show(1);
    });
    calc.addEventListener("submit", function () {
      var out = compute();
      if (!out) return;
      calc.querySelector("[name='principle']").value = money(out.principal);
      calc.querySelector("[name='payments']").value = String(Math.round(out.payments));
      calc.querySelector("[name='pmt']").value = money(out.pmt);
      results.hidden = false;
    }, true);
  }

  var addr = new URLSearchParams(window.location.search).get("propertyAddress");
  var addrField = document.querySelector("[data-address-field]");
  var addrText = document.querySelector("[data-address-text]");
  if (addr && addrField && !addrField.value) addrField.value = addr;
  if (addr && addrText) addrText.textContent = addr;
})();
