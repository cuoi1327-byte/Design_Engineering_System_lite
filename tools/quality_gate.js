// Authorised read-only DevTools expression. Evaluate on the rendered product.
// Supply scoped selectors and task-specific limits. Decoration and aesthetics
// are review prompts; a measurement does not assign intent or aesthetic merit.
(spec) => {
  const notes = [];
  const coverage = [];
  const record = (scale, status, criterion, detail) => notes.push({scale, status, criterion, detail});
  const selected = x => [...document.querySelectorAll(x)];
  const px = s => Number.parseFloat(s) || 0;
  const bounds = e => e.getBoundingClientRect();
  const visible = e => bounds(e).width > 0 && bounds(e).height > 0;
  const one = (selector, level, role) => {
    const e = selector && document.querySelector(selector);
    if (!e || !visible(e)) record(level, "BLOCKED", role, selector ?? "No selector supplied");
    else coverage.push(role);
    return e && visible(e) ? e : null;
  };
  const viewport = {width:document.documentElement.clientWidth, height:innerHeight, dpr:devicePixelRatio};
  const overflow = document.documentElement.scrollWidth - viewport.width;
  if (overflow > 1) record("macro", "FAIL", "document_overflow", overflow);
  const header = spec.header && one(spec.header, "macro", "header");
  const primary = one(spec.primary, "macro", "primary_evidence");
  if (header && spec.maxHeaderFraction != null && bounds(header).height/viewport.height > spec.maxHeaderFraction)
    record("macro","FAIL","header_exceeds_task_budget",Math.round(bounds(header).height));
  if (primary && spec.primaryByY != null && bounds(primary).top > spec.primaryByY)
    record("macro","FAIL","primary_evidence_starts_late",Math.round(bounds(primary).top));
  for (const {a,b,edge="left",tolerance=2} of spec.align ?? []) {
    const u = one(a,"meso",a), v = one(b,"meso",b);
    if (u && v && Math.abs(bounds(u)[edge]-bounds(v)[edge]) > tolerance)
      record("meso","FAIL","shared_alignment", {a,b,edge,delta:bounds(u)[edge]-bounds(v)[edge]});
  }
  const controls = (spec.controls ? selected(spec.controls) : []).filter(visible);
  if (spec.controls && !controls.length) record("micro","BLOCKED","controls","No visible matches");
  if (controls.length) {
    coverage.push("control_group");
    const heights = controls.map(e=>bounds(e).height);
    if (spec.controlTolerance != null && Math.max(...heights)-Math.min(...heights)>spec.controlTolerance)
      record("micro","FAIL","inconsistent_peer_controls",heights);
    if (spec.minControlHeight != null && Math.min(...heights)<spec.minControlHeight)
      record("micro","FAIL","control_below_task_minimum",heights);
  }
  for (const selector of spec.numbers ?? []) {
    const e = one(selector,"micro","numeric_role");
    if (e && !getComputedStyle(e).fontVariantNumeric.includes("tabular-nums"))
      record("micro","WARNING","check_numeric_alignment",{selector,font:getComputedStyle(e).fontFamily});
  }
  for (const selector of spec.surfaces ?? []) {
    const e = one(selector,"meso","surface");
    if (e) {
      const s = getComputedStyle(e);
      if (s.borderTopStyle === "solid" && px(s.borderTopWidth)>=2 &&
          (s.backgroundColor!=="rgba(0, 0, 0, 0)" || s.backgroundImage!=="none"))
        record("micro","WARNING","check_redundant_top_border",{selector, width:s.borderTopWidth});
    }
  }
  const labels = (spec.labelSelector ? selected(spec.labelSelector) : []).filter(visible)
    .map(e=>e.textContent.trim().toLowerCase().replace(/\s+/g," ")).filter(Boolean);
  const repeated = [...new Set(labels.filter((x,i)=>labels.indexOf(x)!==i))];
  if (repeated.length) record("micro","WARNING","check_repeated_labels",repeated);
  const encodings = (spec.graphics ?? []).map(({selector,family})=>({
    selector,family,count:selected(selector).filter(visible).length
  }));
  if (encodings.some(x=>x.count===0)) record("meso","BLOCKED","expected_graphic_missing",encodings);
  if (encodings.reduce((n,x)=>n+x.count,0)>1 && new Set(encodings.filter(x=>x.count).map(x=>x.family)).size===1)
    record("meso","WARNING","check_encoding_repetition",encodings);
  return {viewport,coverage,encodings,notes,reviewRequired:[
    "Macro: reading order, decision coverage, tonal balance, purposeful use of space and attention.",
    "Meso: task fit of encodings, evidence/conclusion links, semantic colour and regional alignment.",
    "Micro: label and symbol placement, optical balance, strokes, corners, units and focus.",
    "Neutrality: domains, denominators, uncertainty, counterevidence and missing states."
  ]};
}
