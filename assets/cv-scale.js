(function () {
  const CV_W = 612;
  const desktopMq = window.matchMedia("(min-width: 768px)");

  function scaleSlots() {
    document.querySelectorAll(".cv-page-slot").forEach(function (slot) {
      var inner = slot.querySelector(".cv-page-inner");
      if (!inner) return;

      if (!desktopMq.matches) {
        inner.style.removeProperty("transform");
        inner.style.removeProperty("transform-origin");
        slot.style.removeProperty("--cv-scale");
        return;
      }

      var w = slot.getBoundingClientRect().width;
      if (!w) return;
      var scale = w / CV_W;
      slot.style.setProperty("--cv-scale", String(scale));
      inner.style.transform = "scale(" + scale + ")";
      inner.style.transformOrigin = "top left";
    });
  }

  if (typeof ResizeObserver !== "undefined") {
    var ro = new ResizeObserver(scaleSlots);
    document.querySelectorAll(".cv-page-slot").forEach(function (el) {
      ro.observe(el);
    });
  }

  desktopMq.addEventListener("change", scaleSlots);
  if (document.fonts && document.fonts.ready) {
    document.fonts.ready.then(scaleSlots);
  }
  scaleSlots();
  window.addEventListener("load", scaleSlots);
})();