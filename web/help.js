// One source for hover, keyboard and touch explanations.
export const HELP = Object.freeze({
  "study-undo":
    "Return to the previous set of measures, dates and countries in this session.",
  "restore-study":
    "Reopen this study from its saved settings. A different release may change the result.",
  "close-study":
    "Return to the country comparison. Save this study first if you want to revisit it later.",
  "forget-story":
    "Remove this saved story from the browser. This can’t be undone.",
  "nav:patterns":
    "Look for associations within each country, then compare signs, coverage and changes over time.",
  "nav:mix":
    "Pair two series on their shared years. The measures can use different scales.",
  "help-mode":
    "Choose this, then select any labeled control to learn what it does without running it. Press Escape to dismiss the explanation.",
  menu: "Open or close the workspace navigation. Choose a section to return to the workbench.",
  close:
    "Close this dialog. Changes that still require an Apply button will be discarded.",
  nav: "Switch workspace sections while keeping your analysis selection.",
  about:
    "Review the steps for selecting measures, checking evidence and saving your work.",
  retry:
    "Try loading the local snapshot again. If the error persists, check the local server.",
  search:
    "Search the local catalogue, sources and legal records. Use Ctrl or ⌘ plus K from the workspace.",
  measure:
    "Choose a measure for this axis. Check the unit and source before interpreting differences.",
  setx: "Use this indicator as X, the horizontal coordinate in a scatter plot. A position on X does not imply a cause.",
  sety: "Use this indicator as Y, the vertical coordinate in a scatter plot. Check which years match X.",
  source:
    "Open the provider’s entry to check access, coverage and restrictions on reuse.",
  swap: "Exchange X and Y. With a nonzero lag, this changes which years are paired.",
  countries:
    "Choose the countries included in the calculation. Uneven reporting can change the sample when you add or remove a country.",
  dates:
    "Set the time window, common-year rule or lag. The same dates can yield different samples when reports are missing.",
  stats:
    "Review distributions and counts to spot sparse coverage or unusual values. Country averages can hide variation within each country.",
  group:
    "Select a predefined group. Confirm its membership before applying it.",
  applycountries:
    "Recalculate using the checked countries. Check coverage again after changing the group.",
  applydates:
    "Recalculate with these years and pairing rules. Missing observations are left empty.",
  undo: "Return to the previous analysis selection in this session.",
  redo: "Reapply an undone selection. New changes can clear the redo history.",
  inspect:
    "Open the interpretation, methods or source details for this result. Check the sample and assumptions before drawing conclusions.",
  chart:
    "Change how the same observations are displayed. The table gives exact values and missing entries.",
  "chart:trend":
    "Compare changes across years. A gap means no usable observation for that year.",
  "chart:scatter":
    "Each point pairs X and Y for one country and time window. A pattern can reflect shared trends or outliers.",
  "chart:map":
    "Compare available values for a single year. Grey indicates unavailable or unselected countries. Borders are illustrative.",
  "chart:heat":
    "Read each country across years from dark to light. Blank cells indicate missing data.",
  "chart:table":
    "Read exact country and year values, including gaps and excluded observations.",
  axis: "Display this measure on the chart. The underlying paired calculation still uses both measures.",
  legend:
    "Hide or restore a country on the chart. Statistics still include it. Use the countries filter to remove it from calculations.",
  growth:
    "Switch between levels and percentage change from the previous year. A missing or zero starting value can leave a gap.",
  brush:
    "Recalculate for the zoomed years. Dragging the slider alone changes only the chart window.",
  overlay:
    "Add a dated public record for context. The event date cannot establish an effect on the indicator.",
  pin: "Add or remove this event marker. The decision or enactment date can differ from the start of a policy’s effects.",
  law: "Read the cited legal excerpt. Verify the version and later treatment at the official source before relying on it.",
  pdf: "Retrieve the official PDF and verify the saved hash. A changed file requires a new citation review.",
  canada:
    "Find metadata in Canada’s open government catalogue. The live query goes to the official service, and resource licences can differ.",
  court:
    "Search official US Supreme Court term entries. Live results are index metadata, so check the PDF for page references.",
  remotego:
    "Run this official source lookup. A search result does not grant permission to redistribute a document.",
  refresh:
    "Review the live data request. Updated releases may revise older figures.",
  fetchlive:
    "Request the chosen indicators from official providers. Save the resulting view to retain its snapshot reference.",
  lineage:
    "Inspect the run manifest to trace filters, source versions and calculations. A hash identifies content but does not validate its interpretation.",
  save: "Save the current investigation in this browser. Clearing site storage can remove saved views.",
  savego:
    "Save this named view locally. Export a bundle to keep a separate copy of the evidence.",
  restore:
    "Reopen the saved selection. It depends on its snapshot still being available locally.",
  remove:
    "Review removal of this saved view. The local data snapshot remains available.",
  confirmremove:
    "Delete this saved view from the browser. This does not delete the source snapshot.",
  export:
    "Review the files available for reproducing the analysis. Check licences and sensitive details before sharing.",
  download:
    "Download the research bundle. Store it privately and check source terms before redistributing any data.",
  copilot:
    "Draft a structured comparison in plain language. Review the proposed measures and dates before applying it.",
  plan: "Turn the request into a proposed selection. Confirm coverage and units before accepting it.",
  example:
    "Fill the request field with a sample comparison. Edit it before asking for a proposal.",
  applyplan:
    "Run the reviewed selection. The proposal chooses fields and filters, while the analysis engine calculates results.",
  focus:
    "Choose the country to examine in detail. Comparisons depend on the peer group and available years.",
  compare:
    "Compare selected countries on the same measures. Check whether the years and units line up.",
  patterns:
    "Explore associations in the selected data. Searching many combinations can produce striking patterns by chance.",
  mix: "Align any two country and indicator combinations by year. A difference in level is meaningful only for the same indicator and unit.",
  "remove-country":
    "Remove this country from the selection. Coverage and any common-year comparisons can change.",
  preset:
    "Load a prepared combination of filters. Review countries, dates and measures before interpreting the result.",
  "add-story":
    "Add this finding to your working narrative. Preserve the evidence and caveats when sharing it.",
  explain:
    "Read the calculation in plain language. Check its sources and assumptions before using it as evidence.",
  applymix:
    "Apply the chosen measures. Check the available sample for each pair because reporting gaps differ.",
  scan: "Align the selected series or run the proposed scan. Check coverage and sensitivity before interpreting a strong result.",
  "use-split":
    "Compare pooled relationships with separate results by country. Differences in coverage can change the pooled result.",
  reset:
    "Return to the initial selection for this view. Save your current investigation first if you need it later.",
  peer: "Compare percentage changes over shared years. The reference is the median of at least two other countries. Differences between those changes are in percentage points.",
  candidate:
    "A candidate is a possible pattern worth checking. Compare coverage, timing and alternative explanations before pursuing it.",
  rank: "The score multiplies absolute Pearson correlation by coverage and split-period stability. It ranks leads for exploration. A high score does not establish statistical significance.",
  matrix:
    "Read the cell where two measures intersect. Check the number of matched observations before comparing cells.",
  lag: "A positive lag compares X in an earlier year with Y later. Fewer years overlap as the lag grows. Timing alone cannot prove causation.",
  stability:
    "A stable association changes little under the checks shown. Even a consistent pattern can reflect confounding or common trends.",
  coverage:
    "Coverage counts usable observations against possible ones. Missing reports can change which years and countries drive a comparison.",
  CI: "A confidence interval shows uncertainty under the model’s assumptions. Repeated observations and shared trends can make a conventional interval too narrow.",
  pearson:
    "Pearson correlation measures linear association from −1 to +1. Outliers and shared trends can inflate it. A value near zero can hide nonlinear relationships.",
  spearman:
    "Spearman correlation compares ranks. It captures consistent increases or decreases even on curved paths. It can miss U-shaped patterns.",
  evidence:
    "Trace the provider, series definition and release behind this result. Verify units and source coverage before comparing.",
  missing:
    "A gap means the value is unavailable for this calculation. Treating it as zero can distort averages, changes and correlations.",
  contrast:
    "Compare the difference between groups or periods. Check both sample sizes and baseline levels before interpreting the gap.",
  pickfocus:
    "Open the single-country list. Filter by name or three-letter code to find a country quickly.",
  single:
    "Use this country alone to remove differences between countries from the analysis. Confirm that it reports the selected measures.",
  recipe:
    "Run a prepared set of indicators. Treat its suggested explanation as a question to test against other evidence.",
  "custom-fields":
    "Choose two to six measures for a country-by-country scan. More pairs create more opportunities for chance patterns.",
  "apply-fields":
    "Run the scan for the selected measures. The first two in catalogue order start the story. Inspect other pairs in the results.",
  lead: "Inspect this offset between the A and B years. Positive values put B later. Compare timings on equivalent samples before interpreting the result.",
  "story-export":
    "Download the study and its evidence. Check the source terms and any private notes before sharing.",
  "chart:bars":
    "Compare magnitudes from a zero baseline. With many years or countries, a shorter window can make individual bars easier to read.",
  "nav:studio":
    "Build a comparison from indicators, countries and years. Change the chart or use the data table to inspect individual values.",
  "nav:discover":
    "Find indicators and review source notes before adding a measure.",
  "nav:law":
    "Browse pinned legal records by keyword and verify the original version and page. Check for later amendments or decisions.",
  "nav:sources":
    "Look up provider coverage, licence and access mode. Some providers offer links only.",
  "nav:reports":
    "Review your work and available exports. Check coverage and sources before sharing.",
  "nav:map":
    "Explore the geographic distribution of reported values. Country boundaries are illustrative.",
});

const targetSelector = "[data-help], [data-action]";
const hasHelp = (key) => Object.prototype.hasOwnProperty.call(HELP, key);
const keyFor = (node) => {
  const key = node?.dataset.help || node?.dataset.action;
  const variant = key + ":" + node?.dataset.value;
  return hasHelp(variant) ? variant : key;
};
const escapeAttr = (value) =>
  String(value).replace(/[&"'<>]/g, (ch) => "&#" + ch.charCodeAt(0) + ";");
export function helpButton(key, label = key) {
  return (
    '<button type="button" class="atlas-help" aria-label="Help for ' +
    escapeAttr(label) +
    '" data-help="' +
    escapeAttr(key) +
    '"><span aria-hidden="true">?</span></button>'
  );
}

export function initHelp() {
  if (document.getElementById("atlas-hint")) return;
  const hint = document.createElement("div");
  hint.id = "atlas-hint";
  hint.setAttribute("role", "tooltip");
  hint.hidden = true;
  document.body.append(hint);
  const mode = document.getElementById("help-mode");
  const guide = document.getElementById("help-guide");
  const picking = () => mode?.getAttribute("aria-pressed") === "true";
  const pick = (on) => {
    mode?.setAttribute("aria-pressed", String(on));
    if (guide) guide.hidden = !on;
    document.body.classList.toggle("help-picking", on);
  };
  const rail = document.getElementById("rail");
  const navToggle = document.querySelector(".mobilemenu");
  if (rail && navToggle)
    new MutationObserver(() => {
      const open = rail.classList.contains("open");
      navToggle.setAttribute("aria-expanded", String(open));
      if (open)
        (
          rail.querySelector("button.active") || rail.querySelector("button")
        )?.focus();
      else if (
        rail.contains(document.activeElement) ||
        document.activeElement === document.body
      )
        navToggle.focus({ preventScroll: true });
    }).observe(rail, { attributes: true, attributeFilter: ["class"] });
  let anchor = null,
    openTimer,
    closeTimer,
    pinned = false;
  const cancelTimers = () => {
    clearTimeout(openTimer);
    clearTimeout(closeTimer);
  };
  const close = () => {
    cancelTimers();
    const ids = (anchor?.getAttribute("aria-describedby") || "")
      .split(/\s+/)
      .filter((id) => id && id !== hint.id);
    if (ids.length) anchor.setAttribute("aria-describedby", ids.join(" "));
    else anchor?.removeAttribute("aria-describedby");
    anchor = null;
    pinned = false;
    hint.hidden = true;
  };
  const place = () => {
    if (!anchor) return;
    if (!anchor.isConnected || !anchor.getClientRects().length) {
      close();
      return;
    }
    const rect = anchor.getBoundingClientRect();
    const gap = 8,
      w = document.documentElement.clientWidth,
      h = window.innerHeight;
    const x = rect.left + (rect.width - hint.offsetWidth) / 2;
    const y =
      rect.bottom + hint.offsetHeight + 2 * gap <= h
        ? rect.bottom + gap
        : rect.top - hint.offsetHeight - gap;
    hint.style.left =
      Math.max(gap, Math.min(w - hint.offsetWidth - gap, x)) + "px";
    hint.style.top = Math.max(gap, y) + "px";
  };
  const show = (node, pin = false) => {
    if (!node?.isConnected || !hasHelp(keyFor(node))) return;
    close();
    anchor = node;
    pinned = pin;
    const host = node.closest("dialog[open]") || document.body;
    if (hint.parentNode !== host) host.append(hint);
    hint.textContent = HELP[keyFor(node)];
    const ids = node.getAttribute("aria-describedby") || "";
    node.setAttribute("aria-describedby", (ids + " " + hint.id).trim());
    hint.hidden = false;
    place();
  };
  const deferClose = () => {
    cancelTimers();
    if (!pinned) closeTimer = setTimeout(close, 350);
  };
  const find = (e) =>
    e.target instanceof Element ? e.target.closest(targetSelector) : null;
  document.addEventListener("pointerover", (e) => {
    if (e.pointerType === "touch" || pinned) return;
    const node = find(e);
    if (!node || !hasHelp(keyFor(node))) return;
    cancelTimers();
    if (node !== anchor) openTimer = setTimeout(() => show(node), 420);
  });
  document.addEventListener("pointerout", (e) => {
    const node = find(e);
    if (node && !node.contains(e.relatedTarget) && e.pointerType !== "touch")
      deferClose();
  });
  hint.addEventListener("pointerenter", cancelTimers);
  hint.addEventListener("pointerleave", deferClose);
  document.addEventListener("focusin", (e) => {
    const node = find(e);
    if (node !== anchor) close();
    if (node && e.target.matches(":focus-visible")) show(node);
  });
  document.addEventListener("focusout", (e) => {
    if (anchor && anchor.contains(e.target)) {
      pinned = false;
      deferClose();
    }
  });
  document.addEventListener(
    "pointerdown",
    (e) => {
      if (!hint.contains(e.target) && !anchor?.contains(e.target)) close();
    },
    true,
  );
  document.addEventListener(
    "click",
    (e) => {
      const node = find(e);
      if (node === mode && mode) {
        e.preventDefault();
        e.stopImmediatePropagation();
        close();
        pick(!picking());
        return;
      }
      if (picking() && node) {
        e.preventDefault();
        e.stopImmediatePropagation();
        pick(false);
        show(node, true);
        return;
      }
      if (node?.classList.contains("atlas-help")) {
        e.preventDefault();
        e.stopPropagation();
        if (node === anchor && pinned) close();
        else show(node, true);
      } else if (!hint.contains(e.target)) close();
    },
    true,
  );
  document.addEventListener(
    "keydown",
    (e) => {
      if (e.key === "Escape" && (anchor || picking())) {
        pick(false);
        close();
        e.preventDefault();
        e.stopPropagation();
      }
    },
    true,
  );
  window.addEventListener("resize", place);
  document.addEventListener(
    "scroll",
    (e) => {
      if (e.target === hint) return;
      if (anchor?.matches(":focus-visible") && !pinned) place();
      else close();
    },
    true,
  );
  new MutationObserver(() => {
    if (anchor && !anchor.isConnected) close();
  }).observe(document.body, { childList: true, subtree: true });
}
