// The whole screen, showing the real overlay. The beast and the vote meters can be dragged on it: until
// they're released, they only move here. Then "place" is emitted with the new position (ADR 0025), and
// with the meter's trait if it's a meter (ADR 0029).

const clamp = (value, most) => Math.min(Math.max(value, 0), Math.max(most, 0));
const percent = (part, whole) => Math.round((part / whole) * 1000) / 10;

export default {
  template: `
    <div class="stage">
      <iframe ref="screen" src="/beast?placing" title="The whole screen"></iframe>
      <div
        ref="cover"
        class="cover"
        :class="{ over, dragging: grip }"
        @pointerdown="grab"
        @pointermove="move"
        @pointerup="release"
        @pointercancel="grip = null"
      ></div>
    </div>
  `,
  data: () => ({ grip: null, over: false, position: null }),
  methods: {
    beast() {
      return this.$refs.screen.contentDocument?.getElementById("beast");
    },
    meters() {
      return [...(this.$refs.screen.contentDocument?.querySelectorAll(".meter") ?? [])];
    },
    // Where the pointer is on the screen, and the item under it. Meters are in front of the beast.
    find(event) {
      const cover = this.$refs.cover.getBoundingClientRect();
      const [x, y] = [event.clientX - cover.left, event.clientY - cover.top];
      const item = [...this.meters(), this.beast()].find((item) => {
        const box = item?.getBoundingClientRect();
        return box && x >= box.left && x <= box.right && y >= box.top && y <= box.bottom;
      });
      return { cover, x, y, item };
    },
    grab(event) {
      const { x, y, item } = this.find(event);
      if (!item || event.button !== 0) return;
      const box = item.getBoundingClientRect();
      this.$refs.cover.setPointerCapture(event.pointerId);
      this.grip = { item, x: x - box.left, y: y - box.top };
      this.position = null;
    },
    move(event) {
      const { cover, x, y, item } = this.find(event);
      this.over = Boolean(item);
      if (!this.grip) return;
      const box = this.grip.item.getBoundingClientRect();
      // The room it has to move. Along an axis without any, its position doesn't matter.
      const room = { x: cover.width - box.width, y: cover.height - box.height };
      this.position ??= {};
      for (const [axis, pointer] of Object.entries({ x, y })) {
        if (room[axis] < 1) continue;
        const part = clamp(pointer - this.grip[axis], room[axis]);
        this.position[`${axis}_percent`] = percent(part, room[axis]);
        this.grip.item.style.setProperty(`--${axis}`, this.position[`${axis}_percent`]);
      }
    },
    release() {
      if (this.grip && this.position) {
        this.$emit("place", { ...this.position, trait: this.grip.item.dataset.trait ?? null });
      }
      this.grip = null;
    },
    resize(size, trait) {
      const meter = this.meters().find((item) => item.dataset.trait === trait);
      if (trait === null) this.beast()?.style.setProperty("--height", size);
      else meter?.style.setProperty("--width", size);
    },
  },
};
