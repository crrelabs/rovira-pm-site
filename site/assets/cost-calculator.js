(function () {
  var PACKAGES = {
    economy: {
      name: "Economy",
      monthlyBase: 69,
      monthlyPct: 0.049,
      leaseShare: 1,
      renewalFee: 200,
      evictionFee: 199,
      inspectionFee: 150,
      inspectionsIncluded: 0
    },
    full: {
      name: "Full Service",
      monthlyBase: 69,
      monthlyPct: 0.069,
      leaseShare: 0.75,
      renewalFee: 100,
      evictionFee: 99,
      inspectionFee: 0,
      inspectionsIncluded: 1
    },
    premium: {
      name: "Premium",
      monthlyBase: 69,
      monthlyPct: 0.089,
      leaseShare: 0.5,
      renewalFee: 0,
      evictionFee: 0,
      inspectionFee: 0,
      inspectionsIncluded: 2
    }
  };

  function money(value) {
    return value.toLocaleString("en-US", { style: "currency", currency: "USD" });
  }

  function numberValue(form, name, fallback) {
    var field = form.querySelector("[name='" + name + "']");
    var value = field ? parseFloat(field.value) : NaN;
    return isFinite(value) ? value : fallback;
  }

  function setText(id, text) {
    var node = document.getElementById(id);
    if (node) node.textContent = text;
  }

  function calculate(form) {
    var rent = Math.max(0, numberValue(form, "monthlyRent", 0));
    var units = Math.max(1, numberValue(form, "units", 1));
    var vacancyDays = Math.max(0, numberValue(form, "vacancyDays", 0));
    var hours = Math.max(0, numberValue(form, "hoursPerMonth", 0));
    var hourly = Math.max(0, numberValue(form, "hourlyValue", 0));
    var maintenanceSpend = Math.max(0, numberValue(form, "maintenanceSpend", 0));
    var markupPct = Math.max(0, numberValue(form, "maintenanceMarkup", 0));
    var missedRent = Math.max(0, numberValue(form, "missedRent", 0));
    var newLeases = Math.max(0, numberValue(form, "newLeases", 0));
    var renewals = Math.max(0, numberValue(form, "renewals", 0));
    var inspections = Math.max(0, numberValue(form, "inspections", 0));
    var packageKey = (form.querySelector("[name='package']") || {}).value || "full";
    var plan = PACKAGES[packageKey] || PACKAGES.full;

    var annualRent = rent * 12 * units;
    var vacancyCost = annualRent * (vacancyDays / 365);
    var timeCost = hours * 12 * hourly;
    var markupCost = maintenanceSpend * (markupPct / 100);
    var missedCost = missedRent * 12 * units;
    var selfTotal = vacancyCost + timeCost + markupCost + missedCost;

    var monthlyFeePerUnit = plan.monthlyBase + plan.monthlyPct * rent;
    var annualManagement = monthlyFeePerUnit * 12 * units;
    var leasingFees = newLeases * plan.leaseShare * rent;
    var renewalFees = renewals * plan.renewalFee;
    var inspectionFees = Math.max(0, inspections - plan.inspectionsIncluded * units) * plan.inspectionFee;
    var roviraTotal = annualManagement + leasingFees + renewalFees + inspectionFees;

    setText("calc-self-vacancy", money(vacancyCost));
    setText("calc-self-time", money(timeCost));
    setText("calc-self-markup", money(markupCost));
    setText("calc-self-missed", money(missedCost));
    setText("calc-self-total", money(selfTotal));
    setText("calc-rpm-monthly", money(monthlyFeePerUnit) + " per unit");
    setText("calc-rpm-management", money(annualManagement));
    setText("calc-rpm-leasing", money(leasingFees));
    setText("calc-rpm-renewal", money(renewalFees));
    setText("calc-rpm-inspection", money(inspectionFees));
    setText("calc-rpm-total", money(roviraTotal));
    setText("calc-package-name", plan.name);
    setText(
      "calc-summary",
      "These figures are estimates only. Self-managing cost uses the vacancy, time, and optional amounts you entered. Rovira Property Management cost uses the " +
        plan.name +
        " fees published on this pricing page: $" +
        plan.monthlyBase +
        " + " +
        (plan.monthlyPct * 100).toFixed(1) +
        "% of monthly rent, plus the leasing, renewal, and inspection fees listed for that package."
    );
  }

  function bind() {
    var form = document.getElementById("cost-calculator-form");
    if (!form) return;
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      calculate(form);
    });
    form.addEventListener("input", function () {
      calculate(form);
    });
    form.addEventListener("change", function () {
      calculate(form);
    });
    calculate(form);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bind);
  } else {
    bind();
  }
})();
