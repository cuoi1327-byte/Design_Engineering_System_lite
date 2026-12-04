// Companion to inspect_viewport.js. Returns geometry for visual critique.
// Clipped boxes measure layout occupancy; they do not measure ink or quality.
({regions, pairs = {}}) => {
  const width = document.documentElement.clientWidth;
  const height = innerHeight;
  const round = value => Math.round(value * 10) / 10;
  const rect = selector => document.querySelector(selector)?.getBoundingClientRect();
  const clip = r => ({
    left: Math.max(r.left, 0),
    right: Math.min(r.right, width),
    top: Math.max(r.top, 0),
    bottom: Math.min(r.bottom, height)
  });
  const boxes = Object.values(regions).map(rect).filter(Boolean).map(clip)
    .filter(b => b.right > b.left && b.bottom > b.top);
  const edges = [...new Set(boxes.flatMap(b => [b.left, b.right]))].sort((a,b) => a-b);
  let occupied = 0;
  for (let i = 1; i < edges.length; i++) {
    const left = edges[i-1], right = edges[i];
    const spans = boxes.filter(b => b.left <= left && b.right >= right).sort((a,b) => a.top-b.top);
    let end = 0;
    for (const span of spans) {
      occupied += (right-left) * Math.max(0, span.bottom-Math.max(span.top,end));
      end = Math.max(end,span.bottom);
    }
  }
  const alignment = Object.entries(pairs).map(([role,[parent, child]]) => {
    const a = rect(parent), b = rect(child);
    if (!a || !b) return {role, present:false};
    return {role, present:true, parentHeight:round(a.height), iconWidth:round(b.width), iconHeight:round(b.height),
            centreDeltaY:round((b.top+b.height/2)-(a.top+a.height/2)), rightInset:round(a.right-b.right)};
  });
  return {viewport:[width,height], regionUnionArea:round(occupied),
          regionUnionPercent:round(occupied*100/(width*height)), alignment};
}
