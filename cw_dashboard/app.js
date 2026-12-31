"use strict";
const $ = (id) => document.getElementById(id);
const fmt = (n) => n.toLocaleString("en-US");
const sum = (files) => files.reduce((a, f) => a + f.bytes, 0);
const tokens = (files) => Math.ceil(sum(files) / 4);
const colors = [
  "#6552dc",
  "#3872ce",
  "#17857e",
  "#9660cd",
  "#ad536f",
  "#487599",
  "#5160b3",
  "#73758c",
];
const session = location.hash.slice(1);
const pageSize = 40;
let data,
  files = [],
  picked = new Set(),
  page = 0,
  folderMode = false,
  sort = "tokens",
  ascending = false,
  busy = false;
let groups = [],
  current = [],
  snapshot = "";
function element(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
}
function error(message = "") {
  $("error").textContent = message;
  $("error").hidden = !message;
}
async function request(path, body = {}) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Session": session },
    body: JSON.stringify(body),
  });
  const result = await response.json();
  if (!response.ok)
    throw new Error(result.error || "Unable to load the repository.");
  return result;
}
function limit() {
  return $("limit").validity.valid && $("limit").valueAsNumber > 0
    ? $("limit").valueAsNumber
    : 0;
}
function flagged(f) {
  return f.flags.length || f.duplicate_of;
}
function selectable(f) {
  return !f.sensitive && !f.invalid_utf8;
}
function mark(list, value) {
  for (const f of list)
    if (selectable(f)) {
      if (value) picked.add(f.path);
      else picked.delete(f.path);
    }
  update();
}
function groupBy(key) {
  const map = new Map();
  for (const f of files) {
    if (!map.has(f[key]))
      map.set(f[key], { name: f[key], files: [], bytes: 0 });
    const group = map.get(f[key]);
    group.files.push(f);
    group.bytes += f.bytes;
  }
  return [...map.values()].sort((a, b) => b.bytes - a.bytes);
}
function compact(list, n) {
  if (list.length <= n) return list;
  const rest = list.slice(n - 1).flatMap((g) => g.files);
  return [
    ...list.slice(0, n - 1),
    {
      name: "Remaining " + (list.length - n + 1),
      files: rest,
      bytes: sum(rest),
    },
  ];
}
function distribution() {
  $("legend").replaceChildren();
  $("stack").replaceChildren();
  const total = sum(files);
  compact(groupBy("language"), 8).forEach((g, i) => {
    const block = element("i"),
      label = element("span");
    block.style.background = colors[i];
    label.append(
      block.cloneNode(),
      document.createTextNode(g.name),
      element("b", ((100 * g.bytes) / (total || 1)).toFixed(1) + "%"),
    );
    block.style.flex = g.bytes + " 1 0%";
    block.title = g.name + " · " + fmt(tokens(g.files)) + " tokens";
    $("stack").append(block);
    $("legend").append(label);
  });
}
function caption() {
  $("caption").textContent =
    "Tile area shows file size. Click to change selection. Dimmed tiles are excluded.";
}
function drawMap() {
  const map = $("map");
  map.replaceChildren();
  const items = compact(
    groupBy(folderMode ? "folder" : "path").filter((g) => g.bytes),
    map.clientWidth < 500 ? 7 : 12,
  );
  groups = [];
  if (!items.length) {
    map.textContent = "No non-empty tracked text files in this scope.";
    return;
  }
  function split(list, x, y, w, h) {
    if (list.length === 1) {
      const group = list[0],
        tile = element("button"),
        name = group.name;
      const label =
        name === "." ? "Root" : folderMode ? name : name.split("/").pop();
      tile.className =
        "tile" +
        (w < 88 || h < 65 ? " small" : "") +
        (w < 42 || h < 30 ? " tiny" : "");
      const color = colors[groups.length % colors.length];
      Object.assign(tile.style, {
        left: x + "px",
        top: y + "px",
        width: w + "px",
        height: h + "px",
        background:
          "linear-gradient(130deg," +
          color +
          "," +
          color +
          " 56%,color-mix(in srgb," +
          color +
          " 86%,black))",
      });
      tile.append(
        element("b", label),
        element("span", fmt(tokens(group.files)) + " tok"),
      );
      tile.title = name + " · " + fmt(tokens(group.files)) + " tokens";
      tile.setAttribute("aria-label", tile.title);
      const available = group.files.filter(selectable);
      tile.disabled = !available.length;
      tile.onclick = () =>
        mark(available, !available.every((f) => picked.has(f.path)));
      tile.onmouseenter = tile.onfocus = () => {
        $("caption").textContent =
          tile.title + (tile.disabled ? " · Protected" : "");
      };
      tile.onmouseleave = tile.onblur = caption;
      groups.push({ tile, available });
      map.append(tile);
      return;
    }
    const total = sum(list);
    let partial = 0,
      k = 0;
    do {
      partial += list[k++].bytes;
    } while (k < list.length - 1 && partial + list[k].bytes / 2 < total / 2);
    const fraction = partial / total;
    if (w >= h) {
      split(list.slice(0, k), x, y, w * fraction, h);
      split(list.slice(k), x + w * fraction, y, w * (1 - fraction), h);
    } else {
      split(list.slice(0, k), x, y, w, h * fraction);
      split(list.slice(k), x, y + h * fraction, w, h * (1 - fraction));
    }
  }
  split(items, 0, 0, map.clientWidth, map.clientHeight);
  highlight();
}
function highlight() {
  for (const { tile, available } of groups) {
    const n = available.filter((f) => picked.has(f.path)).length;
    tile.setAttribute(
      "aria-pressed",
      !n ? "false" : n === available.length ? "true" : "mixed",
    );
  }
}
function table() {
  const q = $("search").value.toLowerCase(),
    filter = $("filter").value;
  current = files.filter(
    (f) =>
      f.path.toLowerCase().includes(q) &&
      (!filter ||
        (filter === "selected" && picked.has(f.path)) ||
        (filter === "flagged" && flagged(f)) ||
        (filter === "duplicates" && f.duplicate_of) ||
        (filter === "private" && f.sensitive)),
  );
  if (sort === "name") current.sort((a, b) => a.path.localeCompare(b.path));
  if ((sort === "name" && !ascending) || (sort === "tokens" && ascending))
    current.reverse();
  page = Math.min(page, Math.max(0, Math.ceil(current.length / pageSize) - 1));
  const start = page * pageSize,
    subset = current.slice(start, start + pageSize);
  const eligible = current.filter(selectable),
    count = eligible.filter((f) => picked.has(f.path)).length;
  $("all").disabled = !eligible.length;
  $("all").checked = count > 0 && count === eligible.length;
  $("all").indeterminate = count > 0 && count < eligible.length;
  $("body").replaceChildren();
  for (const f of subset) {
    const tr = element("tr"),
      td = element("td"),
      cb = element("input");
    cb.type = "checkbox";
    cb.checked = picked.has(f.path);
    cb.disabled = !selectable(f);
    cb.setAttribute("aria-label", f.path);
    cb.onchange = () => {
      const index = tr.sectionRowIndex;
      mark([f], cb.checked);
      const inputs = [...$("body").querySelectorAll("input")];
      const target =
        inputs.find((el) => el.getAttribute("aria-label") === f.path) ||
        inputs.slice(index).find((el) => !el.disabled) ||
        inputs.slice(0, index).reverse().find((el) => !el.disabled) ||
        $("filter");
      target.focus({ preventScroll: true });
    };
    td.append(cb);
    const message = f.invalid_utf8
      ? "Non-UTF-8"
      : f.sensitive
        ? "Protected · review locally"
        : f.duplicate_of
          ? "Copy of " + f.duplicate_of
          : f.flags.join(", ") || "—";
    tr.append(
      td,
      element("td", f.path),
      element("td", f.language),
      element("td", message),
      element("td", fmt(f.tokens)),
    );
    $("body").append(tr);
  }
  $("range").textContent = current.length
    ? start + 1 + "–" + (start + subset.length) + " of " + fmt(current.length)
    : "No matching files";
  $("prev").disabled = page === 0;
  $("next").disabled = start + pageSize >= current.length;
}
let plan = null, previous = null, generation = 0;
const taskHint = $("taskStatus").textContent;
function resetPlan() {
  generation++;
  plan = null;
  $("apply").hidden = $("why").hidden = true;
  $("reasons").replaceChildren();
  $("taskStatus").textContent = taskHint;
}
$("task").oninput = resetPlan;
$("taskForm").onsubmit = async (event) => {
  event.preventDefault();
  if (busy || !limit() || !data) return;
  resetPlan();
  const ticket = generation, budget = limit();
  const task = $("task").value.trim();
  busy = true;
  metrics();
  $("refresh").disabled = true;
  $("taskStatus").textContent = "Matching files locally…";
  try {
    const { matches } = await request("/recommend", { revision: data.revision, task });
    if (ticket !== generation) return;
    const byPath = new Map(files.map(f => [f.path, f]));
    const previewLimit = 16 * 1024 * 1024;
    const cap = Math.min(budget * 4, previewLimit);
    const next = new Set();
    let used = 0, skipped = 0;
    for (const { path, reasons } of matches) {
      const f = byPath.get(path);
      if (!f || !selectable(f) || f.flags.length) continue;
      const combined = used + f.bundle_bytes;
      const fits = combined <= cap;
      const shortfall = Math.ceil(combined / 4) - budget;
      const verdict = fits ? "Fits"
        : combined > previewLimit ? "Exceeds the 16 MiB preview limit at this step"
        : fmt(shortfall) + (shortfall === 1 ? " token" : " tokens") + " over budget at this step";
      if (fits) {
        next.add(path);
        used += f.bundle_bytes;
      } else skipped++;
      const item = element("li");
      item.append(element("strong", path), " · ", verdict,
        " · ", fmt(Math.ceil(f.bundle_bytes / 4)) + " Markdown tokens on its own",
        " · ", reasons.join(" · "));
      $("reasons").append(item);
    }
    $("why").hidden = !matches.length;
    $("why").open = !next.size;
    const result = next.size
      ? fmt(next.size) + " suggested · " + fmt(Math.ceil(used / 4)) + " estimated tokens with Markdown"
      : matches.length ? "No matches fit. Check the limits below or pick files manually."
      : "No eligible matches. Try a filename or function name. Your selection is unchanged.";
    $("taskStatus").textContent = result + (skipped ? " · " + fmt(skipped) + " omitted for space" : "")
      + (budget * 4 > cap ? " · 16 MiB preview limit" : "");
    plan = next;
    $("apply").hidden = !next.size;
  } catch (e) {
    if (ticket === generation) $("taskStatus").textContent = e.message;
  } finally {
    busy = false;
    $("refresh").disabled = false;
    metrics();
  }
};
$("apply").onclick = () => {
  if (!plan?.size || busy) return;
  previous = picked;
  picked = new Set(plan);
  $("undo").hidden = false;
  $("apply").hidden = true;
  $("taskStatus").textContent = "Suggestions applied across all files. Review the bundle in Preview & export.";
  update();
  $("undo").focus({ preventScroll: true });
};
$("undo").onclick = () => {
  if (!previous || busy) return;
  picked = previous;
  previous = null;
  $("undo").hidden = true;
  resetPlan();
  update();
  $("match").focus({ preventScroll: true });
};

function metrics() {
  const chosen = files.filter((f) => picked.has(f.path));
  const raw = tokens(chosen),
    t = Math.ceil(chosen.reduce((s, f) => s + f.bundle_bytes, 0) / 4),
    all = tokens(files),
    budget = limit(),
    pct = budget ? (100 * t) / budget : 0;
  $("ring").style.setProperty("--used", Math.min(100, pct) + "%");
  $("ring").style.setProperty(
    "--tone",
    pct > 100 ? "var(--danger)" : "var(--accent)",
  );
  $("percent").textContent = !budget
    ? "—"
    : pct > 999
      ? "999%+"
      : Math.round(pct) + "%";
  $("room").textContent = !budget
    ? "Enter a valid budget"
    : fmt(Math.abs(budget - t)) + (t > budget ? " over budget" : " remaining");
  $("room").classList.toggle("over", t > budget);
  $("selected").textContent = fmt(t);
  $("before").textContent = fmt(all);
  $("after").textContent = fmt(raw);
  $("fill").style.width = (all ? (100 * raw) / all : 0) + "%";
  $("saved").textContent = fmt(all - raw) + " tokens removed";
  $("picked").textContent = fmt(chosen.length) + " selected";
  $("match").disabled = busy || !budget || !data;
  $("undo").disabled = busy;
  $("apply").disabled = busy;
  $("preview").disabled = busy || !chosen.length || !budget;
  $("cleanup").disabled = !chosen.some(flagged);
  $("fit").disabled = !budget || !chosen.length;
}
function update() {
  highlight();
  metrics();
  table();
}
async function refresh() {
  resetPlan();
  previous = null;
  $("undo").hidden = true;
  busy = true;
  $("refresh").disabled = true;
  metrics();
  error();
  try {
    const next = await request("/scan");
    if (!data) $("limit").value = next.budget;
    const old = new Set(files.map((f) => f.path));
    files = next.files;
    picked = new Set(
      files
        .filter(
          (f) =>
            selectable(f) &&
            (picked.has(f.path) || (!old.has(f.path) && !data)),
        )
        .map((f) => f.path),
    );
    data = next;
    $("repo").textContent = data.name;
    $("status").textContent =
      fmt(files.length) +
      " tracked text files · " +
      (data.skipped + data.ignored) +
      " skipped or ignored · " +
      data.ms +
      " ms · " +
      fmt(data.cached) +
      " cached";
    $("total").textContent = fmt(tokens(files));
    $("count").textContent = fmt(files.length) + " files";
    const flaggedFiles = files.filter(flagged),
      protectedCount = files.filter((f) => f.sensitive).length;
    $("tips").textContent =
      (flaggedFiles.length
        ? fmt(flaggedFiles.length) +
          " generated, vendor or duplicate candidates account for " +
          fmt(tokens(flaggedFiles)) +
          " tokens. Review before removing."
        : "No generated files or exact duplicates detected.") +
      " " +
      protectedCount +
      " potentially sensitive files blocked. " +
      files.filter((f) => f.invalid_utf8).length +
      " non-UTF-8 files unavailable.";
    distribution();
    drawMap();
    caption();
    update();
  } catch (e) {
    error(e.message);
    $("status").textContent = "Scan failed. Check the terminal and refresh.";
  } finally {
    busy = false;
    $("refresh").disabled = false;
    metrics();
  }
}
$("refresh").onclick = refresh;
$("cleanup").onclick = () => mark(files.filter(flagged), false);
$("fit").onclick = () => {
  let remaining = limit() * 4;
  const next = new Set();
  for (const f of files
    .filter((f) => picked.has(f.path) && !flagged(f))
    .sort((a, b) => a.bundle_bytes - b.bundle_bytes)) {
    const estimate = f.bundle_bytes;
    if (estimate <= remaining) {
      next.add(f.path);
      remaining -= estimate;
    }
  }
  picked = next;
  update();
  $("caption").textContent =
    "Kept smaller unflagged files first. Preview checks the final Markdown size.";
};
$("fit").title =
  "Keep smaller unflagged files first, allowing for Markdown headings";
$("all").onchange = () => mark(current, $("all").checked);
$("limit").oninput = () => { resetPlan(); metrics(); };
$("search").oninput = $("filter").onchange = () => {
  page = 0;
  table();
};
$("prev").onclick = () => {
  page--;
  table();
};
$("next").onclick = () => {
  page++;
  table();
};
for (const name of ["files", "folders"])
  $(name).onclick = () => {
    folderMode = name === "folders";
    $("folders").setAttribute("aria-pressed", String(folderMode));
    $("files").setAttribute("aria-pressed", String(!folderMode));
    drawMap();
    caption();
  };
for (const key of ["name", "tokens"])
  $(key === "name" ? "sortName" : "sortTokens").onclick = () => {
    ascending = sort === key ? !ascending : key === "name";
    sort = key;
    page = 0;
    $("sortName").textContent =
      "File path" + (key === "name" ? (ascending ? " ↑" : " ↓") : "");
    $("sortTokens").textContent =
      "Tokens" + (key === "tokens" ? (ascending ? " ↑" : " ↓") : "");
    table();
  };
$("theme").onclick = () => document.documentElement.classList.toggle("dark");
$("preview").onclick = async () => {
  busy = true;
  metrics();
  error();
  const budget = limit(),
    revision = data.revision,
    paths = files.filter((f) => picked.has(f.path)).map((f) => f.path);
  $("refresh").disabled = true;
  try {
    const result = await request("/preview", { revision, paths });
    snapshot = result.markdown;
    const over = result.tokens > budget;
    $("summary").textContent =
      fmt(paths.length) +
      " files · " +
      fmt(result.tokens) +
      " estimated tokens with Markdown" +
      (over
        ? " · " +
          fmt(result.tokens - budget) +
          " over budget. Reduce selection or raise the budget."
        : "");
    $("summary").classList.toggle("over", over);
    $("download").disabled = over;
    $("source").textContent = snapshot;
    $("dialog").showModal();
  } catch (e) {
    error(e.message);
  } finally {
    busy = false;
    $("refresh").disabled = false;
    metrics();
  }
};
$("download").onclick = () => {
  const url = URL.createObjectURL(
    new Blob([snapshot], { type: "text/markdown;charset=utf-8" }),
  );
  const link = element("a");
  link.href = url;
  link.download = "context.md";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
};
$("close").onclick = () => $("dialog").close();
$("dialog").onclose = () => {
  snapshot = "";
  $("source").textContent = "";
  $("preview").focus({ preventScroll: true });
};
new ResizeObserver(drawMap).observe($("map"));
refresh();
