// 零依赖 WebGL1 渲染器：Phong 光照 + 环带贴图 + 径向背景 + 线框 + 截图
const VS = `
precision highp float;
precision highp int;
attribute vec3 aPosition;
attribute vec3 aNormal;
attribute vec2 aUv;
attribute float aMix;
uniform mat4 uProj, uView;
uniform int uLine;
varying vec3 vN, vW;
varying vec2 vUv;
varying float vMix;
void main(){
  vN = aNormal; vUv = aUv; vMix = aMix; vW = aPosition;
  vec4 cp = uProj * uView * vec4(aPosition, 1.0);
  if (uLine == 1) cp.z -= 0.0016 * cp.w;
  gl_Position = cp;
}`;

const FS = `
precision highp float;
precision highp int;
uniform vec3 uEye, uBaseColor;
uniform sampler2D uTex;
uniform int uUseTex, uMode, uLine;
varying vec3 vN, vW;
varying vec2 vUv;
varying float vMix;
void main(){
  vec3 N = normalize(vN);
  vec3 base = uBaseColor;
  if (uUseTex == 1 && uMode == 0) {
    // 口沿顶面 / 内壁 / 内腔底 / 底座圆盘这些接近水平的封口面，
    // 若仍按角度 u 采样环带贴图，俯视时会被拉成放射状楔形和同心条纹。
    // 这些面按 u=0.5 取一列纯色即可：真实器物的口沿内壁本就是素色。
    float horiz = smoothstep(0.88, 0.98, abs(N.y));
    vec3 t = texture2D(uTex, vec2(mix(vUv.x, 0.5, horiz), clamp(vUv.y, 0.0, 1.0))).rgb;
    base = mix(uBaseColor, t, clamp(vMix, 0.0, 1.0));
  }
  if (uLine == 1) base = vec3(0.88, 0.70, 0.36);
  vec3 L1 = normalize(vec3(0.55, 0.82, 0.95));
  vec3 L2 = normalize(vec3(-0.75, 0.35, -0.50));
  vec3 V  = normalize(uEye - vW);
  vec3 H  = normalize(L1 + V);
  float d1 = max(dot(N, L1), 0.0);
  float d2 = max(dot(N, L2), 0.0);
  float spec = pow(max(dot(N, H), 0.0), 26.0) * 0.16;
  float fres = pow(1.0 - max(dot(N, V), 0.0), 3.0) * 0.10;
  float shade = 0.30 + 0.78 * d1 + 0.20 * d2;
  vec3 col = base * shade + vec3(spec + fres);
  gl_FragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}`;

const BG_VS = `
attribute vec2 aPos;
varying vec2 vUv;
void main(){ vUv = aPos * 0.5 + 0.5; gl_Position = vec4(aPos, 0.0, 1.0); }`;

const BG_FS = `
precision highp float;
varying vec2 vUv;
void main(){
  float rx = (vUv.x - 0.5) / 0.62, ry = (vUv.y - 0.60) / 0.78;
  float r = sqrt(rx*rx + ry*ry);
  float b = clamp(0.205 - 0.135 * r, 0.055, 0.22);
  float sx = (vUv.x - 0.5) / 0.26, sy = (vUv.y - 0.135) / 0.048;
  float shadow = exp(-(sx*sx + sy*sy) * 2.0) * 0.085;
  gl_FragColor = vec4(clamp(vec3(b*1.06, b, b*0.96) - vec3(shadow), 0.0, 1.0), 1.0);
}`;

function compile(gl, type, src) {
  const s = gl.createShader(type);
  gl.shaderSource(s, src); gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
  return s;
}
function program(gl, vs, fs) {
  const p = gl.createProgram();
  gl.attachShader(p, compile(gl, gl.VERTEX_SHADER, vs));
  gl.attachShader(p, compile(gl, gl.FRAGMENT_SHADER, fs));
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  return p;
}
function buffer(gl, data, target = gl.ARRAY_BUFFER) {
  const b = gl.createBuffer();
  gl.bindBuffer(target, b); gl.bufferData(target, data, gl.STATIC_DRAW);
  return b;
}

export function createRenderer(canvas) {
  const gl = canvas.getContext("webgl", { antialias: true, alpha: false, preserveDrawingBuffer: true });
  if (!gl) throw new Error("当前浏览器不支持 WebGL");
  const prog = program(gl, VS, FS), bg = program(gl, BG_VS, BG_FS);
  const A = {
    pos: gl.getAttribLocation(prog, "aPosition"), nor: gl.getAttribLocation(prog, "aNormal"),
    uv: gl.getAttribLocation(prog, "aUv"), mix: gl.getAttribLocation(prog, "aMix"),
  };
  const U = {};
  ["uProj", "uView", "uEye", "uBaseColor", "uTex", "uUseTex", "uMode", "uLine"]
    .forEach(k => U[k] = gl.getUniformLocation(prog, k));
  const bgPos = gl.getAttribLocation(bg, "aPos");
  const quad = buffer(gl, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]));

  let gpuMeshes = [], texture = null;

  function setMeshes(meshes) {
    const uint32 = gl.getExtension("OES_element_index_uint");
    gpuMeshes = meshes.map(m => {
      const big = m.positions.length / 3 > 65535;
      if (big && !uint32) throw new Error("网格过大，请降低 model/profile.json 的 segments");
      const idx = big ? m.indices : Uint16Array.from(m.indices);
      const wire = big ? m.wire : Uint16Array.from(m.wire);
      return {
        ...m,
        type: big ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT,
        bPos: buffer(gl, m.positions), bNor: buffer(gl, m.normals),
        bUv: buffer(gl, m.uvs), bMix: buffer(gl, m.mix),
        bIdx: buffer(gl, idx, gl.ELEMENT_ARRAY_BUFFER),
        bWire: buffer(gl, wire, gl.ELEMENT_ARRAY_BUFFER),
        nIdx: idx.length, nWire: wire.length,
      };
    });
  }

  function setTexture(img) {
    texture = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, texture);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, img);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.generateMipmap(gl.TEXTURE_2D);
  }

  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.max(1, Math.floor(canvas.clientWidth * dpr));
    const h = Math.max(1, Math.floor(canvas.clientHeight * dpr));
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    gl.viewport(0, 0, w, h);
    return w / h;
  }

  function bind(m) {
    const attach = (loc, b, size) => {
      gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.enableVertexAttribArray(loc);
      gl.vertexAttribPointer(loc, size, gl.FLOAT, false, 0, 0);
    };
    attach(A.pos, m.bPos, 3); attach(A.nor, m.bNor, 3);
    attach(A.uv, m.bUv, 2); attach(A.mix, m.bMix, 1);
  }

  function render(proj, view, eye, mode) {
    resize();
    gl.clearColor(0.09, 0.085, 0.08, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.disable(gl.DEPTH_TEST); gl.depthMask(false);
    gl.useProgram(bg);
    gl.bindBuffer(gl.ARRAY_BUFFER, quad); gl.enableVertexAttribArray(bgPos);
    gl.vertexAttribPointer(bgPos, 2, gl.FLOAT, false, 0, 0);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    gl.disableVertexAttribArray(bgPos);

    gl.enable(gl.DEPTH_TEST); gl.depthMask(true);
    gl.depthFunc(gl.LEQUAL);
    gl.useProgram(prog);
    gl.uniformMatrix4fv(U.uProj, false, proj);
    gl.uniformMatrix4fv(U.uView, false, view);
    gl.uniform3fv(U.uEye, eye);
    gl.uniform1i(U.uTex, 0);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, texture);
    const triMode = mode === 0 ? 0 : 1;
    for (const m of gpuMeshes) {
      bind(m);
      gl.uniform3fv(U.uBaseColor, m.baseColor);
      gl.uniform1i(U.uUseTex, m.useTex);
      gl.uniform1i(U.uMode, triMode);
      gl.uniform1i(U.uLine, 0);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, m.bIdx);
      gl.drawElements(gl.TRIANGLES, m.nIdx, m.type, 0);
      if (mode === 2) {
        gl.uniform1i(U.uLine, 1);
        gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, m.bWire);
        gl.drawElements(gl.LINES, m.nWire, m.type, 0);
      }
    }
  }

  return { gl, setMeshes, setTexture, resize, render, screenshot: () => canvas.toDataURL("image/png") };
}
