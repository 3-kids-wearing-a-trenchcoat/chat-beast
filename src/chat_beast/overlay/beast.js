// Shows the images the beast sends, from the bottom layer to the top.

const RECONNECT_MS = 1000;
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

function connect() {
  const socket = new WebSocket(`ws://${location.host}/beast/state`);
  socket.onmessage = (message) => show(JSON.parse(message.data).images);
  // Keep the last picture while Chat Beast is closed or restarting.
  socket.onclose = () => setTimeout(connect, RECONNECT_MS);
}

connect();
