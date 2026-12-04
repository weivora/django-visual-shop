const dashboard = document.querySelector("#insights");
const period = document.querySelector("#period");
const loading = document.querySelector("#loading");
const report = document.querySelector("#report");
const canvas = document.querySelector("#trend");
const money = new Intl.NumberFormat("zh-CN", { style: "currency", currency: "CNY" });
const number = new Intl.NumberFormat("zh-CN");
let requestController;
let trend = [];

function addText(parent, tag, value) {
  const element = document.createElement(tag);
  element.textContent = value;
  parent.append(element);
  return element;
}

function drawTrend() {
  if (!trend.length || report.hidden) return;

  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  const scale = window.devicePixelRatio || 1;
  canvas.width = width * scale;
  canvas.height = height * scale;
  const ctx = canvas.getContext("2d");
  ctx.scale(scale, scale);
  ctx.font = "12px system-ui, sans-serif";

  const maxValue = Math.max(1, ...trend.map(({ value }) => Number(value)));
  const step = maxValue > 5 ? 10 ** Math.floor(Math.log10(maxValue / 4)) : 1;
  const tick = Math.ceil(maxValue / (4 * step)) * step;
  const top = 16;
  const left = Math.ceil(ctx.measureText(number.format(tick * 4)).width) + 18;
  const right = width - 16;
  const bottom = height - 36;
  const x = index => left + (right - left) * index / Math.max(1, trend.length - 1);
  const y = value => bottom - (bottom - top) * value / (tick * 4);

  ctx.textAlign = "right";
  ctx.textBaseline = "middle";
  for (let i = 0; i <= 4; i += 1) {
    const position = y(tick * i);
    ctx.fillStyle = "#5f695e";
    ctx.fillText(number.format(tick * i), left - 8, position);
    ctx.beginPath();
    ctx.moveTo(left, position);
    ctx.lineTo(right, position);
    ctx.strokeStyle = "#e0e5db";
    ctx.stroke();
  }

  const points = trend.map(({ value }, index) => [x(index), y(Number(value))]);
  ctx.beginPath();
  ctx.moveTo(left, bottom);
  points.forEach(([px, py]) => ctx.lineTo(px, py));
  ctx.lineTo(right, bottom);
  ctx.closePath();
  const gradient = ctx.createLinearGradient(0, top, 0, bottom);
  gradient.addColorStop(0, "#a4bb9f88");
  gradient.addColorStop(1, "#e7ede444");
  ctx.fillStyle = gradient;
  ctx.fill();

  ctx.beginPath();
  points.forEach(([px, py], index) => index ? ctx.lineTo(px, py) : ctx.moveTo(px, py));
  ctx.lineWidth = 2;
  ctx.strokeStyle = "#326148";
  ctx.stroke();

  const labelEvery = Math.ceil((trend.length - 1) / Math.max(1, Math.floor((right - left) / 65)));
  ctx.fillStyle = "#5f695e";
  ctx.textAlign = "center";
  trend.forEach(({ label }, index) => {
    const last = trend.length - 1;
    if (index === last || (index % labelEvery === 0 && index <= last - labelEvery)) {
      ctx.fillText(label, x(index), bottom + 20);
    }
  });
}

function showBars(id, rows, key, format) {
  const group = document.getElementById(id);
  group.replaceChildren();
  if (!rows.length) {
    addText(group, "p", "该周期暂无数据。").className = "muted";
    return;
  }
  const max = Math.max(1, ...rows.map(({ value }) => Number(value)));
  rows.forEach(row => {
    const item = group.appendChild(document.createElement("div"));
    const label = item.appendChild(document.createElement("div"));
    label.className = "bar-label";
    addText(label, "span", row[key]);
    addText(label, "strong", format(row.value));
    const bar = item.appendChild(document.createElement("progress"));
    bar.max = max;
    bar.value = Number(row.value);
    bar.setAttribute("aria-label", row[key]);
  });
}

function showReport(data) {
  document.querySelector("#revenue").textContent = money.format(data.summary.revenue);
  document.querySelector("#orders").textContent = number.format(data.summary.orders);
  document.querySelector("#units").textContent = number.format(data.summary.units);
  document.querySelector("#trend-note").textContent = data.summary.orders ? "" : "该周期暂无订单。";
  trend = data.trend;
  const table = document.querySelector("#trend-table");
  table.replaceChildren();
  trend.forEach(({ label, value }) => {
    const row = table.insertRow();
    row.insertCell().textContent = label;
    row.insertCell().textContent = money.format(value);
  });
  showBars("categories", data.categories, "category_name", value => money.format(value));
  showBars("top-products", data.top_products, "product_name", value => `${number.format(value)} 件`);
  report.hidden = false;
  drawTrend();
}

async function loadReport() {
  requestController?.abort();
  const controller = new AbortController();
  requestController = controller;
  loading.textContent = "正在加载数据…";
  report.hidden = true;
  try {
    const url = new URL(dashboard.dataset.url, window.location.href);
    url.searchParams.set("days", period.value);
    const response = await fetch(url, { signal: controller.signal });
    if (!response.ok) throw new Error("Failed to load dashboard");
    const data = await response.json();
    if (controller.signal.aborted) return;
    showReport(data);
    loading.textContent = "";
  } catch (error) {
    if (error.name !== "AbortError") loading.textContent = "数据加载失败，请刷新页面或切换统计周期后重试。";
  }
}

period.addEventListener("change", loadReport);
window.addEventListener("resize", drawTrend);
loadReport();
