// 由 model/profile.json 直接生成可旋转网格：回转体 + 双耳 + 线框
// 与 tools/rebuild_from_photo.py 使用同一套母线，改轮廓即可实时改模型
const TAU = Math.PI * 2;

function lathe(profile, seg, height, facets) {
  const n = profile.length;
  const pos = [], nor = [], uv = [], mix = [], idx = [];
  const dr = [], dy = [];
  const step = facets ? TAU / facets : 0;
  for (let i = 0; i < n; i++) {
    const im = Math.max(0, i - 1), ip = Math.min(n - 1, i + 1);
    dr.push((profile[ip][0] - profile[im][0]) / (ip - im || 1));
    dy.push((profile[ip][1] - profile[im][1]) / (ip - im || 1));
  }
  for (let i = 0; i < n; i++) {
    const [r, y, m] = profile[i];
    let nrx = dy[i], nry = -dr[i];
    const l = Math.hypot(nrx, nry) || 1; nrx /= l; nry /= l;
    for (let j = 0; j <= seg; j++) {
      const a = TAU * j / seg, c = Math.cos(a), s = Math.sin(a);
      let re = r, nc = c, ns = s;
      if (facets) {
        // 正 n 棱极径调制：棱面平整、棱线锐利；法线取棱面中心方向，得到平面明暗
        const d = ((a + step / 2) % step + step) % step - step / 2;
        re = r * Math.cos(Math.PI / facets) / Math.cos(d);
        const fa = Math.floor((a + step / 2) / step) * step;
        nc = Math.cos(fa); ns = Math.sin(fa);
      }
      pos.push(re * c, y, re * s);
      nor.push(nrx * nc, nry, nrx * ns);
      uv.push(j / seg, (height - y) / height);
      mix.push(m);
    }
  }
  for (let i = 0; i < n - 1; i++) {
    const r0 = profile[i][0], r1 = profile[i + 1][0];
    for (let j = 0; j < seg; j++) {
      const a = i * (seg + 1) + j, b = a + seg + 1;
      if (r0 > 1e-7) idx.push(a, b, a + 1);
      if (r1 > 1e-7) idx.push(b, b + 1, a + 1);
    }
  }
  // 稀疏经纬线，用于「线框 / 雕像结构」视图
  const wire = [];
  for (let i = 0; i < n; i += 6)
    for (let j = 0; j < seg; j++) wire.push(i * (seg + 1) + j, i * (seg + 1) + j + 1);
  for (let j = 0; j < seg; j += 6)
    for (let i = 0; i < n - 1; i++) wire.push(i * (seg + 1) + j, (i + 1) * (seg + 1) + j);
  return {
    name: "painted_body", useTex: 1, baseColor: [0.55, 0.34, 0.19],
    positions: new Float32Array(pos), normals: new Float32Array(nor),
    uvs: new Float32Array(uv), mix: new Float32Array(mix),
    indices: new Uint32Array(idx), wire: new Uint32Array(wire),
  };
}

function torus(h, offset) {
  const { x, y, z, R, r, nu, nv } = h;
  const pos = [], nor = [], uv = [], mix = [], idx = [], wire = [];
  for (let i = 0; i <= nu; i++) {
    const u = TAU * i / nu, cu = Math.cos(u), su = Math.sin(u);
    for (let j = 0; j <= nv; j++) {
      const v = TAU * j / nv, cv = Math.cos(v), sv = Math.sin(v);
      pos.push(x + (R + r * cv) * cu, y + (R + r * cv) * su, z + r * sv);
      nor.push(cv * cu, cv * su, sv);
      uv.push(i / nu, j / nv); mix.push(0);
    }
  }
  const st = nv + 1;
  for (let i = 0; i < nu; i++) {
    for (let j = 0; j < nv; j++) {
      const a = i * st + j, b = a + st;
      idx.push(a, b, a + 1, b, b + 1, a + 1);
    }
  }
  for (let i = 0; i <= nu; i += 4)
    for (let j = 0; j < nv; j++) wire.push(i * st + j, i * st + j + 1);
  for (let j = 0; j <= nv; j += 4)
    for (let i = 0; i < nu; i++) wire.push(i * st + j, (i + 1) * st + j);
  return {
    name: "handles", useTex: 0, baseColor: [0.25, 0.16, 0.10],
    positions: new Float32Array(pos), normals: new Float32Array(nor),
    uvs: new Float32Array(uv), mix: new Float32Array(mix),
    indices: new Uint32Array(idx), wire: new Uint32Array(wire),
  };
}

export function buildMeshes(data) {
  const seg = data.meta.segments, height = data.meta.height;
  const facets = data.meta.facets || 0;
  const meshes = [lathe(data.profile, seg, height, facets)];
  let count = meshes[0].positions.length / 3;
  for (const h of data.meta.handles) {
    const m = torus(h, count);
    // 双耳合并成一个 draw call
    if (meshes.length > 1) {
      const prev = meshes[meshes.length - 1];
      const cat = (a, b) => { const o = new a.constructor(a.length + b.length); o.set(a); o.set(b, a.length); return o; };
      prev.positions = cat(prev.positions, m.positions);
      prev.normals = cat(prev.normals, m.normals);
      prev.uvs = cat(prev.uvs, m.uvs);
      prev.mix = cat(prev.mix, m.mix);
      const shifted = Uint32Array.from(m.indices, v => v + count);
      const shiftedWire = Uint32Array.from(m.wire, v => v + count);
      prev.indices = cat(prev.indices, shifted);
      prev.wire = cat(prev.wire, shiftedWire);
    } else {
      meshes.push(m);
    }
    count += m.positions.length / 3;
  }
  return meshes;
}
