const colors = [
  "#E4AF61",
  "#8799D6",
  "#D87979",
  "#91AC72",
  "#BC9AD9",
  "#D69A66",
  "#E8B2C1",
  "#B8C5EB",
  "#D5C981",
  "#D5A9DD",
  "#EEE2CE",
  "#B5C995",
];
const gradient = ["#5D4E85", "#9980AA", "#C7A4A4", "#F5CD80"];
// Stable ISO keys. Changing the peer group never changes the identity of an existing trace.
const COUNTRY_KEYS = Object.freeze(["CAN","AUS","USA","GBR","NZL","FRA","DEU","JPN","SWE","NOR","NLD","KOR"]);
const slot = c => Math.max(0, COUNTRY_KEYS.indexOf(c));
const symbols = ["circle", "diamond", "rect", "triangle", "roundRect", "pin"];
export const symbolFor = (plan, code) =>
  symbols[slot(code) % symbols.length];
const guideLine = { color: "#A2B2C4", width: 1, type: "dashed" };
const pointer = {
  lineStyle: guideLine,
  crossStyle: guideLine,
  shadowStyle: { color: "#8799D626" },
  label: { backgroundColor: "#25324A", color: "#E7EDF4" },
  handle: { color: "#E4AF61" },
};

export const color = (p, c) => colors[slot(c)] || colors[0];
export const num = (v, d = 2) =>
  Number.isFinite(v)
    ? v.toLocaleString("en-US", { maximumFractionDigits: d })
    : "—";
export const fixed = (v, d = 2) => (Number.isFinite(v) ? v.toFixed(d) : "—");
const short = (v) =>
  Math.abs(v) >= 1e6
    ? Intl.NumberFormat("en", {
        notation: "compact",
        maximumFractionDigits: 1,
      }).format(v)
    : num(v);
const alpha = (hex, a) =>
  hex +
  Math.round(a * 255)
    .toString(16)
    .padStart(2, "0");
const instances = [];
const observer = new ResizeObserver((entries) => {
  for (const item of entries) echarts.getInstanceByDom(item.target)?.resize();
});
export function clear() {
  observer.disconnect();
  while (instances.length) instances.pop().dispose();
}
function chart(id, option, label) {
  const el = document.getElementById(id);
  el.setAttribute("role", "img");
  el.setAttribute("aria-label", label);
  const plot = echarts.init(el, null, { renderer: "svg" });
  plot.setOption({
    animation: false,
    color: colors,
    axisPointer: pointer,
    backgroundColor: "transparent",
    stateAnimation: { duration: 0 },
    textStyle: { fontFamily: "Manrope, sans-serif", color: "#A2B2C4" },
    ...option,
  });
  instances.push(plot);
  observer.observe(el);
  return plot;
}
const grid = {
  left: 23,
  right: 25,
  top: 21,
  bottom: 27,
  outerBoundsMode: "same",
  outerBoundsContain: "axisLabel",
};
const axis = {
  axisLine: { show: false },
  axisTick: { show: false },
  axisLabel: {
    color: "#B6C2D2",
    fontSize: 12,
    margin: 10,
    hideOverlap: true,
    formatter: short,
  },
  splitLine: { show: true, lineStyle: { color: "#344259", type: "dashed" } },
  scale: true,
  type: "value",
  splitNumber: 5,
};
const tip = {
  trigger: "item",
  triggerOn: "mousemove|click",
  axisPointer: pointer,
  transitionDuration: 0,
  confine: true,
  renderMode: "richText",
  backgroundColor: "#0B1220",
  textStyle: { color: "#E7EDF4", fontSize: 12 },
  borderColor: "#7183A0",
  padding: 12,
};
const ids = {
  USA: 840,
  CAN: 124,
  AUS: 36,
  GBR: 826,
  NZL: 554,
  FRA: 250,
  DEU: 276,
  JPN: 392,
  SWE: 752,
  NOR: 578,
  NLD: 528,
  KOR: 410,
};
let world;
function countryPts(s, c) {
  const plan = s.req.plan;
  return s.response.result.pairs
    .filter((p) => p.country === c)
    .map((p) => {
      const v = p[s.axis + (s.growth ? "_growth" : "")];
      return [
        s.axis === "x" ? p.year : p.y_year,
        plan.strict && !p.included ? null : v,
      ];
    });
}
function scatter(s, mini = false) {
  const plan = s.req.plan,
    names = s.catalog.countries;
  const pts = plan.countries
    .filter((c) => mini || !s.hidden.has(c))
    .map((c) => ({
      name: names[c],
      type: "scatter",
      symbol: symbolFor(plan, c),
      symbolSize: mini ? 6 : 10,
      emphasis: {
        focus: "series",
        itemStyle: { borderColor: "#E7EDF4", borderWidth: 1.5 },
      },
      itemStyle: { color: color(plan, c), opacity: 0.85 },
      data: s.response.result.pairs
        .filter((p) => p.country === c && p.included)
        .map((p) => [p.x, p.y, p.year, p.y_year]),
    }));
  return {
    grid: mini ? { ...grid, top: 10, left: 0, bottom: 5, right: 9 } : grid,
    tooltip: {
      ...tip,
      formatter: (p) =>
        `${p.seriesName} · ${p.value[2]} / ${p.value[3]}\nX   ${num(p.value[0])}\nY   ${num(p.value[1])}`,
    },
    xAxis: { ...axis, splitNumber: mini ? 3 : 5 },
    yAxis: { ...axis, splitNumber: mini ? 3 : 5 },
    series: pts,
  };
}
export async function draw(s, setYears) {
  const p = s.req.plan,
    names = s.catalog.countries,
    R = s.response.result;
  if (document.querySelector("#mini") && R.summary.n)
    chart(
      "mini",
      scatter(s, true),
      "Complete paired observations by country. Details in the table.",
    );
  const el = document.querySelector("#plot");
  if (!el) return;
  const cs = p.countries.filter((c) => !s.hidden.has(c));
  if (!cs.length) return empty(el);
  const groups = cs.map((c) => countryPts(s, c));
  const years = groups[0].map((row) => String(row[0]));
  const data = groups
    .flatMap((g) => g.map((x) => x[1]))
    .filter(Number.isFinite);
  const title =
    document.querySelector(".chartname")?.innerText || "Selected measures";
  const description = cs
    .map((c, i) => {
      const reported = groups[i].filter((point) => Number.isFinite(point[1]));
      if (s.chart === "scatter")
        return (
          names[c] +
          " " +
          R.pairs.filter((pair) => pair.country === c && pair.included).length +
          " pairs"
        );
      if (s.chart === "map")
        return (
          names[c] + " " + num(reported.find((pt) => pt[0] === s.year)?.[1])
        );
      return (
        names[c] +
        " " +
        (reported.length
          ? num(reported.at(-1)[1]) + " in " + reported.at(-1)[0]
          : "no reported value")
      );
    })
    .join(". ");
  const label =
    title +
    ". " +
    (s.chart === "map"
      ? s.year + ". "
      : s.chart === "scatter"
        ? ""
        : "Last reported values. ") +
    description +
    ". Choose Table for exact observations.";
  if (s.chart === "scatter") {
    if (!cs.some((c) => R.pairs.some((r) => r.country === c && r.included)))
      return empty(el);
    chart("plot", scatter(s), label);
    return;
  }
  if (!data.length) return empty(el);
  const low = Math.min(...data),
    high = Math.max(...data);
  if (s.chart === "map") {
    if (!world) {
      world = await fetch("/assets/vendor/world.json").then((r) => r.json());
      echarts.registerMap("atlas", world);
    }
    if (!el.isConnected) return;
    const mapData = cs.map((c, i) => {
      const name = world.features.find((f) => Number(f.id) === ids[c])
        ?.properties.name;
      return {
        name,
        value: groups[i].find((x) => x[0] === s.year)?.[1] ?? NaN,
      };
    });
    if (!mapData.some((m) => Number.isFinite(m.value))) return empty(el);
    chart(
      "plot",
      {
        tooltip: { ...tip, formatter: (v) => v.name + "   " + num(v.value) },
        visualMap: {
          text: [short(high), short(low)],
          min: low,
          max: high === low ? low + 1 : high,
          orient: "horizontal",
          left: "center",
          bottom: 4,
          inRange: { color: gradient },
          outOfRange: { color: ["#384152"] },
          itemHeight: Math.max(60, Math.min(132, el.clientWidth - 175)),
          itemWidth: 12,
          hoverLink: false,
          textStyle: { color: "#C3CDDD" },
          formatter: short,
          precision: 2,
        },
        series: [
          {
            map: "atlas",
            type: "map",
            roam: true,
            top: 8,
            bottom: 50,
            left: 12,
            right: 12,
            selectedMode: false,
            itemStyle: { areaColor: "#384152", borderColor: "#10192A" },
            emphasis: {
              itemStyle: { areaColor: "#53607B" },
              label: { show: false },
            },
            data: mapData,
          },
        ],
      },
      label,
    );
    return;
  }
  const categories = {
    ...axis,
    type: "category",
    data: years,
    axisLabel: { ...axis.axisLabel, formatter: undefined, hideOverlap: true },
    splitLine: { show: false },
  };
  if (s.chart === "heat") {
    const cells = [];
    groups.forEach((g, i) =>
      g.forEach((pt, j) => {
        if (pt[1] !== null) cells.push([j, i, pt[1]]);
      }),
    );
    chart(
      "plot",
      {
        grid: { ...grid, bottom: 63 },
        tooltip: {
          ...tip,
          formatter: (v) =>
            `${names[cs[v.value[1]]]} · ${years[v.value[0]]}\n${num(v.value[2])}`,
        },
        xAxis: categories,
        yAxis: { ...categories, data: cs },
        visualMap: {
          text: [short(high), short(low)],
          min: low,
          max: low === high ? low + 1 : high,
          orient: "horizontal",
          left: "center",
          bottom: 6,
          formatter: short,
          textStyle: { color: "#C3CDDD" },
          inRange: { color: gradient },
          outOfRange: { color: ["#384152"] },
          itemHeight: Math.max(60, Math.min(132, el.clientWidth - 175)),
          itemWidth: 12,
          hoverLink: false,
        },
        series: [
          {
            type: "heatmap",
            data: cells,
            itemStyle: { borderWidth: 2, borderColor: "#111C2E" },
          },
        ],
      },
      label,
    );
    return;
  }
  const line = s.chart === "trend";
  const event = s.response.manifest.event;
  const bars = cs.map((c, i) => {
    const ink = color(p, c);
    const series = {
      type: line ? "line" : "bar",
      name: names[c],
      data: groups[i].map((pt) => pt[1]),
      connectNulls: false,
      symbol: symbolFor(p, c),
      symbolSize:
        line && (years.length <= 35 || groups[i].some((pt) => pt[1] === null))
          ? 6
          : 3,
      showAllSymbol: true,
      lineStyle: {
        color: ink,
        width: 2.6,
        type: slot(c) >= 6 ? "dashed" : "solid",
      },
      itemStyle: { color: ink, borderRadius: line ? 0 : [3, 3, 0, 0] },
      barMaxWidth: 44,
      emphasis: { focus: "series", lineStyle: { width: 3.4 } },
    };
    if (line)
      series.areaStyle = {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: alpha(ink, 0.18) },
          { offset: 1, color: alpha(ink, 0) },
        ]),
      };
    if (event && i === 0 && years.includes(event.date.slice(0, 4))) {
      series.markLine = {
        symbol: "none",
        silent: true,
        lineStyle: { color: "#F5CD80", type: "dashed", width: 1.5 },
        label: {
          show: true,
          formatter: event.date.slice(0, 4) + " · US",
          position: "insideEndTop",
          color: "#F5CD80",
        },
        data: [{ xAxis: event.date.slice(0, 4) }],
      };
    }
    return series;
  });
  const graph = chart(
    "plot",
    {
      grid: { ...grid, top: 23, bottom: years.length > 2 ? 51 : 21 },
      xAxis: {
        ...categories,
        boundaryGap: !line || years.length === 1,
        axisPointer: { ...pointer, type: "line" },
      },
      yAxis: { ...axis, scale: line },
      tooltip: {
        ...tip,
        trigger: "axis",
        formatter: (params) =>
          [
            params[0]?.axisValue,
            ...params.map((q) => q.seriesName + "    " + num(q.value)),
          ].join("\n"),
      },
      dataZoom:
        years.length > 2
          ? [
              {
                type: "slider",
                height: matchMedia("(pointer:coarse)").matches ? 22 : 16,
                bottom: 7,
                left: 56,
                right: 25,
                borderColor: "transparent",
                showDetail: false,
                fillerColor: "#8799D648",
                backgroundColor: "#162338",
                handleSize: matchMedia("(pointer:coarse)").matches ? 26 : 19,
                dataBackground: {
                  lineStyle: { color: "#8799D6", opacity: 0.66 },
                  areaStyle: { color: "#8799D6", opacity: 0.14 },
                },
                selectedDataBackground: {
                  lineStyle: { color: "#C3CDDD", opacity: 0.84 },
                  areaStyle: { color: "#8799D6", opacity: 0.32 },
                },
                emphasis: {
                  handleStyle: { color: "#E4AF61", borderColor: "#E4AF61" },
                },
                handleStyle: { color: "#AFBEE4", borderColor: "#AFBEE4" },
                brushSelect: false,
                moveHandleSize: 0,
              },
            ]
          : [],
      series: bars,
    },
    label,
  );
  graph.on("datazoom", () => {
    const z = graph.getOption().dataZoom[0];
    const first = Math.round((z.start / 100) * (years.length - 1)),
      last = Math.round((z.end / 100) * (years.length - 1));
    setYears(Number(years[first]), Number(years[last]));
  });
}
function empty(el) {
  el.innerHTML =
    '<div class="inset muted">No reported values in this view. Try another year, widen the date range, or turn off strict pairing.</div>';
}
