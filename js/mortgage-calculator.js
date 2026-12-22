function checkForZero(field) {
  if (!field.value) field.value = "0";
}

function calculatePayment(form) {
  var price = parseFloat(form.price.value) || 0;
  var rate = parseFloat(form.ir.value) || 0;
  var years = parseFloat(form.term.value) || 0;
  var down = parseFloat(form.dp.value) || 0;
  var principal = Math.max(price - down, 0);
  var payments = Math.round(years * 12);
  var monthlyRate = rate / 100 / 12;
  var payment = 0;
  if (payments > 0 && monthlyRate > 0) {
    payment = principal * monthlyRate * Math.pow(1 + monthlyRate, payments) / (Math.pow(1 + monthlyRate, payments) - 1);
  } else if (payments > 0) {
    payment = principal / payments;
  }
  if (form.principle) form.principle.value = principal.toFixed(2);
  if (form.payments) form.payments.value = String(payments);
  if (form.pmt) form.pmt.value = payment.toFixed(2);
  return payment;
}

function cmdCalc_Click(form) {
  calculatePayment(form);
  var results = document.querySelector(".calc-results");
  if (results) results.scrollIntoView({ behavior: "smooth", block: "start" });
}
