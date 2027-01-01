/* 車燈：光圈邊緣極弱的光在部分手機顯示卡會算出無效數字（一圈黑點）。
   1 算光圈不分支、太弱直接歸零、邊緣拉柔、很近的東西不過曝  2 每盞燈算完就檢查，壞了只丟掉那盞燈那一點的光  3 最後還有壞的就只丟掉壞的那一項，不整點塗黑 */
{
  const C = T.ShaderChunk, cut = (k, a, b, x) => { const i = C[k].indexOf(a), j = C[k].indexOf(b, i); if (i < 0 || j < 0) throw new Error('車燈 ' + k); C[k] = C[k].slice(0, i) + x + C[k].slice(j) };
  cut('lights_pars_begin', 'void getSpotLightInfo(', '#endif', `void getSpotLightInfo( const in SpotLight spotLight, const in vec3 geometryPosition, out IncidentLight light ) {
  highp vec3 lv = spotLight.position - geometryPosition; highp float d = max( length( lv ), .01 ); light.direction = lv / d;
  highp float a = clamp( ( dot( light.direction, spotLight.direction ) - spotLight.coneCos ) / max( spotLight.penumbraCos - spotLight.coneCos, 1e-4 ), 0., 1. );
  a = a * a * ( 3. - 2. * a ); a = max( a * a - .003, 0. );
  highp float q = d / max( spotLight.distance, 1. ); q = clamp( 1. - q * q * q * q, 0., 1. );
  light.color = spotLight.color * ( a * q * q * exp2( -spotLight.decay * log2( max( d, 9. ) ) ) ); light.visible = a > 0.;
}
`);
  const k = 'lights_fragment_begin', i = C[k].indexOf('NUM_SPOT_LIGHTS > 0'), f = 'RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );', j = C[k].indexOf(f, i);
  if (i < 0 || j < 0) throw new Error('車燈 ' + k);
  C[k] = C[k].slice(0, j) + `{ vec3 d0 = reflectedLight.directDiffuse, s0 = reflectedLight.directSpecular;
#ifdef USE_CLEARCOAT
vec3 c0 = clearcoatSpecularDirect;
#endif
${f}
if ( ! all( okv( reflectedLight.directDiffuse ) ) ) reflectedLight.directDiffuse = d0;
if ( ! all( okv( reflectedLight.directSpecular ) ) ) reflectedLight.directSpecular = s0;
#ifdef USE_CLEARCOAT
if ( ! all( okv( clearcoatSpecularDirect ) ) ) clearcoatSpecularDirect = c0;
#endif
}` + C[k].slice(j + f.length);
  const S = s => { for (const n of ['lambert', 'phong', 'standard', 'physical']) { const o = T.ShaderLib[n], a = '#include <opaque_fragment>'; if (!o.fragmentShader.includes(a)) throw new Error('車燈 ' + n); o.fragmentShader = o.fragmentShader.replace(a, s + a) } };
  S('if(!all(okv(outgoingLight)))outgoingLight=safe3(reflectedLight.indirectDiffuse)+safe3(reflectedLight.indirectSpecular)+safe3(reflectedLight.directDiffuse)+safe3(reflectedLight.directSpecular)+safe3(totalEmissiveRadiance);\n');
}
