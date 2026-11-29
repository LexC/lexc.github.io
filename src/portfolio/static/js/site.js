/* Progressive enhancement: sticky navigation and keyboard-friendly mobile menu. */
(() => {
  const menu = document.querySelector(".site-nav");
  const toggle = document.querySelector(".mobile-toggle");
  const links = [...document.querySelectorAll(".site-nav a")];
  if (!menu || !toggle) return;

  function closeMenu(returnFocus = false) {
    menu.classList.remove("is-open");
    toggle.setAttribute("aria-expanded", "false");
    if (returnFocus) toggle.focus();
  }

  function initMobileMenu() {
    toggle.addEventListener("click", () => {
      const opened = menu.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", String(opened));
    });

    links.forEach((link) => link.addEventListener("click", () => closeMenu()));
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && menu.classList.contains("is-open")) closeMenu(true);
    });
    window.matchMedia("(max-width: 720px)").addEventListener("change", () => closeMenu());
    document.documentElement.classList.add("nav-enhanced");
  }

  function initSectionNavigation() {
    if ("IntersectionObserver" in window) {
      const sections = links
        .map((link) => document.querySelector(link.getAttribute("href")))
        .filter(Boolean);
      const visible = new Set();
      const observer = new IntersectionObserver(
        (entries) => {
          for (const entry of entries) {
            if (entry.isIntersecting) visible.add(entry.target);
            else visible.delete(entry.target);
          }
          const section = sections.find((section) => visible.has(section));
          if (!section) return;
          links.forEach((link) => link.removeAttribute("aria-current"));
          links.find((link) => link.hash === "#" + section.id)?.setAttribute("aria-current", "location");
        },
        { rootMargin: "-90px 0px -65% 0px", threshold: 0 }
      );
      sections.forEach((section) => observer.observe(section));
    }
  }
  initMobileMenu();
  initSectionNavigation();
})();

/* Open project images and full research figures in one modal. */
(() => {
  const preview = document.getElementById("image-preview");
  if (!preview?.showModal) return;

  const image = preview.querySelector("img");
  let previousScrollY = 0;

  document.querySelectorAll("[data-image-preview]").forEach((trigger) => {
    trigger.setAttribute("aria-haspopup", "dialog");
    trigger.addEventListener("click", (event) => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || preview.open) return;

      event.preventDefault();
      const thumbnail = trigger.querySelector("img");
      image.alt = thumbnail.alt;
      image.src = trigger.href ?? thumbnail.src;
      previousScrollY = window.scrollY;
      preview.showModal();
    });
  });

  preview.addEventListener("click", (event) => {
    if (event.target !== image) preview.close();
  });

  window.addEventListener("scroll", () => {
    if (!preview.open) return;
    if (window.scrollY > previousScrollY) preview.close();
    previousScrollY = window.scrollY;
  }, { passive: true });

  preview.addEventListener("wheel", (event) => {
    if (event.deltaY > 0 && !event.ctrlKey) preview.close();
  }, { passive: true });
})();


/* Open the GOTO case study using the project's existing access badge. */
(() => {
  const dialog = document.getElementById("goto-details");
  const trigger = document.querySelector(".project-access-trigger[aria-controls='goto-details']");
  if (!dialog?.showModal || !trigger) return;

  const closeButton = dialog.querySelector(".goto-close");
  const scrollArea = dialog.querySelector(".goto-scroll");
  let backdropPressed = false;

  trigger.addEventListener("click", () => {
    backdropPressed = false;
    // Stop any smooth page scroll already in progress when the dialog opens.
    window.scrollTo({ left: window.scrollX, top: window.scrollY, behavior: "instant" });
    dialog.showModal();
    scrollArea.scrollTop = 0;
  });

  function isBackdrop(event) {
    if (event.target !== dialog) return false;
    const { left, right, top, bottom } = dialog.getBoundingClientRect();
    return event.clientX < left || event.clientX >= right ||
      event.clientY < top || event.clientY >= bottom;
  }

  dialog.addEventListener("pointerdown", (event) => {
    backdropPressed = isBackdrop(event);
  });

  dialog.addEventListener("click", (event) => {
    if (backdropPressed && isBackdrop(event)) dialog.close();
    backdropPressed = false;
  });

  dialog.addEventListener("keydown", (event) => {
    if (event.key !== "Tab") return;
    const last = event.shiftKey ? closeButton : scrollArea;
    if (document.activeElement !== last) return;
    event.preventDefault();
    (event.shiftKey ? scrollArea : closeButton).focus({ preventScroll: true });
  });

  dialog.addEventListener("close", () => {
    if (!dialog.open) trigger.focus({ preventScroll: true });
  });
})();

/* Use the tallest publication's copy to size matching 5:4 figure areas. */
(() => {
  if (!("ResizeObserver" in window)) return;
  const compact = window.matchMedia("(max-width: 1000px)");

  document.querySelectorAll(".publication-list").forEach((list) => {
    const cards = [...list.querySelectorAll(".publication-card")];
    const contents = cards.map((card) => card.querySelector(".publication-content"));
    if (!cards.length || contents.some((content) => !content)) return;
    let signature = "";
    let pending = false;

    function dimensions() {
      return cards.map((card, index) =>
        `${card.clientWidth}:${contents[index].getBoundingClientRect().height}`
      ).join(";");
    }

    function reset() {
      list.classList.remove("publication-list-dynamic");
      list.style.removeProperty("--publication-image-width");
      cards.forEach((card) => card.classList.remove("publication-card-dynamic"));
    }

    function layout() {
      pending = false;
      if (dimensions() === signature) return;
      reset();

      if (!compact.matches) {
        const available = Math.min(...cards.map((card) => card.clientWidth));
        const minimumTextWidth = 16 * parseFloat(getComputedStyle(document.documentElement).fontSize);
        let imageWidth = 0;
        let fitted = false;
        cards.forEach((card) => card.classList.add("publication-card-dynamic"));

        // Start with the widest text column and converge as its lines wrap.
        for (let attempt = 0; attempt < 24; attempt++) {
          list.style.setProperty("--publication-image-width", `${imageWidth}px`);
          const tallestHeight = Math.max(...contents.map((content) => content.getBoundingClientRect().height));
          const requiredWidth = tallestHeight * 5 / 4;
          if (requiredWidth > available - minimumTextWidth) break;
          if (Math.abs(requiredWidth - imageWidth) < .5) {
            list.style.setProperty("--publication-image-width", `${requiredWidth}px`);
            list.classList.add("publication-list-dynamic");
            fitted = true;
            break;
          }
          imageWidth = requiredWidth;
        }

        // Stack when a 5:4 figure would leave too little room for readable copy.
        if (!fitted) {
          reset();
        }
      }
      signature = dimensions();
    }

    function schedule() {
      if (pending) return;
      pending = true;
      requestAnimationFrame(layout);
    }

    const observer = new ResizeObserver(schedule);
    cards.forEach((card) => observer.observe(card));
    compact.addEventListener("change", () => {
      signature = "";
      schedule();
    });
    document.fonts?.ready.then(() => {
      signature = "";
      schedule();
    });
    layout();
  });
})();
