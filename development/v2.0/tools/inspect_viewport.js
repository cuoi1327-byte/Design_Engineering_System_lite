// Pass this function expression to an authorised browser evaluator on a local product.
// Selectors are ordered by user task. The probe does not score visual quality.
(selectors) => {
  const width = document.documentElement.clientWidth;
  const height = window.innerHeight;
  const round = n => Math.round(n * 10) / 10;
  const regions = Object.entries(selectors).map(([role, selector]) => {
    const element = document.querySelector(selector);
    if (!element) return {role, present: false};
    const r = element.getBoundingClientRect();
    const visibleWidth = Math.max(0, Math.min(width, r.right) - Math.max(0, r.left));
    const visibleHeight = Math.max(0, Math.min(height, r.bottom) - Math.max(0, r.top));
    return {role, present: true, top: round(r.top), width: round(r.width), height: round(r.height),
            visibleArea: round(visibleWidth * visibleHeight),
            fontSize: getComputedStyle(element).fontSize};
  });
  return {width, height, overflowX: document.documentElement.scrollWidth - width, regions};
}
