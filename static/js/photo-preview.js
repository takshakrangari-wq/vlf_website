// Shows a preview of the chosen photo before uploading.
// (The server checks the file again; this is just for convenience.)
(function () {
  const input = document.getElementById("photo");
  if (!input) return;
  const preview = document.getElementById("photo-preview");
  const prompt = document.getElementById("photo-prompt");
  const clientError = document.getElementById("photo-client-error");
  const MAX_BYTES = 5 * 1024 * 1024;
  const ALLOWED = ["image/jpeg", "image/png", "image/webp"];

  function reset() { preview.hidden = true; prompt.hidden = false; }

  input.addEventListener("change", function () {
    const file = input.files[0];
    clientError.hidden = true;
    if (!file) { reset(); return; }

    let problem = "";
    if (!ALLOWED.includes(file.type)) problem = "Please choose a JPG, PNG or WEBP image.";
    else if (file.size > MAX_BYTES) problem = "That photo is bigger than 5 MB. Please choose a smaller one.";

    if (problem) {
      clientError.textContent = problem;
      clientError.hidden = false;
      input.value = "";  // clear the bad file
      reset();
      return;
    }
    preview.src = URL.createObjectURL(file);
    preview.hidden = false;
    prompt.hidden = true;
  });
})();
