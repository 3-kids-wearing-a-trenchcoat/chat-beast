// Shows the images the beast sends, from the bottom layer to the top, where the beast stands.
// With ?closeup, as in the admin GUI's preview, the beast fills the page instead, without vote meters.
// With ?placing, as in its Position tab, hidden vote meters show an example.

import { showMeters } from "./meter.js";

const RECONNECT_MS = 1000;
const OPTIONS = new URLSearchParams(location.search);
const CLOSEUP = OPTIONS.has("closeup");
const PLACING = OPTIONS.has("placing");
const beast = document.getElementById("beast");
let latest = 0;
let placed;
let shown;

async function show(urls) {
  if (String(urls) === shown) return; // Only the votes changed.
  shown = String(urls);
  const current = ++latest;
  const images = urls.map((url) => Object.assign(new Image(), { src: url, alt: "" }));
  // Load the images first, so the beast never disappears in between.
  const loaded = await Promise.allSettled(images.map((image) => image.decode()));
  if (current !== latest) return; // A newer picture arrived meanwhile.
  beast.replaceChildren(...images.filter((_, i) => loaded[i].status === "fulfilled"));
}

function place(placement) {
  // Votes come in all the time, so only a real change may undo a drag in the admin GUI.
  if (JSON.stringify(placement) === placed) return;
  placed = JSON.stringify(placement);
  const { height_percent, x_percent, y_percent } = placement;
  beast.style.setProperty("--height", CLOSEUP ? 100 : height_percent);
  beast.style.setProperty("--x", CLOSEUP ? 50 : x_percent);
  beast.style.setProperty("--y", CLOSEUP ? 50 : y_percent);
}

function connect() {
  const socket = new WebSocket(`ws://${location.host}/beast/state`);
  socket.onmessage = (message) => {
    const { images, placement, meters } = JSON.parse(message.data);
    place(placement);
    show(images);
    if (!CLOSEUP) showMeters(document.body, meters, PLACING);
  };
  // Keep the last picture while Chat Beast is closed or restarting.
  socket.onclose = () => {
    shown = undefined; // An image that couldn't load gets another chance.
    setTimeout(connect, RECONNECT_MS);
  };
}

connect();
