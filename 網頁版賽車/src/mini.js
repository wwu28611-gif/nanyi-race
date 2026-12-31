/* ---------- 陽春畫質：給低階手機。直接畫到螢幕、沒有後製和即時影子、材質全換成最便宜的 ---------- */
if (MINI) { const K = ['color', 'map', 'side', 'alphaTest', 'vertexColors', 'transparent', 'opacity', 'depthWrite', 'depthTest', 'polygonOffset', 'polygonOffsetFactor', 'polygonOffsetUnits', 'emissive', 'emissiveIntensity', 'emissiveMap', 'blending', 'fog', 'toneMapped', 'flatShading'], pick = (p, x) => { const o = { ...x }; for (const k of K) if (p && p[k] !== undefined) o[k] = p[k]; return o }, L0 = T.MeshLambertMaterial, P0 = T.MeshPhongMaterial, S0 = T.ShaderMaterial;
  T.MeshStandardMaterial = class extends L0 { constructor(p) { super(pick(p)); if (p && p.metalness > .7) this.color.multiplyScalar(.8) } };
  T.MeshPhysicalMaterial = class extends P0 { constructor(p) { super(pick(p, { specular: 0x9a9a9a, shininess: 70 })) } };
  /* 沒有後製那道來調色，特效和天空要自己轉成螢幕的顏色 */
  T.ShaderMaterial = class extends S0 { constructor(p) { super(p); if (p && p.fragmentShader) { this.toneMapped = true; this.fragmentShader = p.fragmentShader.replace(/\}\s*$/, '\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}') } } } }
