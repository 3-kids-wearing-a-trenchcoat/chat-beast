// Shows the images the beast sends, from the bottom layer to the top, where the beast stands.
// With ?closeup, as in the admin GUI's preview, the beast fills the page instead.

const RECONNECT_MS = 1000;
const CLOSEUP = new URLSearchParams(location.search).has("closeup");
const beast = document.getElementById("beast");
let latest = 0;

async function show(urls) {
  const current = ++latest;
  const images = urls.map((url) => Object.assign(new Image(), { src: url, alt: "" }));
  // Load the images first, so the beast never disappears in between.
  const loaded = await Promise.allSettled(images.map((image) => image.decode()));
  if (current !== latest) return; // A newer picture arrived meanwhile.
  beast.replaceChildren(...images.filter((_, i) => loaded[i].status === "fulfilled"));
}

function place({ height_percent, x_percent, y_percent }) {
  beast.style.setProperty("--height", CLOSEUP ? 100 : height_percent);
  beast.style.setProperty("--x", CLOSEUP ? 50 : x_percent);
  beast.style.setProperty("--y", CLOSEUP ? 50 : y_percent);
}

function connect() {
  const socket = new WebSocket(`ws://${location.host}/beast/state`);
  socket.onmessage = (message) => {
    const { images, placement } = JSON.parse(message.data);
    place(placement);
    show(images);
  };
  // Keep the last picture while Chat Beast is closed or restarting.
  socket.onclose = () => setTimeout(connect, RECONNECT_MS);
}

connect();
