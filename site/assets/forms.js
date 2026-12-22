
(function () {
  document.querySelectorAll("form[data-rovira-form]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      var trap = form.querySelector("[name='middle_name'], [name='company_website']");
      if (trap && trap.value) return;
      var address = form.querySelector("[name='propertyAddress']");
      if (address && !form.querySelector("[name='contactEmail'], [name='email']")) {
        var next = form.getAttribute("data-next") || "";
        window.location.href = next + (next.indexOf("?") >= 0 ? "&" : "?") + "propertyAddress=" + encodeURIComponent(address.value);
        return;
      }
      var endpoint = window.FORM_ENDPOINT || "";
      var note = form.querySelector(".form-status");
      if (!endpoint || /example\.com|placeholder/i.test(endpoint)) {
        if (!note) {
          note = document.createElement("p");
          note.className = "form-status";
          form.appendChild(note);
        }
        note.textContent = "This form is not connected yet. It will post to FORM_ENDPOINT once that placeholder is replaced. Nothing was sent.";
        return;
      }
      fetch(endpoint, { method: "POST", body: new FormData(form) }).catch(function () {});
    });
  });
})();
