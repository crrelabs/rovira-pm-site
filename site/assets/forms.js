(function () {
  var STATES = [
    ["AL", "Alabama"], ["AK", "Alaska"], ["AZ", "Arizona"], ["AR", "Arkansas"], ["CA", "California"],
    ["CO", "Colorado"], ["CT", "Connecticut"], ["DE", "Delaware"], ["DC", "District of Columbia"],
    ["FL", "Florida"], ["GA", "Georgia"], ["HI", "Hawaii"], ["ID", "Idaho"], ["IL", "Illinois"],
    ["IN", "Indiana"], ["IA", "Iowa"], ["KS", "Kansas"], ["KY", "Kentucky"], ["LA", "Louisiana"],
    ["ME", "Maine"], ["MD", "Maryland"], ["MA", "Massachusetts"], ["MI", "Michigan"], ["MN", "Minnesota"],
    ["MS", "Mississippi"], ["MO", "Missouri"], ["MT", "Montana"], ["NE", "Nebraska"], ["NV", "Nevada"],
    ["NH", "New Hampshire"], ["NJ", "New Jersey"], ["NM", "New Mexico"], ["NY", "New York"],
    ["NC", "North Carolina"], ["ND", "North Dakota"], ["OH", "Ohio"], ["OK", "Oklahoma"], ["OR", "Oregon"],
    ["PA", "Pennsylvania"], ["RI", "Rhode Island"], ["SC", "South Carolina"], ["SD", "South Dakota"],
    ["TN", "Tennessee"], ["TX", "Texas"], ["UT", "Utah"], ["VT", "Vermont"], ["VA", "Virginia"],
    ["WA", "Washington"], ["WV", "West Virginia"], ["WI", "Wisconsin"], ["WY", "Wyoming"]
  ];

  function siteRoot() {
    var script = document.querySelector('script[src$="assets/forms.js"]');
    if (!script) return "";
    return script.getAttribute("src").replace(/assets\/forms\.js$/, "");
  }

  function formName(form) {
    if (form.getAttribute("data-form-name")) return form.getAttribute("data-form-name");
    var id = form.id || "";
    if (id === "form__services") return "Owner Inquiry";
    if (id === "form__contact") {
      return /\/owners\/?$/.test(window.location.pathname) ? "Owners Contact" : "Renter Contact";
    }
    if (id === "form__vendor") return "Vendor Contact";
    if (id === "form__agent-referral") return "Agent Referral";
    if (form.closest(".calc-form") || (form.getAttribute("data-name") === "mortgage-calculator")) return "Mortgage Calculator";
    if (form.getAttribute("data-analysis-step") || form.classList.contains("analysis-step-1") || form.classList.contains("analysis-step-2")) {
      return "Free Rental Analysis";
    }
    if (form.querySelector("[name='q']") && !form.querySelector("[name='email'], [name='contactEmail']")) return "Blog Search";
    return "Website Form";
  }

  function formSubject(form) {
    return "Rovira PM Website Inquiry - " + formName(form);
  }

  function track(eventName, params) {
    if (typeof window.gtag === "function") {
      window.gtag("event", eventName, params);
    }
  }

  function linkText(link) {
    return (link.textContent || "").replace(/\s+/g, " ").trim();
  }

  function linkLocation(link) {
    if (link.closest("header, .launch-menu")) return "header";
    if (link.closest("footer")) return "footer";
    if (link.closest("nav")) return "nav";
    return "body";
  }

  /* CRM (Zapier email parsers): Carlos stays the primary FormSubmit recipient;
     the matching parser address is added as a CC for mapped lead forms. */
  var ZAPIER_CC = {
    "Free Rental Analysis": "rovirafreeanalysis@robot.zapier.com",
    "Owner Inquiry": "roviracontactlead@robot.zapier.com",
    "Owners Contact": "roviracontactlead@robot.zapier.com",
    "Vendor Contact": "roviravendor@robot.zapier.com"
  };

  function zapierCc(form) {
    var name = formName(form);
    /* The Orlando /owners/ "Have a Question?" form is labelled Renter Inquiry but is the owners-page contact form. */
    if (/\/owners\/?$/.test(window.location.pathname) && form.id === "form__contact") {
      return ZAPIER_CC["Owners Contact"];
    }
    /* If a form offers an "Interested in Property Management" choice, only CC owner leads that picked it. */
    var interest = form.querySelectorAll("[name='inquiry-type'], [name='interest'], [name='interested-in']");
    var hasPmOption = false;
    var pickedPm = false;
    for (var i = 0; i < interest.length; i++) {
      var field = interest[i];
      var options = field.tagName === "SELECT" ? field.options : [field];
      for (var j = 0; j < options.length; j++) {
        if (/interested in property management/i.test(options[j].value || options[j].text || "")) {
          hasPmOption = true;
          var chosen = field.tagName === "SELECT" ? options[j].selected : options[j].checked;
          if (chosen) pickedPm = true;
        }
      }
    }
    if (hasPmOption && name !== "Vendor Contact" && name !== "Free Rental Analysis") {
      return pickedPm ? ZAPIER_CC["Owner Inquiry"] : "";
    }
    return ZAPIER_CC[name] || "";
  }

  function replyTo(form) {
    var field = form.querySelector("[name='email'], [name='contactEmail'], [name='client-email']");
    return field && field.value ? field.value.trim() : "";
  }

  function setStatus(form, kind, text) {
    var note = form.querySelector(".form-status");
    if (!note) {
      note = document.createElement("p");
      note.className = "form-status";
      note.setAttribute("role", "status");
      form.appendChild(note);
    }
    note.className = "form-status form-status--" + kind;
    note.textContent = text;
  }

  function honeyFilled(form) {
    var traps = form.querySelectorAll("[name='_honey'], [name='middle_name'], [name='company_website']");
    for (var i = 0; i < traps.length; i++) {
      if (traps[i].value) return true;
    }
    return false;
  }

  function payload(form) {
    var data = {};
    var fields = form.querySelectorAll("input, select, textarea");
    for (var i = 0; i < fields.length; i++) {
      var field = fields[i];
      if (!field.name || field.disabled) continue;
      if (field.type === "checkbox" || field.type === "radio") {
        if (!field.checked) continue;
      }
      if (field.name === "g-recaptcha-response" || field.name === "middle_name" || field.name === "_form_loaded_at") continue;
      if (Object.prototype.hasOwnProperty.call(data, field.name)) {
        data[field.name] = data[field.name] + ", " + field.value;
      } else {
        data[field.name] = field.value;
      }
    }
    data._honey = "";
    data._subject = formSubject(form);
    data._template = "basic";
    var cc = zapierCc(form);
    if (cc) data._cc = cc;
    var email = replyTo(form);
    if (email) data._replyto = email;
    data.page = window.location.href;
    /* FormSubmit ties activation to the page URL it sees; always report the one activated URL so no page asks for activation again. The real page stays in "page". */
    data._url = "https://crrelabs.github.io/rovira-pm-site/contact/";
    return data;
  }

  function submitForm(form) {
    var endpoint = window.FORM_ENDPOINT || "";
    var button = form.querySelector("[type='submit']");
    var name = formName(form);
    var subject = formSubject(form);
    if (button) button.disabled = true;
    setStatus(form, "loading", "Sending your message...");
    return fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify(payload(form))
    }).then(function (response) {
      return response.json().catch(function () { return {}; }).then(function (body) {
        if (!response.ok || body.success === "false" || body.success === false) {
          throw new Error(body.message || "The form could not be sent.");
        }
        return body;
      });
    }).then(function () {
      track("generate_lead", {
        lead_source: "form_submit",
        form_name: name,
        form_subject: subject,
        page_path: window.location.pathname
      });
      setStatus(form, "success", "Thank you. Your message was sent.");
      form.reset();
      var success = form.getAttribute("data-success");
      if (success) window.location.href = success;
    }).catch(function () {
      setStatus(form, "error", "Sorry, your message could not be sent. Please try again or call (786) 758-3100.");
    }).then(function () {
      if (button) button.disabled = false;
    });
  }

  function bindLeadForm(form) {
    if (form.getAttribute("data-bound") === "1") return;
    form.setAttribute("data-bound", "1");
    if (!form.getAttribute("data-form-name")) {
      form.setAttribute("data-form-name", formName(form));
    }
    if (!form.querySelector("[name='_honey']")) {
      var honey = document.createElement("input");
      honey.type = "text";
      honey.name = "_honey";
      honey.tabIndex = -1;
      honey.autocomplete = "off";
      honey.setAttribute("aria-hidden", "true");
      honey.className = "form-honey";
      form.appendChild(honey);
    }
    form.addEventListener("submit", function (event) {
      if (form.querySelector("[name='q']") && !form.querySelector("[name='email'], [name='contactEmail']")) return;
      event.preventDefault();
      if (honeyFilled(form)) return;
      if (form.getAttribute("data-analysis-step") === "1") {
        var address = form.querySelector("[name='propertyAddress']");
        var next = siteRoot() + "services-step-2/?propertyAddress=" + encodeURIComponent(address.value.trim());
        window.location.href = next;
        return;
      }
      if (form.classList.contains("analysis-compact") && form.getAttribute("data-revealed") !== "1") {
        revealCompactAnalysis(form, true);
        return;
      }
      if (form.closest(".calc-form") && typeof window.cmdCalc_Click === "function") {
        window.cmdCalc_Click(form);
      }
      submitForm(form);
    });
  }

  function optionList(values) {
    return values.map(function (value) {
      return '<option value="' + value + '">' + value + "</option>";
    }).join("");
  }

  function revealCompactAnalysis(form, focusName) {
    var contact = form.querySelector(".home-analysis__contact");
    var address = form.querySelector("[name='propertyAddress']");
    if (!address || !address.value.trim()) {
      if (address) address.focus();
      return;
    }
    form.setAttribute("data-revealed", "1");
    if (contact) {
      contact.hidden = false;
      contact.querySelectorAll("input").forEach(function (field) {
        field.required = true;
      });
    }
    if (focusName) {
      var name = form.querySelector("[name='contactName']");
      if (name) name.focus();
    }
  }

  function bindCompactAnalysis() {
    document.querySelectorAll("form.analysis-compact").forEach(function (form) {
      var contact = form.querySelector(".home-analysis__contact");
      var address = form.querySelector("[name='propertyAddress']");
      if (contact) {
        contact.hidden = true;
        contact.querySelectorAll("input").forEach(function (field) {
          field.required = false;
        });
      }
      if (!address) return;
      address.addEventListener("input", function () {
        if (address.value.trim().length >= 5) revealCompactAnalysis(form, false);
      });
    });
  }

  function injectStepOne() {
    document.querySelectorAll(".amp__form[data-step='1']").forEach(function (slot) {
      if (slot.querySelector("form")) return;
      var placeholder = slot.getAttribute("data-placeholder") || "Enter Your Rental Property Address For A Free Rental Analysis*";
      slot.innerHTML =
        '<form class="analysis-step-1" data-rovira-form="1" data-analysis-step="1" data-form-name="Free Rental Analysis" method="get">' +
        '<label class="visually-hidden" for="analysis-address">Property Address</label>' +
        '<input id="analysis-address" name="propertyAddress" required placeholder="' + placeholder.replace(/"/g, "&quot;") + '">' +
        '<button class="btn" type="submit">Free Rental Analysis</button>' +
        "</form>";
    });
  }

  function injectStepTwo() {
    var slot = document.querySelector(".amp-step-2__form [data-step='2'], .amp-step-2__form");
    if (!slot || slot.querySelector("form")) return;
    var address = new URLSearchParams(window.location.search).get("propertyAddress") || "";
    var label = document.querySelector(".ion-amp-lead-address");
    if (label && address) label.textContent = address;
    var beds = [];
    for (var b = 1; b <= 10; b++) beds.push(String(b));
    var baths = [];
    for (var h = 2; h <= 20; h++) baths.push(String(h / 2));
    var states = STATES.map(function (pair) {
      return '<option value="' + pair[0] + '">' + pair[1] + "</option>";
    }).join("");
    var host = document.querySelector(".amp-step-2__form");
    if (!host) return;
    host.innerHTML =
      '<form class="ion-form analysis-step-2" data-rovira-form="1" data-form-name="Free Rental Analysis" data-success="' + siteRoot() + 'amp-success/" method="post">' +
      "<h3>Property Information</h3>" +
      '<div class="ion-form-group"><label for="analysis-propertyAddress">Property Address *</label><input class="ion-form-control" id="analysis-propertyAddress" name="propertyAddress" required value="' + address.replace(/"/g, "&quot;") + '"></div>' +
      '<div class="ion-form-group"><label for="analysis-beds">Beds *</label><select class="ion-form-control" id="analysis-beds" name="beds" required><option value="">Select</option>' + optionList(beds) + "</select></div>" +
      '<div class="ion-form-group"><label for="analysis-baths">Baths *</label><select class="ion-form-control" id="analysis-baths" name="baths" required><option value="">Select</option>' + optionList(baths) + "</select></div>" +
      '<div class="ion-form-group"><label for="analysis-propertyType">Property Type *</label><select class="ion-form-control" id="analysis-propertyType" name="propertyType" required><option value="">Select</option><option value="Single Family">Single Family Home</option><option value="Multi-Family">Multi-Family</option></select></div>' +
      '<div class="ion-form-group"><label for="analysis-area">Square Feet *</label><input class="ion-form-control" id="analysis-area" name="area" required></div>' +
      "<h3>Contact Information</h3>" +
      '<div class="ion-form-group"><label for="analysis-contactName">Name *</label><input class="ion-form-control" id="analysis-contactName" name="contactName" required></div>' +
      '<div class="ion-form-group"><label for="analysis-contactEmail">Email *</label><input class="ion-form-control" id="analysis-contactEmail" name="contactEmail" type="email" required></div>' +
      '<div class="ion-form-group"><label for="analysis-contactPhone">Phone *</label><input class="ion-form-control" id="analysis-contactPhone" name="contactPhone" type="tel" required></div>' +
      '<div class="ion-form-group"><label for="analysis-comments">Comments</label><textarea class="ion-form-control" id="analysis-comments" name="comments"></textarea></div>' +
      "<h3>Mailing Address</h3>" +
      '<div class="ion-form-group"><label for="analysis-contactAddress">Address *</label><input class="ion-form-control" id="analysis-contactAddress" name="contactAddress" required></div>' +
      '<div class="ion-form-group"><label for="analysis-contactAddress2">Unit/Suite/Apt #</label><input class="ion-form-control" id="analysis-contactAddress2" name="contactAddress2"></div>' +
      '<div class="ion-form-group"><label for="analysis-contactCity">City *</label><input class="ion-form-control" id="analysis-contactCity" name="contactCity" required></div>' +
      '<div class="ion-form-group"><label for="analysis-contactStateID">State *</label><select class="ion-form-control" id="analysis-contactStateID" name="contactStateID" required><option value="">State*</option>' + states + "</select></div>" +
      '<div class="ion-form-group"><label for="analysis-contactPostalCode">Zip Code *</label><input class="ion-form-control" id="analysis-contactPostalCode" name="contactPostalCode" required></div>' +
      '<button class="btn" type="submit">Submit</button>' +
      "</form>";
  }

  function bindSearch() {
    document.querySelectorAll("form").forEach(function (form) {
      var query = form.querySelector("[name='q']");
      if (!query || form.querySelector("[name='email']")) return;
      form.removeAttribute("data-rovira-form");
      form.setAttribute("data-form-name", "Blog Search");
      form.addEventListener("submit", function (event) {
        event.preventDefault();
        var needle = query.value.trim().toLowerCase();
        document.querySelectorAll("article.blog-post").forEach(function (post) {
          var text = post.textContent.toLowerCase();
          post.style.display = !needle || text.indexOf(needle) !== -1 ? "" : "none";
        });
      });
    });
  }

  function leadCtaType(href) {
    var lower = href.toLowerCase();
    if (lower.indexOf("sms:") === 0) return "sms";
    if (lower.indexOf("calendly.com") !== -1) return "scheduling";
    if (lower.indexOf("managebuilding.com") !== -1 && lower.indexOf("rental-application") !== -1) return "";
    if (lower.indexOf("managebuilding.com/manager/") !== -1) return "owner_portal";
    if (lower.indexOf("managebuilding.com/resident/") !== -1) return "resident_portal";
    if (lower.indexOf("rentengine.io") !== -1) return "rentengine";
    return "";
  }

  function bindLeadClicks() {
    document.addEventListener("click", function (event) {
      var link = event.target && event.target.closest ? event.target.closest("a[href]") : null;
      if (!link) return;
      var href = link.getAttribute("href") || "";
      if (!href) return;
      var text = linkText(link);
      var path = window.location.pathname;
      if (/^tel:/i.test(href)) {
        track("click_to_call", {
          lead_source: "phone_call",
          phone_number: href.replace(/^tel:/i, ""),
          link_text: text,
          link_location: linkLocation(link),
          page_path: path
        });
        return;
      }
      if (/^mailto:/i.test(href)) {
        track("email_click", {
          lead_source: "email",
          email_address: href.replace(/^mailto:/i, ""),
          link_text: text,
          link_location: linkLocation(link),
          page_path: path
        });
        return;
      }
      if (/managebuilding\.com/i.test(href) && /rental-application/i.test(href)) {
        track("apply_online_click", {
          lead_source: "rental_application",
          link_url: href,
          link_text: text,
          page_path: path
        });
        return;
      }
      var source = leadCtaType(href);
      if (source) {
        track("lead_cta_click", {
          lead_source: source,
          link_url: href,
          link_text: text,
          page_path: path
        });
      }
    });
  }

  injectStepOne();
  injectStepTwo();
  bindSearch();
  bindCompactAnalysis();
  document.querySelectorAll("form[data-rovira-form]").forEach(bindLeadForm);
  bindLeadClicks();
})();
