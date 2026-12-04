/**
 * GSAP UI Animation Layer for AgentHQ
 * Applies gsap-core, gsap-timeline, gsap-plugins (Flip), and gsap-performance patterns.
 */

const gsap = globalThis.gsap;
const Flip = globalThis.Flip;

if (gsap && Flip) {
  gsap.registerPlugin(Flip);
}

let reduceMotion = false;
if (gsap) {
  gsap.defaults({ duration: 0.35, ease: "power2.out" });
  const mm = gsap.matchMedia();
  mm.add("(prefers-reduced-motion: reduce)", () => {
    reduceMotion = true;
    return () => {
      reduceMotion = false;
    };
  });
}

function isReducedMotion() {
  return reduceMotion || Boolean(window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches);
}

const activePulseTweens = new Map();
const prevStageStatuses = new Map();
let emptyStateTimeline = null;
let toastAnimTimer = null;
let tabIndicatorInitialized = false;

export function animateLandingEntrance() {
  if (!gsap || isReducedMotion()) return;

  const sidebarItems = gsap.utils.toArray("#landing-sidebar .landing-nav-btn");
  const heroBlock = document.getElementById("landing-hero-header");
  const composer = document.getElementById("landing-composer-form");
  const actionPills = document.getElementById("landing-action-pills");
  const cards = gsap.utils.toArray("#landing-workspace-cards .workspace-card");
  const drawer = document.getElementById("landing-drawer-panel");

  const tl = gsap.timeline({ defaults: { ease: "power3.out" } });

  if (sidebarItems.length) {
    tl.from(
      sidebarItems,
      { x: -12, autoAlpha: 0, duration: 0.35, stagger: 0.04, clearProps: "transform,opacity,visibility" },
      0
    );
  }
  if (heroBlock) {
    tl.from(
      heroBlock,
      { y: 16, autoAlpha: 0, duration: 0.42, clearProps: "transform,opacity,visibility" },
      0.04
    );
  }
  if (composer) {
    tl.from(
      composer,
      { y: 18, scale: 0.99, autoAlpha: 0, duration: 0.42, clearProps: "transform,opacity,visibility" },
      "<0.08"
    );
  }
  if (actionPills) {
    tl.from(
      actionPills,
      { y: 12, autoAlpha: 0, duration: 0.34, clearProps: "transform,opacity,visibility" },
      "<0.1"
    );
  }
  if (cards.length) {
    tl.from(
      cards,
      { y: 14, autoAlpha: 0, duration: 0.36, stagger: 0.06, clearProps: "transform,opacity,visibility" },
      "<0.08"
    );
  }
  if (drawer) {
    tl.from(
      drawer,
      { y: 12, autoAlpha: 0, duration: 0.36, clearProps: "transform,opacity,visibility" },
      "<0.1"
    );
  }
}

export function animateLandingDrawerItems(container) {
  if (!gsap || isReducedMotion() || !container) return;
  const items = Array.from(container.children);
  if (!items.length) return;
  gsap.from(items, {
    y: 10,
    autoAlpha: 0,
    duration: 0.28,
    stagger: 0.035,
    ease: "power2.out",
    overwrite: "auto",
    clearProps: "transform,opacity,visibility",
  });
}

export function animateConstraintsToggle(wrapEl, show) {
  if (!wrapEl) return;
  if (!gsap || isReducedMotion()) {
    if (show) wrapEl.removeAttribute("hidden");
    else wrapEl.setAttribute("hidden", "");
    return;
  }

  if (show) {
    wrapEl.removeAttribute("hidden");
    gsap.fromTo(
      wrapEl,
      { y: -6, autoAlpha: 0 },
      { y: 0, autoAlpha: 1, duration: 0.22, ease: "power2.out", overwrite: "auto", clearProps: "transform,opacity,visibility" }
    );
  } else {
    gsap.to(wrapEl, {
      y: -4,
      autoAlpha: 0,
      duration: 0.16,
      ease: "power2.in",
      overwrite: "auto",
      onComplete: () => {
        wrapEl.setAttribute("hidden", "");
        gsap.set(wrapEl, { clearProps: "transform,opacity,visibility" });
      },
    });
  }
}

export function animateScreenSwitch(screenName, targetEl) {
  if (!gsap || isReducedMotion() || !targetEl) return;

  gsap.fromTo(
    targetEl,
    { y: 10, autoAlpha: 0 },
    {
      y: 0,
      autoAlpha: 1,
      duration: 0.3,
      ease: "power2.out",
      overwrite: "auto",
      clearProps: "transform,opacity,visibility",
    }
  );

  if (screenName === "workspace") {
    const cards = gsap.utils.toArray(".agent-card");
    if (cards.length) {
      gsap.fromTo(
        cards,
        { y: 10, autoAlpha: 0 },
        {
          y: 0,
          autoAlpha: 1,
          duration: 0.3,
          stagger: 0.05,
          delay: 0.05,
          ease: "power2.out",
          overwrite: "auto",
          clearProps: "transform,opacity,visibility",
        }
      );
    }
  }
}

export function syncStepBadgeAnimation(roleId, badgeEl, status) {
  if (!badgeEl) return;
  const prevStatus = prevStageStatuses.get(roleId);
  prevStageStatuses.set(roleId, status);

  if (!gsap) return;

  if (status === "running") {
    if (!activePulseTweens.has(roleId) && !isReducedMotion()) {
      const tween = gsap.to(badgeEl, {
        scale: 1.09,
        duration: 0.65,
        repeat: -1,
        yoyo: true,
        ease: "sine.inOut",
      });
      activePulseTweens.set(roleId, tween);
    }
    return;
  }

  const existing = activePulseTweens.get(roleId);
  if (existing) {
    existing.kill();
    activePulseTweens.delete(roleId);
    gsap.set(badgeEl, { clearProps: "transform" });
  }

  if (prevStatus === "running" && status === "done" && !isReducedMotion()) {
    gsap.fromTo(
      badgeEl,
      { scale: 0.85 },
      { scale: 1, duration: 0.35, ease: "back.out(2.2)", overwrite: "auto", clearProps: "transform" }
    );
  }
}

export function initTabIndicator() {
  const indicator = document.getElementById("workbench-tab-indicator");
  const activeTab = document.querySelector('.workbench-tab[aria-selected="true"]');
  if (!indicator || !activeTab || !gsap || !Flip) return;

  document.querySelectorAll(".workbench-tab").forEach((btn) => {
    btn.classList.remove("border-primary");
    btn.classList.add("border-transparent");
  });
  indicator.classList.remove("hidden");
  activeTab.appendChild(indicator);
  tabIndicatorInitialized = true;
}

export function animateTabSwitch(activeTabBtn, activePanelEl) {
  const indicator = document.getElementById("workbench-tab-indicator");

  if (tabIndicatorInitialized && indicator && activeTabBtn && Flip) {
    if (isReducedMotion()) {
      activeTabBtn.appendChild(indicator);
    } else {
      const state = Flip.getState(indicator);
      activeTabBtn.appendChild(indicator);
      Flip.from(state, {
        duration: 0.28,
        ease: "power3.out",
      });
    }
  }

  if (gsap && !isReducedMotion() && activePanelEl) {
    gsap.fromTo(
      activePanelEl,
      { y: 8, autoAlpha: 0 },
      {
        y: 0,
        autoAlpha: 1,
        duration: 0.24,
        ease: "power2.out",
        overwrite: "auto",
        clearProps: "transform,opacity,visibility",
      }
    );
  }
}

export function animateViewportSwitch(previewFrame, applyClassesFn) {
  if (!previewFrame) return;
  const isVisible = !previewFrame.classList.contains("hidden");

  if (!Flip || !gsap || isReducedMotion() || !isVisible) {
    applyClassesFn();
    return;
  }

  const state = Flip.getState(previewFrame);
  applyClassesFn();
  Flip.from(state, {
    duration: 0.34,
    ease: "power2.inOut",
    simple: true,
  });
}

export function setPreviewEmptyAnimation(isVisible) {
  if (!gsap || isReducedMotion()) {
    if (emptyStateTimeline) {
      emptyStateTimeline.kill();
      emptyStateTimeline = null;
    }
    return;
  }

  if (!isVisible) {
    if (emptyStateTimeline) {
      emptyStateTimeline.pause(0);
    }
    return;
  }

  if (emptyStateTimeline) {
    emptyStateTimeline.play();
    return;
  }

  const cursor = document.getElementById("empty-preview-cursor");
  const sparks = gsap.utils.toArray("#empty-preview-sparks line");
  if (!cursor && !sparks.length) return;

  emptyStateTimeline = gsap.timeline({ repeat: -1, yoyo: true });
  if (cursor) {
    emptyStateTimeline.to(cursor, {
      x: 4,
      y: -4,
      duration: 1.6,
      ease: "sine.inOut",
    }, 0);
  }
  if (sparks.length) {
    emptyStateTimeline.to(sparks, {
      opacity: 0.45,
      scale: 0.9,
      transformOrigin: "center center",
      duration: 0.9,
      stagger: 0.12,
      ease: "sine.inOut",
    }, 0);
  }
}

export function animateCollabElements(elements) {
  if (!gsap || isReducedMotion() || !elements.length) return;
  gsap.from(elements, {
    y: 12,
    autoAlpha: 0,
    duration: 0.28,
    stagger: 0.05,
    ease: "power2.out",
    overwrite: "auto",
    clearProps: "transform,opacity,visibility",
  });
}

export function animateCodeViewerChange(codeViewerEl) {
  if (!gsap || isReducedMotion() || !codeViewerEl) return;
  gsap.fromTo(
    codeViewerEl,
    { autoAlpha: 0.6, y: 4 },
    {
      autoAlpha: 1,
      y: 0,
      duration: 0.2,
      ease: "power2.out",
      overwrite: "auto",
      clearProps: "transform,opacity,visibility",
    }
  );
}

export function animateReviewDossier(container, overallScore) {
  if (!gsap || isReducedMotion() || !container) return;

  const bars = gsap.utils.toArray(".review-score-bar", container);
  if (bars.length) {
    gsap.fromTo(
      bars,
      { scaleX: 0 },
      {
        scaleX: 1,
        transformOrigin: "left center",
        duration: 0.55,
        stagger: 0.06,
        ease: "power2.out",
        overwrite: "auto",
        clearProps: "transform",
      }
    );
  }

  const scoreEl = document.getElementById("review-overall-score");
  const targetScore = Number(overallScore);
  if (scoreEl && Number.isFinite(targetScore)) {
    const counter = { val: 0 };
    gsap.to(counter, {
      val: targetScore,
      duration: 0.65,
      ease: "power2.out",
      snap: { val: 1 },
      onUpdate: () => {
        scoreEl.textContent = `${counter.val}/100`;
      },
    });
  }
}

export function openModalAnimated(modalEl) {
  if (!modalEl) return;
  const isDialog = typeof modalEl.showModal === "function";
  if (isDialog) {
    if (!modalEl.open) modalEl.showModal();
  } else {
    modalEl.removeAttribute("hidden");
  }
  if (!gsap || isReducedMotion()) return;

  const dialogCard = modalEl.firstElementChild;
  if (dialogCard) {
    gsap.fromTo(
      dialogCard,
      { y: 12, scale: 0.96, autoAlpha: 0 },
      {
        y: 0,
        scale: 1,
        autoAlpha: 1,
        duration: 0.26,
        ease: "back.out(1.4)",
        overwrite: "auto",
        clearProps: "transform,opacity,visibility",
      }
    );
  }
}

export function closeModalAnimated(modalEl) {
  if (!modalEl) return;
  const isDialog = typeof modalEl.close === "function";
  if (isDialog ? !modalEl.open : modalEl.hasAttribute("hidden")) return;

  const finishClose = () => {
    if (isDialog) {
      if (modalEl.open) modalEl.close();
    } else {
      modalEl.setAttribute("hidden", "");
    }
  };

  if (!gsap || isReducedMotion()) {
    finishClose();
    return;
  }

  const dialogCard = modalEl.firstElementChild;
  if (dialogCard) {
    gsap.to(dialogCard, {
      y: 8,
      scale: 0.97,
      autoAlpha: 0,
      duration: 0.16,
      ease: "power2.in",
      overwrite: "auto",
      onComplete: () => {
        finishClose();
        gsap.set(dialogCard, { clearProps: "transform,opacity,visibility" });
      },
    });
  } else {
    finishClose();
  }
}

export function showToastAnimated(toastEl, messageEl, message) {
  if (!toastEl || !messageEl) return;
  messageEl.textContent = message;
  toastEl.classList.remove("hidden");

  if (toastAnimTimer) clearTimeout(toastAnimTimer);

  if (!gsap || isReducedMotion()) {
    toastAnimTimer = setTimeout(() => toastEl.classList.add("hidden"), 2600);
    return;
  }

  gsap.fromTo(
    toastEl,
    { y: 16, scale: 0.96, autoAlpha: 0 },
    {
      y: 0,
      scale: 1,
      autoAlpha: 1,
      duration: 0.28,
      ease: "back.out(1.6)",
      overwrite: "auto",
      clearProps: "transform,opacity,visibility",
    }
  );

  toastAnimTimer = setTimeout(() => {
    gsap.to(toastEl, {
      y: 10,
      autoAlpha: 0,
      duration: 0.18,
      ease: "power2.in",
      overwrite: "auto",
      onComplete: () => {
        toastEl.classList.add("hidden");
        gsap.set(toastEl, { clearProps: "transform,opacity,visibility" });
      },
    });
  }, 2600);
}

export function initMicroInteractions() {
  if (!gsap) return;

  document.querySelectorAll(".workspace-card").forEach((card) => {
    const arrow = card.querySelector("[data-card-arrow]");
    if (!arrow) return;
    card.addEventListener("mouseenter", () => {
      if (isReducedMotion()) return;
      gsap.to(arrow, { x: 4, duration: 0.2, ease: "power2.out", overwrite: "auto" });
    });
    card.addEventListener("mouseleave", () => {
      if (isReducedMotion()) return;
      gsap.to(arrow, { x: 0, duration: 0.2, ease: "power2.out", overwrite: "auto" });
    });
  });

  ["btn-landing-submit", "btn-build-app"].forEach((id) => {
    const btn = document.getElementById(id);
    if (!btn) return;
    btn.addEventListener("pointerdown", () => {
      if (isReducedMotion() || btn.disabled) return;
      gsap.to(btn, { scale: 0.96, duration: 0.1, ease: "power2.out", overwrite: "auto" });
    });
    const reset = () => {
      if (isReducedMotion()) return;
      gsap.to(btn, { scale: 1, duration: 0.22, ease: "back.out(2)", overwrite: "auto", clearProps: "transform" });
    };
    btn.addEventListener("pointerup", reset);
    btn.addEventListener("pointerleave", reset);
  });
}
