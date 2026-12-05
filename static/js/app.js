// app.js - small bits of JavaScript used on every page.
// The site still works without JavaScript; this only makes it nicer.

// 1. Draw the Lucide icons (<i data-lucide="name"> -> <svg>)
if (window.lucide) {
  lucide.createIcons();
}

// 2. Toasts (flash messages): close button + fade out after 6 seconds
document.querySelectorAll(".toast").forEach(function (toast) {
  function hide() {
    toast.classList.add("hide");
    setTimeout(function () { toast.remove(); }, 300);
  }
  toast.querySelector(".toast-close").addEventListener("click", hide);
  setTimeout(hide, 6000);
});

// 3. Glass confirmation modal.
//    Any <form data-confirm="question"> asks first, in the modal.
(function () {
  const modal = document.getElementById("confirm-modal");
  if (!modal) return;
  const text = document.getElementById("confirm-text");
  const okButton = modal.querySelector("[data-modal-ok]");
  const cancelButton = modal.querySelector("[data-modal-cancel]");
  let pendingForm = null;
  let lastFocused = null;

  function open(form) {
    pendingForm = form;
    lastFocused = document.activeElement;
    text.textContent = form.dataset.confirm;
    modal.hidden = false;
    okButton.focus();
  }
  function close() {
    modal.hidden = true;
    pendingForm = null;
    if (lastFocused) lastFocused.focus();
  }

  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (form.dataset.confirmed === "yes") return;  // already confirmed
      event.preventDefault();
      open(form);
    });
  });

  okButton.addEventListener("click", function () {
    if (!pendingForm) return;
    const form = pendingForm;
    form.dataset.confirmed = "yes";
    okButton.disabled = true;  // stop double clicks
    form.submit();
  });
  cancelButton.addEventListener("click", close);
  modal.addEventListener("click", function (event) {
    if (event.target === modal) close();  // click outside the box
  });
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && !modal.hidden) close();
  });
})();
