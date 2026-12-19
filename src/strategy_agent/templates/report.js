(() => {
  let unsaved = false;

  document.addEventListener("input", () => { unsaved = true; });
  window.addEventListener("beforeunload", (event) => { if (unsaved) event.preventDefault(); });

  // Comments live in the page, so saving a copy of the page keeps them.
  document.getElementById("save").addEventListener("click", () => {
    const html = "<!doctype html>\n" + document.documentElement.outerHTML;
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([html], { type: "text/html" }));
    link.download = "strategy-with-comments.html";
    link.click();
    unsaved = false;
  });

  // Evidence links can point into a closed section.
  document.addEventListener("click", (event) => {
    const link = event.target.closest('a[href^="#"]');
    const target = link && document.getElementById(link.hash.slice(1));
    const section = target && target.closest("details");
    if (section) section.open = true;
  });

  window.addEventListener("beforeprint", () => {
    document.querySelectorAll("details").forEach((section) => { section.open = true; });
  });
})();
