// Draws the vote meters: one bar for each value that has votes, most votes first (ADR 0029).

const SAMPLE = [
  { value: "Example", votes: 12, current: true },
  { value: "Another", votes: 8, current: false },
  { value: "One more", votes: 2, current: false },
];

function element(className, ...children) {
  const created = document.createElement("div");
  created.className = className;
  created.append(...children);
  return created;
}

class Meter {
  constructor(trait) {
    this.rows = new Map();
    this.empty = element("empty", "No votes yet");
    this.element = element("meter", this.empty);
    this.element.dataset.trait = trait;
  }

  place(placement) {
    // Votes come in all the time, so only a real change may undo a drag in the admin GUI.
    const key = JSON.stringify(placement);
    if (key === this.placed) return;
    this.placed = key;
    this.element.style.setProperty("--width", placement.width_percent);
    this.element.style.setProperty("--x", placement.x_percent);
    this.element.style.setProperty("--y", placement.y_percent);
  }

  show(bars) {
    this.element.hidden = bars === null;
    if (bars === null) return;
    this.empty.hidden = bars.length > 0;
    const values = new Set(bars.map((bar) => bar.value));
    for (const [value, row] of this.rows) {
      if (values.has(value)) continue;
      row.element.remove();
      this.rows.delete(value);
    }
    bars.forEach((bar, index) => {
      const row = this.row(bar.value);
      // Moving the element itself would stop the bar's animation.
      row.element.style.order = index;
      row.element.classList.toggle("current", bar.current);
      row.element.style.setProperty("--share", bar.votes / bars[0].votes);
      row.votes.textContent = bar.votes;
    });
  }

  row(value) {
    if (!this.rows.has(value)) {
      const votes = element("votes");
      const row = element("bar", element("value", value), votes);
      this.rows.set(value, { element: row, votes });
      this.element.append(row);
    }
    return this.rows.get(value);
  }
}

const meters = new Map();

// With `placing`, hidden meters show an example, so that they can be placed.
export function showMeters(container, shown, placing) {
  const traits = new Set(shown.map((meter) => meter.trait));
  for (const [trait, meter] of meters) {
    if (traits.has(trait)) continue;
    meter.element.remove();
    meters.delete(trait);
  }
  for (const { trait, placement, bars } of shown) {
    if (!meters.has(trait)) {
      meters.set(trait, new Meter(trait));
      container.append(meters.get(trait).element);
    }
    const meter = meters.get(trait);
    meter.place(placement);
    meter.show(placing && !bars?.length ? SAMPLE : bars);
  }
}
