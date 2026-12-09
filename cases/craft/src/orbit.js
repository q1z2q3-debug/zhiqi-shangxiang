// 零依赖轨道控制器：鼠标 / 触屏拖拽 360° 旋转、滚轮 / 双指缩放、惯性、自动旋转
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

export class Orbit {
  constructor(canvas, target = [0, 1.43, 0]) {
    this.target = target;
    this.az = -0.38; this.polar = 1.34; this.dist = 7.4;
    this.auto = true; this.lastInteract = -1e9; this.velA = 0; this.velP = 0;
    this.pointers = new Map(); this.pinch = 0;
    const now = () => performance.now();

    canvas.addEventListener("pointerdown", e => {
      canvas.setPointerCapture(e.pointerId);
      this.pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
      this.lastInteract = now(); this.velA = this.velP = 0;
      if (this.pointers.size === 2) this.pinch = this._pinchDist();
    });
    canvas.addEventListener("pointermove", e => {
      const p = this.pointers.get(e.pointerId);
      if (!p) return;
      const dx = e.clientX - p.x, dy = e.clientY - p.y;
      p.x = e.clientX; p.y = e.clientY;
      this.lastInteract = now();
      if (this.pointers.size === 1) {
        this.az -= dx * 0.0065;
        this.polar = clamp(this.polar - dy * 0.0065, 0.16, Math.PI - 0.16);
        this.velA = -dx * 0.0019; this.velP = -dy * 0.0019;
      } else if (this.pointers.size === 2) {
        const d = this._pinchDist();
        if (this.pinch > 0 && d > 0) this.dist = clamp(this.dist * (this.pinch / d), 3.2, 14);
        this.pinch = d;
      }
    });
    const up = e => {
      this.pointers.delete(e.pointerId);
      this.pinch = this.pointers.size === 2 ? this._pinchDist() : 0;
      this.lastInteract = now();
    };
    canvas.addEventListener("pointerup", up);
    canvas.addEventListener("pointercancel", up);
    canvas.addEventListener("wheel", e => {
      e.preventDefault();
      this.dist = clamp(this.dist * Math.exp(e.deltaY * 0.0011), 3.2, 14);
      this.lastInteract = now();
    }, { passive: false });
    canvas.addEventListener("dblclick", () => this.reset());
    window.addEventListener("keydown", e => {
      if (["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "+", "-", "r", "R"].includes(e.key)) e.preventDefault();
      this.lastInteract = now();
      if (e.key === "ArrowLeft") this.az -= 0.14;
      if (e.key === "ArrowRight") this.az += 0.14;
      if (e.key === "ArrowUp") this.polar = clamp(this.polar - 0.10, 0.16, Math.PI - 0.16);
      if (e.key === "ArrowDown") this.polar = clamp(this.polar + 0.10, 0.16, Math.PI - 0.16);
      if (e.key === "+" || e.key === "=") this.dist = clamp(this.dist * 0.90, 3.2, 14);
      if (e.key === "-") this.dist = clamp(this.dist * 1.10, 3.2, 14);
      if (e.key === "r" || e.key === "R") this.reset();
    });
  }

  _pinchDist() {
    const [a, b] = [...this.pointers.values()];
    return Math.hypot(a.x - b.x, a.y - b.y);
  }
  reset() { this.az = -0.38; this.polar = 1.34; this.dist = 7.4; this.velA = this.velP = 0; }
  update(dt) {
    this.az += this.velA; this.polar = clamp(this.polar + this.velP, 0.16, Math.PI - 0.16);
    this.velA *= 0.90; this.velP *= 0.90;
    if (this.auto && performance.now() - this.lastInteract > 2200) this.az += dt * 0.32;
  }
}
