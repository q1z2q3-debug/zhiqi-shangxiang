import { createRenderer } from "./renderer.js";
import { buildMeshes } from "./geometry.js";
import { Orbit } from "./orbit.js";
import { perspective, lookAt, eyeFromOrbit } from "./math.js";

const $ = id => document.getElementById(id);
const canvas = $("stage");
const renderer = createRenderer(canvas);
const orbit = new Orbit(canvas);
// 单文件版：轮廓与贴图直接内联，无需任何网络请求，双击 HTML 即可查看
const INLINE = !!window.__CERAMIC_INLINE__;
const PROFILE_URL = INLINE ? null : "./model/profile.json";
const TEX_URL = INLINE ? window.__CERAMIC_TEXTURE__ : "./assets/texture.jpg";
let mode = 0;
// 不同器物可注入自己的模式名（如「釉下青花 / 白釉素坯 / 结构线框」）
const MODES = window.__CERAMIC_MODES__ || ["贴图彩陶", "素胎泥模", "结构线框"];
let toastTimer = 0;

function toast(msg) {
  const el = $("toast");
  el.textContent = msg; el.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove("show"), 2200);
}
function download(href, name) {
  const a = document.createElement("a");
  a.href = href; a.download = name; document.body.appendChild(a); a.click(); a.remove();
}
function loadImage(src) {
  return new Promise((res, rej) => {
    const im = new Image();
    im.onload = () => res(im); im.onerror = () => rej(new Error("贴图加载失败: " + src));
    im.src = src;
  });
}

$("btn-auto").onclick = () => {
  orbit.auto = !orbit.auto;
  $("btn-auto").textContent = "自动旋转 " + (orbit.auto ? "开" : "关");
  $("btn-auto").classList.toggle("on", orbit.auto);
  toast(orbit.auto ? "已开启自动旋转" : "已暂停自动旋转");
};
$("btn-mode").onclick = () => {
  mode = (mode + 1) % 3;
  $("btn-mode").textContent = MODES[mode];
  toast("显示模式：" + MODES[mode]);
};
$("btn-reset").onclick = () => { orbit.reset(); toast("视角已复位"); };
$("btn-shot").onclick = () => { download(renderer.screenshot(), "ceramic-3d-view.png"); toast("已保存当前视角截图"); };
// 单文件离线版会省略这三个按钮（模型不在 HTML 内），绑定时做存在性判断
const bind = (id, fn) => { const el = $(id); if (el) el.onclick = fn; };
bind("btn-stl", () => { download("./model/ceramic_statue.stl", "ceramic_statue.stl"); toast("STL 实体已下载（可直接 3D 打印）"); });
bind("btn-glb", () => { download("./model/ceramic.glb", "ceramic.glb"); toast("GLB 已下载（含贴图）"); });
bind("btn-obj", () => {
  download("./model/ceramic_statue.obj", "ceramic_statue.obj");
  toast("OBJ 需与 .mtl 及 assets/texture.jpg 放同一目录");
});

async function init() {
  const [data, tex] = await Promise.all([
    INLINE ? Promise.resolve(window.__CERAMIC_PROFILE__)
           : fetch(PROFILE_URL).then(r => {
               if (!r.ok) throw new Error("profile.json 读取失败，请用 node server.js 启动");
               return r.json();
             }),
    loadImage(TEX_URL),
  ]);
  const meshes = buildMeshes(data);
  renderer.setMeshes(meshes);
  renderer.setTexture(tex);
  $("loading").remove();
  $("status").textContent =
    `${meshes.reduce((s, m) => s + m.indices.length / 3, 0).toLocaleString()} 面 · ` +
    `贴图 ${data.meta.texture_size[0]}×${data.meta.texture_size[1]} · 360° 可查看`;
  let last = performance.now();
  function loop(t) {
    const dt = Math.min(0.05, (t - last) / 1000); last = t;
    orbit.update(dt);
    const aspect = renderer.resize();
    const proj = perspective(34 * Math.PI / 180, aspect, 0.1, 60);
    const eye = eyeFromOrbit(orbit.az, orbit.polar, orbit.dist, orbit.target);
    renderer.render(proj, lookAt(eye, orbit.target), eye, mode);
    requestAnimationFrame(loop);
  }
  requestAnimationFrame(loop);
}
init().catch(e => { $("loading").textContent = "加载失败：" + e.message; console.error(e); });
