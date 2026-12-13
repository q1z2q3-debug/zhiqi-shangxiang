# AETHER ISLE · 公开规格（用户提供）

来源：`https://q1z2q3-debug.github.io/aether-toon-island/`

```
AETHER ISLE
CEL-SHADED STUDY / 三渲二
一座悬于云海之上的浮空小岛 · hand-written toon shaders, no post-processing

DAYLIGHT

白昼 · DAY
描边 · ON
自转 · ON
重置视角

拖拽旋转 · 滚轮缩放
/
按 D 切换昼夜 · O 开关描边 · 空格暂停自转

需要 WebGL
当前浏览器未启用 WebGL，无法渲染这个 3D 场景。
```

## 本项目的复刻口径

页面是浏览器端 WebGL 单页，按钮与 shader 在本地跑；页面读取只回静态文案，脚本与 GLSL 源码未暴露。因此**复刻的是公开规格，不是源码**：

- 手写 GLSL 四阶 toon 光照
- 反向壳描边（`CULL_FACE` + `cullFace(FRONT)` 再画一遍）
- 零后处理
- 昼夜 `D` / 描边 `O` / 空格自转 / 拖拽 / 滚轮 / 重置
- WebGL 降级提示

实跑：`WebGL 1.0`、`gl.getError()=0`、零报错。

> 注：这是本项目依据公开页面文案做的规格整理，不代表该页面作者的实现细节。
