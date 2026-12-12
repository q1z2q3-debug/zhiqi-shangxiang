#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""空相水洗 · 双色温釉（02）生成器

母本 ②「窑变双光」给了本仓唯一尚未证实的能力：釉在冷、暖两种光下应当**换色**，
而不是只有一套固定常数。本页先把这条落成可量的一条：色温从 2700K 到 7500K 连续可变，
釉的中间调 G−R 必须单调，总亮度必须基本守恒。

只改片元着色器与三个交互入口（C 键、右下角读数、window.__CCT__），
几何、徽记贴图、比例表、OBJ 导出一律沿用 01，不碰 01 一个字节。
"""
import pathlib, re, hashlib

HERE = pathlib.Path(__file__).resolve().parent
SRC = HERE.parent / "01_形制对齐版.html"
OUT = HERE.parent / "02_双色温釉.html"

FS_NEW = r"""var FS='precision highp float;varying vec3 vN,vW;varying float vP;'+
'const float PI=3.14159265;'+
'uniform float uDay,uOutline,uBadgeOn,uWire,uCCT;uniform sampler2D uBadge;'+
/*CCT 色温模型：t=0 為 2700K 暖，t=1 為 7500K 冷；中間過 5600K 中性 */
'float luma(vec3 c){return dot(c,vec3(0.299,0.587,0.114));}'+
'vec3 cctLight(float t){'+                                   /*CCT 光源色，亮度歸一：只換色不換亮 */
'  vec3 warm=vec3(1.00,0.79,0.55),mid=vec3(1.00,1.00,1.00),cool=vec3(0.80,0.90,1.02);'+
'  vec3 c=t<0.5?mix(warm,mid,t*2.0):mix(mid,cool,(t-0.5)*2.0);'+
'  return c/max(luma(c),0.001);}'+
/*CCT 釉響應：冷光下更青，暖光下轉灰黃——這一行就是母本②教的事 */
'vec3 glazeChroma(float t){'+
'  vec3 c=mix(vec3(1.030,0.945,0.865),vec3(0.895,1.005,1.045),t);'+
'  return c/max(luma(c),0.001);}'+
'void main(){'+
' if(uOutline>0.5){gl_FragColor=vec4(uDay>0.5?vec3(0.06,0.09,0.11):vec3(0.22,0.20,0.17),1.0);return;}'+
' if(uWire>0.5){'+
'   float ax=abs(vW.x),az=abs(vW.z),h,dep;'+
'   if(ax>az){h=vW.z;dep=vW.x;}else{h=vW.x;dep=vW.z;}'+
'   if(abs(h)<0.2121&&abs(dep)>0.5&&vW.y>1.703&&vW.y<2.8091&&vP<0.5&&uBadgeOn>0.5) discard;'+
'   vec3 lc=uDay>0.5?vec3(0.47,0.82,0.80):vec3(0.16,0.40,0.45);'+
'   if(vP>1.5)lc*=0.86;gl_FragColor=vec4(lc,1.0);return;}'+
' vec3 N=normalize(vN);'+
' vec3 Lkey=normalize(vec3(0.42,0.80,0.55));'+   /* 天光主光（冷端贡献） */
' vec3 Lfill=normalize(vec3(-0.45,0.18,0.62));'+  /* 暖补光，右下前方 */
' float dk=max(dot(N,Lkey),0.0),df=max(dot(N,Lfill),0.0);'+
' float t=clamp(uCCT,0.0,1.0);'+
' float st=0.30+0.84*pow(smoothstep(0.05,0.95,dk),0.72);'+
' vec3 glaze=uDay>0.5?vec3(0.615,0.700,0.680):vec3(0.255,0.300,0.310);'+
' vec3 col=glaze*glazeChroma(t)*(st+0.10);'+   /* 釉本體 */
' vec3 addKey=cctLight(t)*0.135*df*0.55;'+   /* 暖補光：亮度恆定，只隨色溫換色 */
' col+=addKey;'+
' col+=vec3(0.075)*pow(1.0-abs(N.y),2.0);'+      /* 邊緣菲涅爾，沿用 01 */
' float y0=1.703,y1=2.8091,WL=0.2121;'+
' float ax=abs(vW.x),az=abs(vW.z),h,dep;'+
' if(ax>az){h=vW.z;dep=vW.x;}else{h=vW.x;dep=vW.z;}'+
' bool inBadge=(abs(h)<WL&&abs(dep)>0.5&&vW.y>y0&&vW.y<y1&&vP<0.5);'+
' if(uBadgeOn>0.5&&inBadge){'+
'   vec4 tx=texture2D(uBadge,vec2(0.5+h/(2.0*WL),(vW.y-y0)/(y1-y0)));'+
'   if(tx.a>0.02)col=mix(col,tx.rgb,tx.a);'+
' }'+
' gl_FragColor=vec4(col,1.0);}';
"""


def main():
    src = SRC.read_text(encoding="utf-8")
    md5_before = hashlib.md5(SRC.read_bytes()).hexdigest()

    # 1) 换掉整段 FS
    i = src.index("var FS='precision")
    j = src.index("function sh(", i)
    src = src[:i] + FS_NEW + src[j:]

    # 2) uniform 位置
    src = src.replace(
        "wire:gl.getUniformLocation(P,'uWire'),badge:gl.getUniformLocation(P,'uBadge')};",
        "wire:gl.getUniformLocation(P,'uWire'),badge:gl.getUniformLocation(P,'uBadge'),"
        "cct:gl.getUniformLocation(P,'uCCT')};", 1)

    # 3) 每帧传色温
    src = src.replace(
        "gl.uniformMatrix4fv(U.mvp,false,MVP);gl.uniform1f(U.day,S.day?1:0);",
        "gl.uniformMatrix4fv(U.mvp,false,MVP);gl.uniform1f(U.day,S.day?1:0);"
        "gl.uniform1f(U.cct,S.cct); /*CCT 每幀傳色溫*/", 1)

    # 4) 状态默认值：5600K
    src = src.replace(
        "spin:false,view:0,tri:false,plate:false,clean:true,panel:false,q:false,metal:false};",
        "spin:false,view:0,tri:false,plate:false,clean:true,panel:false,q:false,metal:false,"
        "cct:0.66}; /*CCT 0=2700K 暖 · 1=7500K 冷*/", 1)

    # 5) C 键循环四档 + 读数
    src = src.replace(
        " else if(k==='o'){S.outline=!S.outline;}",
        " else if(k==='c'){cycleCCT();} /*CCT*/\n else if(k==='o'){S.outline=!S.outline;}", 1)

    # 6) 读数元素 + 循环函数（挂在 keydown 之前）
    inject = """
/* ── CCT：双色温釉 ── */
var CCT_STOPS=[0.0,0.33,0.66,1.0],CCT_K=[2700,4000,5600,7500],_cctI=2;
function cctLabel(){var el=document.getElementById('cct');if(!el)return;
  el.style.display='block';el.textContent='色溫 '+CCT_K[_cctI]+'K · C 切換';}
function cycleCCT(){_cctI=(_cctI+1)%4;S.cct=CCT_STOPS[_cctI];cctLabel();}
window.__CCT__={get t(){return S.cct;},set t(v){S.cct=v;for(var i=0;i<4;i++)if(Math.abs(CCT_STOPS[i]-v)<0.01)_cctI=i;cctLabel();},
  stops:CCT_STOPS,K:CCT_K};
(function(){var d=document.createElement('div');d.id='cct';
  d.style.cssText='position:fixed;right:14px;bottom:14px;z-index:9;font:13px/1.6 ui-monospace,monospace;'+
   'color:#d9cfae;background:rgba(10,13,18,.72);border:1px solid #2a2f38;border-radius:8px;padding:6px 10px;display:none';
  document.body.appendChild(d);cctLabel();})();
"""
    src = src.replace("document.addEventListener('keydown',function(e){",
                      inject + "document.addEventListener('keydown',function(e){", 1)

    OUT.write_text(src, encoding="utf-8")
    md5_after = hashlib.md5(SRC.read_bytes()).hexdigest()
    assert md5_before == md5_after, "01 被改动了"
    print("✓ 输出", OUT.name, len(src), "字节")
    print("  01 md5 未变：", md5_before)


if __name__ == "__main__":
    main()