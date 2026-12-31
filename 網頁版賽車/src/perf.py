# 效能：自動畫質、即時解析度、內顯用輕量材質
def patch(s):
    def r(a,b,n=1):
        nonlocal s
        assert s.count(a)==n,(a[:90],s.count(a)); s=s.replace(a,b)
    # 1. 看是哪顆顯示晶片
    r("let qk = store.get('q', window.__pc ? 'ultra' : touch ? 'mid' : 'high');","""const GPU = (() => { try { const g = document.createElement('canvas').getContext('webgl2', { powerPreference: 'high-performance' }), d = g.getExtension('WEBGL_debug_renderer_info'), n = String(g.getParameter(d ? d.UNMASKED_RENDERER_WEBGL : g.RENDERER)); g.getExtension('WEBGL_lose_context')?.loseContext(); return n } catch (e) { return '' } })();
const gpuName = (GPU.match(/ANGLE \\([^,]*, *(.+?)(?: \\(0x| Direct3D| vs_|,|\\)$)/) || [0, GPU])[1].replace(/\\((TM|R)\\)/g, '').trim(), soft = /SwiftShader|llvmpipe|Basic Render/i.test(GPU), weak = !touch && (soft || /Radeon(\\(TM\\))? (Graphics|Vega \\d+ Graphics|R[2-7] Graphics)|Vega \\d+ Graphics|Intel(?!.*Arc)/i.test(GPU));
let qk = store.get('q', weak ? 'low' : store.get('qa', window.__pc ? 'ultra' : touch ? 'mid' : 'high'));""")
    r("const q = QS[qk];","const q = QS[qk], LITE = !!q.lite;")
    r("ao: 0, bloom: 0, msaa: 0, refl: 0 }","ao: 0, bloom: 0, msaa: 0, refl: 0, lite: 1 }")
    # 2. 解析度先看總像素，再即時調
    r("let pr = Math.min(devicePixelRatio || 1, q.pr); renderer.setPixelRatio(pr);","const prTop = () => Math.min(devicePixelRatio || 1, q.pr), prFit = mp => Math.min(prTop(), Math.sqrt(mp * 1e6 / (innerWidth * innerHeight))); let pr = touch ? prTop() : prFit(weak ? .8 : { low: 1.6, mid: 2.2, high: 3.7, ultra: 8.3 }[qk]); renderer.setPixelRatio(pr);")
    a=s.index("fT += (t - last) / 1000 || 0; fN++; last = t;"); b=s.index(" frame(dt * slowK(dt)); if (run && !paused) mus.tick(dt);")
    s=s[:a]+"tune(t - last); last = t;"+s[b:]
    r("dt = Math.min(.05, (t - last) / 1000 || .016)","dt = Math.min(.1, (t - last) / 1000 || .016)")
    r("function loop(t) {","""/* 每半秒看一次實際速度：太慢就先降解析度，還不夠再關特效；很順才慢慢調回來 */
const fq = []; let good = 0, stage = 0, hold = 0; function setPr(v) { pr = v; renderer.setPixelRatio(pr); sizeN(); fq.length = 0; hold = 20 }
function tune(ms) { if (document.hidden || paused || !(ms > 0) || ms > 400) { fq.length = 0; return } if (hold > 0) { hold--; return } fq.push(ms); if (fq.length < 24 && fq.reduce((a, b) => a + b, 0) < 700) return; const m = [...fq].sort((a, b) => a - b)[fq.length * .6 | 0], f = 1000 / m; fq.length = 0; $('fps').textContent = window.__pc || weak ? Math.round(f) + ' FPS' : ''; const lo = Math.min(prTop(), prFit(weak ? .30 : touch ? .45 : .8));
  if (f < 50) { good = 0; if (pr > lo * 1.02) { const k = Math.max(.6, Math.min(.92, Math.sqrt(f / 58))); setPr(Math.max(lo, pr * k)) } else if (f < 42 && stage < 3) { stage++; if (stage === 1) { reflSkip = true; if (ao) ao.enabled = false; cubeCam = null } else if (stage === 2) { q.near *= .6; trees.R *= .7; q.trees = q.trees.map(v => v * .6); grassLite = .4; gI = 1e9 } else { const o = ['ultra', 'high', 'mid', 'low'], i = o.indexOf(qk); if (i < 3) store.set('qa', o[i + 1]) } hold = 30 } }
  else if (f > 57 && pr < prFit(weak ? .8 : 3.7) * .98) { if (++good > 12) { good = 6; setPr(Math.min(prFit(weak ? .8 : 3.7), pr * 1.08)) } } else good = 0 }
function loop(t) {""")
    # 3. 開賽前把所有材質先備好，途中才不會凍住
    r("$('load').remove(); ui('menu');","""await say('準備畫面'); if (!window.__test) { if (!soft) { renderer.setRenderTarget(comp.inputBuffer); try { await Promise.race([renderer.compileAsync(scene, cam), new Promise(r => setTimeout(r, 25000))]) } catch (e) { } renderer.setRenderTarget(null) } const p0 = pr; renderer.setPixelRatio(.2); sizeN(); const V0 = window.__r.view, n = soft ? 1 : 14; for (let i = 0; i < n; i++) { const a = START + (FIN - START) * i / n; V0(a, 0, 1.6, a + 30, 0, 1.2); await new Promise(r => setTimeout(r)) } renderer.setPixelRatio(p0); sizeN() } gpuTip(); $('load').remove(); ui('menu');""")
    r("function mapBase()","""function gpuTip() { const g = $('gpu'); if (g) g.textContent = '目前使用的顯示晶片：' + (gpuName || '讀不到'); if (!weak || window.__pc) return; $('tip').hidden = false; $('tipN').textContent = gpuName }
function mapBase()""")
    # 4. 內顯用輕量材質
    r("const renderer = new T.WebGLRenderer(","""if (LITE) { const c = T.ShaderChunk; const i = c.shadowmap_pars_fragment.indexOf('float getShadow('), j = c.shadowmap_pars_fragment.indexOf('vec2 cubeToUV'); c.shadowmap_pars_fragment = c.shadowmap_pars_fragment.slice(0, i) + `float getShadow( sampler2D shadowMap, vec2 shadowMapSize, float shadowIntensity, float shadowBias, float shadowRadius, vec4 shadowCoord ) {
 shadowCoord.xyz /= shadowCoord.w; shadowCoord.z += shadowBias; if ( shadowCoord.x < 0. || shadowCoord.x > 1. || shadowCoord.y < 0. || shadowCoord.y > 1. || shadowCoord.z > 1. ) return 1.;
 vec2 t = shadowCoord.xy * shadowMapSize - .5, f = fract( t ); vec2 b = ( floor( t ) + .5 ) / shadowMapSize, e = 1. / shadowMapSize; float z = shadowCoord.z;
 return mix( 1., mix( mix( texture2DCompare( shadowMap, b, z ), texture2DCompare( shadowMap, b + vec2( e.x, 0. ), z ), f.x ), mix( texture2DCompare( shadowMap, b + vec2( 0., e.y ), z ), texture2DCompare( shadowMap, b + e, z ), f.x ), f.y ), shadowIntensity ); }
 ` + (j > 0 ? c.shadowmap_pars_fragment.slice(j) : '\\n#endif\\n'); c.envmap_physical_pars_fragment = c.envmap_physical_pars_fragment.replace('vec3 reflectVec = reflect( - viewDir, normal );', 'if ( roughness > .5 ) return vec3( 0. );\\nvec3 reflectVec = reflect( - viewDir, normal );') }
const renderer = new T.WebGLRenderer(""")
    r("float so=.5*(aoAt(aP+aR*4.5)+aoAt(aP+aR*12.));","float so=${LITE ? 'A' : '.5*(aoAt(aP+aR*4.5)+aoAt(aP+aR*12.))'};")
    r("float st=v2(vec2(hz*1.6,vP.y*.13)),bl=v2(vec2(hz*.23+wn.x*9.,vP.y*.31)),gr=v2(vP.xz*2.3+vP.y*1.7);","${LITE ? 'float bl=v2(vec2(hz*.23+wn.x*9.,vP.y*.31)),st=bl,gr=.5;' : 'float st=v2(vec2(hz*1.6,vP.y*.13)),bl=v2(vec2(hz*.23+wn.x*9.,vP.y*.31)),gr=v2(vP.xz*2.3+vP.y*1.7);'}")
    r("if(gGl<.5&&L<250&&fd<90.){","if(${LITE ? 'false' : 'gGl<.5&&L<250&&fd<90.'}){")
    r("vec3 tx(float l,vec2 p,float s,float m){return mix(","vec3 tx(float l,vec2 p,float s,float m){${LITE ? 'return texture(cA,vec3(p/s,l)).rgb;' : ''}return mix(")
    r("vec3 nm=mix(texture(nA,vec3(p/2.4,0.)).xyz,texture(nA,vec3(p/3.2,2.)).xyz,wf)*2.-1.;","vec3 nm=${LITE ? 'vec3(0.,0.,1.)' : 'mix(texture(nA,vec3(p/2.4,0.)).xyz,texture(nA,vec3(p/3.2,2.)).xyz,wf)*2.-1.'};")
    # 5. 第二盞光只提供影子，不必再算一次光
    r("const renderer = new T.WebGLRenderer(","""{ const c = T.ShaderChunk; let s = c.lights_fragment_begin; const a = s.indexOf('directionalLight = directionalLights[ i ];'), e = s.indexOf('RE_Direct( directLight', a), f = s.indexOf(';', e) + 1; if (a < 0 || e < 0) throw new Error('光照'); c.lights_fragment_begin = s.slice(0, a) + '\\n#if UNROLLED_LOOP_INDEX == 0\\n' + s.slice(a, f) + '\\n#endif\\n' + s.slice(f) }
const renderer = new T.WebGLRenderer(""")
    # 6. 內顯：雜訊查圖、傍晚不算車頭燈
    r("function lit(m, k = 0) {","""const nzU = { value: null }; if (LITE) { const o = new Uint8Array(65536); let h = 7; for (let i = 0; i < 65536; i++) o[i] = (h = h * 16807 % 2147483647) >> 8 & 255; const t = nzU.value = new T.DataTexture(o, 256, 256, T.RedFormat); t.wrapS = t.wrapT = T.RepeatWrapping; t.magFilter = t.minFilter = T.LinearFilter; t.needsUpdate = true }
const NZ = 'uniform sampler2D nzT;float nzf(vec2 p){vec2 i=floor(p),f=p-i;f=f*f*(3.-2.*f);return textureLod(nzT,(i+f+.5)/256.,0.).r;}';
function lit(m, k = 0) {""")
    r("float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hs(i),hs(i+vec2(1,0)),f.x),mix(hs(i+vec2(0,1)),hs(i+vec2(1,1)),f.x),f.y);}","${LITE ? NZ + 'float ns(vec2 p){return nzf(p);}' : 'float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hs(i),hs(i+vec2(1,0)),f.x),mix(hs(i+vec2(0,1)),hs(i+vec2(1,1)),f.x),f.y);}'}")
    r("Object.assign(s.uniforms, { agT:","Object.assign(s.uniforms, { nzT: nzU, agT:")
    r("float v2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2(vec3(i,0.)),h2(vec3(i+vec2(1,0),0.)),f.x),mix(h2(vec3(i+vec2(0,1),0.)),h2(vec3(i+vec2(1,1),0.)),f.x),f.y);}\\n'","' + (LITE ? NZ + 'float v2(vec2 p){return nzf(p);}' : 'float v2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2(vec3(i,0.)),h2(vec3(i+vec2(1,0),0.)),f.x),mix(h2(vec3(i+vec2(0,1),0.)),h2(vec3(i+vec2(1,1),0.)),f.x),f.y);}') + '\\n'")
    r("const U = { A5: {","const U = { nzT: nzU, A5: {")
    r("on = n > .3; headS","on = n > (LITE ? .9 : .3); headS")
    r("t.anisotropy = qk === 'low' ? 2 : 8","t.anisotropy = LITE ? 1 : 8",3)
    # 7. 內顯：粗糙表面不算反光、遠處細葉叢不畫
    r("c.envmap_physical_pars_fragment = c.envmap","{ const k = 'vec3 BRDF_GGX( const in vec3 lightDir, const in vec3 viewDir, const in vec3 normal, const in PhysicalMaterial material ) {'; if (!c.lights_physical_pars_fragment.includes(k)) throw new Error('反光'); c.lights_physical_pars_fragment = c.lights_physical_pars_fragment.replace(k, k + '\\nif ( material.roughness > .5 ) return vec3( 0. );') } c.envmap_physical_pars_fragment = c.envmap")
    r("updAtmo(); lfU.t.value","if (LITE && campus) for (const m of campus.children) if (m.material.alphaTest > .3) { const b = m.geometry.boundingSphere; m.visible = b.center.distanceTo(cam.position) - b.radius < 60 } updAtmo(); lfU.t.value")
    r("if (f < 50) { good = 0;","if (f < (weak ? 40 : 50)) { good = 0;")
    r("prFit(weak ? .30 :","prFit(weak ? .45 :")
    r("else if (f < 42 && stage","else if (f < (weak ? 33 : 42) && stage")
    # 8. 下雨
    r("const c = TIMES[curT = k];","const c = rainy() ? storm(TIMES[curT = k], k) : TIMES[curT = k]; skyU.ov.value = rainy() ? 1 : 0;")
    r("skyU.sg.value = k === 'night' ? .02","skyU.sg.value = rainy() ? 0 : k === 'night' ? .02")
    r("ds: { value: 0 } }; const skyM","ds: { value: 0 }, ov: { value: 0 } }; const skyM")
    r("uniform float k,sg,rot,ds;","uniform float k,sg,rot,ds,ov;")
    r("c=mix(fog,c,smoothstep(-.005,.13,v.y));","{float L=dot(c,vec3(.3,.55,.15)),F=dot(fog,vec3(.3,.55,.15));c=mix(c,fog*mix(.62,1.3,L/(L+F*1.2))*mix(1.12,.8,clamp(v.y,0.,1.)),ov);}c=mix(fog,c,smoothstep(-.005,.13,v.y));")
    r("on = n > (LITE ? .9 : .3);","on = n > (LITE ? .9 : .3) || !LITE && rainy();")
    r("l.intensity = on ? 1000 * (.35 + n) : 0","l.intensity = on ? 1000 * (rainy() ? .10 + n * .8 : .35 + n) : 0")
    r("uniform sampler2D rTex;uniform mat4 rMat;","uniform sampler2D rTex;uniform mat4 rMat;uniform float rnT;")
    r("rTex: rdU.tR, rMat: rdU.tm, k4t","rTex: rdU.tR, rMat: rdU.tm, rnT: rainT, k4t")
    r("float cv=clamp(dot(normal,normalize(vViewPosition)),0.,1.),fr=","if(rnT>0.&&pud>.02){vec2 rp2=vec2(0.);for(int l=0;l<2;l++){vec2 q=vWp.xz*(2.1+float(l)*1.3)+float(l)*3.7,i=floor(q),f=q-i-.5;float h=hs(i+float(l)*17.),a=fract(rnT*1.25+h),n=floor(rnT*1.25+h);vec2 d=f-(vec2(hs(i+n+3.1),hs(i+n+7.7))-.5)*.5;float r=length(d)+1e-3,w=(r-a*.42);rp2+=d/r*sin(w*60.)*smoothstep(.085,0.,abs(w))*(1.-a);}rv+=rp2*pud*.02*smoothstep(28.,6.,length(vViewPosition));}float cv=clamp(dot(normal,normalize(vViewPosition)),0.,1.),fr=")
    return s
