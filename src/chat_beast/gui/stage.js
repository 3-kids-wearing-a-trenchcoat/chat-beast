// The whole screen, showing the real overlay. The beast can be dragged on it: until it's released, it
// only moves here. Then "place" is emitted with its new position (ADR 0025).

const clamp = (value, most) => Math.min(Math.max(value, 0), Math.max(most, 0));
const percent = (part, whole) => Math.round((part / whole) * 1000) / 10;

export default {
  template: `
    <div class="stage">
      <iframe ref="screen" src="/beast" title="The whole screen"></iframe>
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
    // Where the pointer is on the screen, and the beast's box if it's under it.
    find(event) {
      const cover = this.$refs.cover.getBoundingClientRect();
      const [x, y] = [event.clientX - cover.left, event.clientY - cover.top];
      const box = this.beast()?.getBoundingClientRect();
      const hit = box && x >= box.left && x <= box.right && y >= box.top && y <= box.bottom;
      return { cover, x, y, box, hit };
    },
    grab(event) {
      const { x, y, box, hit } = this.find(event);
      if (!hit || event.button !== 0) return;
      this.$refs.cover.setPointerCapture(event.pointerId);
      this.grip = { x: x - box.left, y: y - box.top };
      this.position = null;
    },
    move(event) {
      const { cover, x, y, box, hit } = this.find(event);
      this.over = hit;
      if (!this.grip) return;
      // The room it has to move. Along an axis without any, its position doesn't matter.
      const room = { x: cover.width - box.width, y: cover.height - box.height };
      this.position ??= {};
      for (const [axis, pointer] of Object.entries({ x, y })) {
        if (room[axis] < 1) continue;
        const part = clamp(pointer - this.grip[axis], room[axis]);
        this.position[`${axis}_percent`] = percent(part, room[axis]);
        this.beast().style.setProperty(`--${axis}`, this.position[`${axis}_percent`]);
      }
    },
    release() {
      if (this.grip && this.position) this.$emit("place", { ...this.position });
      this.grip = null;
    },
    resize(height) {
      this.beast()?.style.setProperty("--height", height);
    },
  },
};
