// Build local browser assets once. No CDN at runtime.
const fs = require("node:fs"),
  topojson = require("topojson-client");
const world = require("world-atlas/countries-110m.json");
const base = "web/vendor/";
fs.mkdirSync(base, { recursive: true });
for (const [src, dst] of [
  [
    "@fontsource-variable/manrope/files/manrope-latin-wght-normal.woff2",
    "manrope.woff2",
  ],
  ["echarts/dist/echarts.min.js", "echarts.min.js"],
  ["lucide/dist/umd/lucide.min.js", "lucide.min.js"],
  ["echarts/NOTICE", "echarts-NOTICE.txt"],
  ...[
    "echarts",
    "lucide",
    "world-atlas",
    "zrender",
    "@fontsource-variable/manrope",
    "topojson-client",
  ].map((p) => [p + "/LICENSE", p.split("/").pop() + "-LICENSE.txt"]),
])
  fs.copyFileSync("node_modules/" + src, base + dst);
const geo = topojson.feature(world, world.objects.countries);
geo.features = geo.features.filter((f) => f.properties.name !== "Antarctica");
// Split dateline polygons before sending planar coordinates to ECharts.
// world-atlas 110m stitches rings across ±180° in Fiji and Russia.
function splitDateLine(polygon) {
  const ring = polygon[0],
    lon = ring.map((pt) => pt[0]);
  if (Math.max(...lon) - Math.min(...lon) <= 180) return [polygon];
  if (polygon.length !== 1)
    throw new Error("Review dateline holes on boundary update");
  const unfolded = ring.map(([x, y]) => [x < 0 ? x + 360 : x, y]);
  const pieces = [];
  for (const sign of [1, -1]) {
    const points = [];
    for (let i = 1; i < unfolded.length; i++) {
      const [x, y] = unfolded[i - 1],
        [u, v] = unfolded[i];
      const inside = (z) => sign * (z - 180) <= 0;
      if (inside(x)) points.push([sign === 1 ? x : x - 360, y]);
      if (inside(x) !== inside(u))
        points.push([sign * 180, y + ((v - y) * (180 - x)) / (u - x)]);
    }
    if (points.length > 2) pieces.push([[...points, points[0]]]);
  }
  return pieces;
}
for (const f of geo.features) {
  const g = f.geometry;
  if (g.type === "MultiPolygon")
    g.coordinates = g.coordinates.flatMap(splitDateLine);
  else if (g.type === "Polygon") {
    const pieces = splitDateLine(g.coordinates);
    if (pieces.length > 1) {
      g.type = "MultiPolygon";
      g.coordinates = pieces;
    }
  }
}
fs.writeFileSync(base + "world.json", JSON.stringify(geo));
