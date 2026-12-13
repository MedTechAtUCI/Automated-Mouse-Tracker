"use strict";

const columns = "event_id,object_id,timestamp_ms,duration_s";
const byId = id => document.getElementById(id);
const video = byId("video");
const filter = byId("object-filter");
const scores = { Human: null, Model: null };
const errors = new Map();
let videoUrl;

function parseScores(text) {
  const [header, ...lines] = text.trim().split(/\r?\n/);
  if (header !== columns) throw new Error("Expected the interaction event CSV format.");
  const ids = new Set();
  return lines.flatMap((line, index) => {
    if (!line.trim()) return [];
    const match = /^(\d+),(?:"((?:[^"]|"")*)"|([^",]+)),(\d+),([^,]+)$/.exec(line);
    if (!match) throw new Error(`Invalid CSV row ${index + 2}.`);
    const [, rawId, quotedObject, plainObject, rawTime, rawDuration] = match;
    const id = Number(rawId);
    const object = (quotedObject?.replaceAll('""', '"') ?? plainObject).trim();
    const timestamp = Number(rawTime);
    const duration = Number(rawDuration);
    if (!Number.isSafeInteger(id) || id < 1 || ids.has(id) || !object ||
        !Number.isSafeInteger(timestamp) || !rawDuration.trim() ||
        !Number.isFinite(duration) || duration < 0) {
      throw new Error(`Invalid event on CSV row ${index + 2}.`);
    }
    ids.add(id);
    return [{ object, timestamp, duration }];
  });
}

function addRow(table, cells, label = false) {
  const row = table.insertRow();
  for (const [index, value] of cells.entries()) {
    const cell = document.createElement(label && index === 0 ? "th" : "td");
    if (label && index === 0) cell.scope = "row";
    cell.append(value);
    row.append(cell);
  }
}

function render() {
  const events = Object.entries(scores).flatMap(([source, rows]) =>
    (rows ?? []).map(event => ({ ...event, source }))
  ).sort((a, b) => a.timestamp - b.timestamp);
  const objects = [...new Set(events.map(event => event.object))].sort();
  const selected = filter.value;
  filter.replaceChildren(new Option("All objects", ""));
  for (const object of objects) filter.add(new Option(object, object));
  if (objects.includes(selected)) filter.value = selected;

  const counts = byId("counts");
  counts.replaceChildren();
  const count = (source, object) => scores[source]?.filter(event => event.object === object).length;
  const display = value => String(value ?? "—");
  function appendCounts(label, human, model) {
    const difference = human === undefined || model === undefined ? undefined : model - human;
    addRow(counts, [label, display(human), display(model), display(difference)], true);
  }
  for (const object of objects) appendCounts(object, count("Human", object), count("Model", object));
  if (scores.Human || scores.Model) appendCounts("Total", scores.Human?.length, scores.Model?.length);

  const log = byId("events");
  log.replaceChildren();
  for (const event of events) {
    if (filter.value && filter.value !== event.object) continue;
    const time = (event.timestamp / 1000).toFixed(3);
    let timestamp = time;
    if (video.readyState >= 1 && event.timestamp / 1000 < video.duration) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "timestamp";
      button.textContent = time;
      button.setAttribute("aria-label", `Seek to ${time} seconds`);
      button.onclick = () => { video.currentTime = event.timestamp / 1000; };
      timestamp = button;
    }
    addRow(log, [timestamp, event.object, event.source, String(event.duration)]);
  }

  byId("status").textContent = errors.size ? [...errors.values()].join(" ") :
    scores.Human && scores.Model ? "Human and model scores loaded." :
    scores.Human ? "Human scores loaded. Add model scores to compare counts." :
    scores.Model ? "Model scores loaded. Add human scores to compare counts." :
    "Choose a score CSV to begin.";
}

for (const source of Object.keys(scores)) {
  const input = byId(source.toLowerCase());
  input.addEventListener("change", async () => {
    const file = input.files[0];
    try {
      const rows = file ? parseScores(await file.text()) : null;
      if (input.files[0] !== file) return;
      scores[source] = rows;
      errors.delete(source);
    } catch (error) {
      if (input.files[0] !== file) return;
      scores[source] = null;
      errors.set(source, `${source} scores: ${error.message}`);
    }
    render();
  });
}

byId("video-file").addEventListener("change", event => {
  if (videoUrl) URL.revokeObjectURL(videoUrl);
  const file = event.target.files[0];
  videoUrl = file ? URL.createObjectURL(file) : undefined;
  video.hidden = !file;
  if (videoUrl) video.src = videoUrl;
  else video.removeAttribute("src");
  byId("video-status").textContent = "";
  video.load();
  render();
});
video.addEventListener("loadedmetadata", render);
video.addEventListener("error", () => {
  byId("video-status").textContent = "This browser could not play the selected video.";
});
filter.addEventListener("change", render);
render();
