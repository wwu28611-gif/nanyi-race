# 在 Unreal 編輯器裡執行：匯入素材、建材質、擺關卡、打光、存檔、截圖
import json, math, os, time, traceback, unreal
P = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
RAW = os.path.join(P, "RawAssets"); OUT = os.path.join(P, "Saved", "NA"); SHOT = os.path.join(OUT, "shots")
os.makedirs(SHOT, exist_ok=True)
MODE = "all"
try:
    MODE = open(os.path.join(OUT, "mode.txt"), encoding="utf-8").read().strip() or "all"
except Exception:
    pass
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
rep = {"mode": MODE, "steps": [], "errors": [], "meshes": {}}
T, MA, ME, MAP = "/Game/Race/Tex", "/Game/Race/Mat", "/Game/Race/Mesh", "/Game/Race/Maps/Race"
MAPM = "/Game/Race/Maps/RaceM"   # 手機用
def status(s):
    unreal.log("NR_STATUS " + s)
    with open(os.path.join(OUT, "status.txt"), "w", encoding="utf-8") as f: f.write(s)
def dump():
    with open(os.path.join(OUT, "report.json"), "w", encoding="utf-8") as f: json.dump(rep, f, ensure_ascii=False, indent=1)
def err(w, e=None):
    rep["errors"].append(w + ((": " + str(e)) if e else "")); unreal.log_warning("NR_ERR " + rep["errors"][-1]); dump()
def step(n, fn):
    t = time.time(); status(n)
    try: r = fn()
    except Exception: err(n, traceback.format_exc()[-1500:]); r = None
    rep["steps"].append([n, round(time.time() - t, 1)]); dump(); return r
def sp(o, k, v, quiet=False):
    try: o.set_editor_property(k, v); return True
    except Exception as e:
        if not quiet: err("prop %s.%s" % (type(o).__name__, k), e)
        return False
def imp(path, dest, opt=None):
    n = os.path.splitext(os.path.basename(path))[0]; t = unreal.AssetImportTask()
    t.filename, t.destination_path, t.destination_name = path, dest, n
    t.replace_existing = t.replace_existing_settings = t.automated = True; t.save = False
    if opt: t.options = opt
    tools.import_asset_tasks([t]); return unreal.load_asset("%s/%s" % (dest, n)), n

E_ = lambda n: getattr(unreal, "MaterialExpression" + n)
ST = unreal.MaterialSamplerType; MP = unreal.MaterialProperty
class G:
    def __init__(s, name, **k):
        p = MA + "/" + name
        if eal.does_asset_exist(p): s.m = unreal.load_asset(p); mel.delete_all_material_expressions(s.m)
        else: s.m = tools.create_asset(name, MA, unreal.Material, unreal.MaterialFactoryNew())
        s.p = p; s.y = 0
        for a, b in k.items(): sp(s.m, a, b)
    def n(s, c, inp=None, **k):
        e = mel.create_material_expression(s.m, E_(c), -1600 + (s.y % 9) * 170, -900 + (s.y // 9) * 230); s.y += 1
        for a, b in k.items(): sp(e, a, b)
        for pin, src in (inp or {}).items():
            src, o = src if isinstance(src, tuple) else (src, "")
            if not mel.connect_material_expressions(src, o, e, pin): err("%s connect %s.%s" % (s.p, c, pin))
        return e
    def mul(s, a, b): return s.n("Multiply", {"A": a, "B": b})
    def add(s, a, b): return s.n("Add", {"A": a, "B": b})
    def lerp(s, a, b, t): return s.n("LinearInterpolate", {"A": a, "B": b, "Alpha": t})
    def f(s, v): return s.n("Constant", r=v)
    def sc(s, n, v): return s.n("ScalarParameter", parameter_name=n, default_value=v)
    def vec(s, n, *v): return s.n("VectorParameter", parameter_name=n, default_value=unreal.LinearColor(*v))
    def tex(s, name, t, uv, st):
        clamp = t.startswith(("T_CSdf", "T_CWt", "T_CPaint", "T_P_Puff")); mode = unreal.SamplerSourceMode
        return s.n("TextureSampleParameter2D", {"UVs": uv}, parameter_name=name, texture=unreal.load_asset(T + "/" + t), sampler_type=st, sampler_source=mode.SSM_CLAMP_WORLD_GROUP_SETTINGS if clamp else mode.SSM_WRAP_WORLD_GROUP_SETTINGS)
    def out(s, src, prop):
        src, o = src if isinstance(src, tuple) else (src, "")
        if not mel.connect_material_property(src, o, prop): err("%s out %s" % (s.p, prop))
    def world(s, cm):
        w = s.n("WorldPosition"); m = s.n("ComponentMask", {"": w}, r=True, g=True, b=False, a=False); return s.mul(m, s.f(1.0 / cm))
    def done(s, *use):
        for u in use: mel.set_base_material_usage(s.m, getattr(unreal.MaterialUsage, u), True)
        e = mel.recompile_material(s.m)
        if e: err(s.p, e)
        eal.save_asset(s.p, False); return s.m
NAN, INS = "MATUSAGE_NANITE", "MATUSAGE_INSTANCED_STATIC_MESHES"

B = unreal.BlendMode; S = unreal.MaterialShadingModel
CL, NM, MK, GR = ST.SAMPLERTYPE_COLOR, ST.SAMPLERTYPE_NORMAL, ST.SAMPLERTYPE_MASKS, ST.SAMPLERTYPE_LINEAR_GRAYSCALE
LC = unreal.LinearColor
CONT = os.path.join(P, "Content")
def fresh(files, asset):
    u = os.path.join(CONT, asset.replace("/Game/", "").replace("/", os.sep) + ".uasset")
    return os.path.exists(u) and os.path.getmtime(u) > max(os.path.getmtime(f) for f in files)
def textures():
    C = unreal.TextureCompressionSettings; A = unreal.TextureAddress; D_ = os.path.join(RAW, "Tex"); fs = sorted(f for f in os.listdir(D_) if f.endswith(".png"))
    for i, f in enumerate(fs):
        if i % 20 == 0: status("TEXTURES %d/%d" % (i, len(fs)))
        n = f[:-4]
        if fresh([os.path.join(D_, f)], T + "/" + n): continue
        x, n = imp(os.path.join(D_, f), T)
        if not x: err("tex " + f); continue
        k = n.rsplit("_", 1)[1]; sp(x, "srgb", k == "BC"); sp(x, "compression_settings", {"BC": C.TC_DEFAULT, "N": C.TC_NORMALMAP}.get(k, C.TC_MASKS))
        if n.startswith("T_CSdf"): sp(x, "compression_settings", C.TC_GRAYSCALE)
        if n.startswith(("T_CSdf", "T_CWt", "T_CPaint", "T_P_Puff")): sp(x, "address_x", A.TA_CLAMP, True); sp(x, "address_y", A.TA_CLAMP, True)
        if n.startswith("T_CLeaf"): sp(x, "do_scale_mips_for_alpha_coverage", True, True); sp(x, "alpha_coverage_thresholds", unreal.Vector4(0, 0, 0, .4), True)
        eal.save_asset("%s/%s" % (T, n), False)
def has(t): return eal.does_asset_exist(T + "/" + t)
def V3(g, r, gg, b): return g.n("Constant3Vector", constant=LC(r, gg, b))
def inv(g, x): return g.n("OneMinus", {"": x})
def sat(g, x): return g.n("Saturate", {"": x})
def ramp(g, x, a, b): return sat(g, g.add(g.mul(x, g.f(1.0 / (b - a))), g.f(-a / (b - a))))
def ch(g, x, c): return g.n("ComponentMask", {"": x}, r=c == "r", g=c == "g", b=c == "b", a=c == "a")
def tint(g, vc): return g.mul(g.mul((vc, ""), (vc, "")), g.f(2.5))
def macro(g):
    wp = g.n("WorldPosition"); xy = g.add(ch(g, wp, "r"), g.mul(ch(g, wp, "g"), g.f(.83))); z = ch(g, wp, "b")
    a = g.tex("Macro", "T_Macro_M", g.n("AppendVector", {"A": g.mul(xy, g.f(1 / 2300.0)), "B": g.mul(g.add(z, g.mul(xy, g.f(.2))), g.f(1 / 2300.0))}), MK)
    b = g.tex("Streak", "T_Macro_M", g.n("AppendVector", {"A": g.mul(xy, g.f(1 / 420.0)), "B": g.mul(z, g.f(1 / 5200.0))}), MK)
    return g.add(g.add(g.mul((a, "R"), g.f(.34)), g.mul((b, "G"), g.f(.42))), g.f(.58)), (a, "B")
def flat(g, n, k): return g.lerp(V3(g, 0, 0, 1), n, g.f(k) if isinstance(k, float) else k)
def world_mats():
    g = G("M_W_Tex", two_sided=True); vc = g.n("VertexColor"); uv = g.n("TextureCoordinate"); bc = g.tex("BaseColor", "T_W_brick_BC", uv, CL); nn = g.tex("Normal", "T_W_brick_N", uv, NM); m, d = macro(g)
    g.out(g.mul(g.mul((bc, "RGB"), tint(g, vc)), m), MP.MP_BASE_COLOR); g.out(flat(g, (nn, "RGB"), 1.25), MP.MP_NORMAL)
    lum = g.n("Desaturation", {"": (bc, "RGB"), "Fraction": g.f(1)}); g.out(sat(g, g.add(g.mul((vc, "A"), g.f(1.12)), g.mul(g.add(ch(g, lum, "r"), g.f(-.35)), g.f(-.32)))), MP.MP_ROUGHNESS); g.out(g.f(.4), MP.MP_SPECULAR); g.done(NAN, INS)
    g = G("M_W_Paint", two_sided=True); vc = g.n("VertexColor"); m, d = macro(g); g.out(g.mul(tint(g, vc), g.lerp(g.f(1), m, g.f(.6))), MP.MP_BASE_COLOR); g.out((vc, "A"), MP.MP_ROUGHNESS); g.done(NAN, INS)
    g = G("M_W_Glass", two_sided=True); vc = g.n("VertexColor"); g.out(g.mul(tint(g, vc), g.f(.35)), MP.MP_BASE_COLOR); g.out(g.f(0.0), MP.MP_METALLIC); g.out(g.f(.04), MP.MP_ROUGHNESS); g.out(g.f(1.0), MP.MP_SPECULAR); g.done(NAN, INS)
    g = G("M_W_Lamp"); g.out(V3(g, .8, .75, .62), MP.MP_BASE_COLOR); g.out(g.mul(V3(g, 1, .78, .48), g.sc("Lamp", 0)), MP.MP_EMISSIVE_COLOR); g.out(g.f(.4), MP.MP_ROUGHNESS); g.done(NAN, INS)
    sg = T + "/" + next((x for x in sorted(f[:-4] for f in os.listdir(os.path.join(RAW, "Tex"))) if x.startswith("T_S_")), "T_W_brick_BC"); sg = sg.split("/")[-1]
    for nm, masked, wave in (("M_W_Sign", False, False), ("M_W_SignA", True, False), ("M_W_Flag", True, True)):
        g = G(nm, two_sided=True, **(dict(blend_mode=B.BLEND_MASKED) if masked else {})); t = g.tex("BaseColor", sg, g.n("TextureCoordinate"), CL); vc = g.n("VertexColor")
        g.out((t, "RGB") if wave else g.mul((t, "RGB"), tint(g, vc)), MP.MP_BASE_COLOR); g.out(g.f(.6), MP.MP_ROUGHNESS)
        if masked: g.out((t, "A"), MP.MP_OPACITY_MASK)
        if wave:
            wp = g.n("WorldPosition"); ph = g.add(g.mul(g.n("Time"), g.f(.9)), g.mul(g.add(ch(g, wp, "r"), g.add(ch(g, wp, "g"), ch(g, wp, "b"))), g.f(1 / 260.0))); g.out(g.mul(V3(g, 9, 9, 2), g.mul(g.n("Sine", {"": ph}, period=1.0), (vc, "A"))), MP.MP_WORLD_POSITION_OFFSET)
        g.done(NAN, INS)
def road_mats():
    # 路面：頂點色 R=中線距離比 G=離賽車線/4m B=離邊緣/3m
    g = G("M_R_Road"); vc = g.n("VertexColor"); uv = g.n("TextureCoordinate"); wp = g.world(1); wet = g.sc("Wet", .62)
    a1, a2 = g.tex("AspA", "T_Asphalt_BC", g.mul(uv, g.f(1 / 3.0)), CL), g.tex("AspB", "T_Asphalt_BC", g.mul(g.add(uv, g.f(.37)), g.f(1 / 7.3)), CL); n1, n2 = g.tex("AspNA", "T_Asphalt_N", g.mul(uv, g.f(1 / 1.1)), NM), g.tex("AspNB", "T_Asphalt_N", g.mul(uv, g.f(1 / 3.0)), NM)
    m1, m2, m3 = [g.tex("Mac%d" % i, "T_Macro_M", g.mul(wp, g.f(1 / k)), MK) for i, k in enumerate((760.0, 2900.0, 11700.0))]
    c = g.mul(g.lerp((a1, "RGB"), (a2, "RGB"), g.f(.45)), V3(g, 1.72, 1.80, 1.92)); c = g.mul(c, g.lerp(g.f(.84), g.f(1.16), (m3, "R")))
    patch = ramp(g, (m2, "B"), .60, .63); c = g.mul(c, g.lerp(g.f(1), g.f(.80), patch))
    rub = g.mul(inv(g, ramp(g, g.n("Abs", {"": g.add((vc, "G"), g.f(-.20))}), .02, .16)), g.add(g.f(.45), g.mul((m1, "G"), g.f(.55)))); c = g.mul(c, g.lerp(g.f(1), g.f(.68), rub))
    dirt = g.mul(inv(g, ramp(g, (vc, "B"), .02, .42)), ramp(g, (m1, "R"), .25, .7)); c = g.lerp(c, V3(g, .105, .088, .064), g.mul(dirt, g.f(.15)))
    pn = g.add(g.add(g.mul((m2, "R"), g.f(.55)), g.mul((m1, "B"), g.f(.30))), g.mul(inv(g, (vc, "B")), g.f(.16))); pud = g.mul(ramp(g, pn, .53, .60), wet); damp = g.mul(ramp(g, pn, .30, .56), wet)
    c = g.mul(c, g.lerp(g.f(1), g.f(.46), g.n("Max", {"A": damp, "B": pud}))); g.out(c, MP.MP_BASE_COLOR)
    r = g.lerp(g.f(.80), g.f(.62), rub); r = g.lerp(r, g.f(.34), damp); g.out(g.lerp(r, g.f(.035), pud), MP.MP_ROUGHNESS); g.out(g.f(.5), MP.MP_SPECULAR)
    nn = g.n("Normalize", {"VectorInput": g.add((n1, "RGB"), (n2, "RGB"))}); g.out(g.lerp(nn, V3(g, 0, 0, 1), g.n("Max", {"A": g.mul(damp, g.f(.45)), "B": g.mul(pud, g.f(.985))})), MP.MP_NORMAL); g.done(NAN)
    def simple(n, col, ro, me=0.0, wear=.0, sp_=.5):
        g = G(n); wp = g.world(1); m = g.tex("M", "T_Macro_M", g.mul(wp, g.f(1 / 310.0)), MK); c = V3(g, *col)
        if wear: c = g.lerp(c, V3(g, .06, .058, .055), g.mul(ramp(g, (m, "R"), .55 - wear * .3, .85), g.f(wear)))
        g.out(c, MP.MP_BASE_COLOR); g.out(g.add(g.mul((m, "G"), g.f(.25)), g.f(ro - .12)), MP.MP_ROUGHNESS); g.out(g.f(me), MP.MP_METALLIC); g.out(g.f(sp_), MP.MP_SPECULAR); g.done(NAN, INS)
    simple("M_R_KerbR", (.46, .018, .012), .5, wear=.75); simple("M_R_KerbW", (.62, .61, .58), .5, wear=.75); simple("M_R_LineW", (.60, .60, .57), .55, wear=.85); simple("M_R_LineY", (.62, .33, .02), .55, wear=.8); simple("M_R_Rail", (.52, .54, .56), .42, me=.9)
def ground_mats():
    for name, sfx, (x0, z0, w, h) in GROUNDS:
        if not has("T_CSdf%s_M" % sfx): err("no sdf " + sfx); continue
        g = G(name); wp = g.n("ComponentMask", {"": g.n("WorldPosition")}, r=True, g=True, b=False, a=False)
        uv = g.add(g.mul(wp, g.n("AppendVector", {"A": g.f(.01 / w), "B": g.f(.01 / h)})), g.n("AppendVector", {"A": g.f(-x0 / w), "B": g.f(-z0 / h)}))
        ds = g.add(g.mul((g.tex("Sdf", "T_CSdf%s_M" % sfx, uv, GR), "R"), g.f(25.5)), g.f(-12.8)); wt = g.tex("Weights", "T_CWt%s_M" % sfx, uv, MK); pa = g.tex("Paint", "T_CPaint%s_BC" % sfx, uv, CL)
        m1 = g.tex("MacroA", "T_Macro_M", g.mul(wp, g.f(1 / 2700.0)), MK); m2 = g.tex("MacroB", "T_Macro_M", g.mul(wp, g.f(1 / 14300.0)), MK); uL, uA = g.mul(wp, g.f(1 / 260.0)), g.mul(wp, g.f(1 / 500.0))
        la, lb = g.tex("LawnA", "T_Lawn_BC", uL, CL), g.tex("LawnB", "T_Lawn_BC", g.mul(wp, g.f(1 / 1370.0)), CL); lit = g.tex("Litter", "T_Litter_BC", g.mul(wp, g.f(1 / 260.0)), CL); soil = g.tex("Soil", "T_Soil_BC", g.mul(wp, g.f(1 / 260.0)), CL); asp = g.tex("Asphalt", "T_Asphalt_BC", uA, CL)
        nL, nA = g.tex("LawnN", "T_Lawn_N", uL, NM), g.tex("AsphaltN", "T_Asphalt_N", uA, NM); n1, n3 = (m1, "G"), (m1, "R")
        lawn = g.mul(g.lerp((la, "RGB"), (lb, "RGB"), g.f(.4)), g.lerp(V3(g, 1.35, 1.75, 1.45), V3(g, 1.95, 2.10, 1.75), ramp(g, (m2, "G"), .25, .75))); so = (soil, "RGB")
        ws = ramp(g, g.add((wt, "G"), g.mul(n3, g.f(.5))), .5, .95); bare = g.mul(ramp(g, (m2, "R"), .58, .8), g.f(.12)); c = g.lerp(lawn, so, sat(g, g.add(g.mul(ws, g.f(.8)), bare)))
        wf = ramp(g, g.add((wt, "R"), g.mul(n3, g.f(.45))), .5, .95); c = g.lerp(c, g.lerp((lit, "RGB"), g.mul(lawn, g.f(.62)), g.mul(n1, g.f(.45))), wf); c = g.lerp(c, g.mul((pa, "RGB"), g.add(g.mul(n1, g.f(.35)), g.f(.82))), g.mul((pa, "A"), g.f(.9)))
        ed = g.add(ds, g.mul(g.add(n3, g.f(-.5)), g.f(.8))); c = g.lerp(g.mul(so, g.f(.8)), c, ramp(g, ed, .45, 1.6)); rd = inv(g, ramp(g, ds, -.05, .05)); a = g.mul(g.mul((asp, "RGB"), V3(g, 1.66, 1.74, 1.86)), g.lerp(g.f(.84), g.f(1.16), ramp(g, (m2, "B"), .3, .7))); a = g.mul(a, g.lerp(g.f(1), V3(g, .80, .75, .65), g.mul(ramp(g, ds, -1.4, -.1), g.f(.6))))
        g.out(g.lerp(c, a, rd), MP.MP_BASE_COLOR); g.out(g.lerp(flat(g, (nL, "RGB"), 1.3), (nA, "RGB"), rd), MP.MP_NORMAL); g.out(g.lerp(g.f(.95), g.f(.72), rd), MP.MP_ROUGHNESS); g.out(g.f(.28), MP.MP_SPECULAR); g.done(NAN)
    g = G("M_C_Water", two_sided=True); p1 = g.n("Panner", {"Coordinate": g.world(900)}, speed_x=.010, speed_y=.006); p2 = g.n("Panner", {"Coordinate": g.world(390)}, speed_x=-.014, speed_y=.017); w = g.lerp((g.tex("W1", "T_Water_N", p1, NM), "RGB"), (g.tex("W2", "T_Water_N", p2, NM), "RGB"), g.f(.5)); g.out(flat(g, w, .25), MP.MP_NORMAL); g.out(V3(g, .010, .017, .012), MP.MP_BASE_COLOR); g.out(g.f(.04), MP.MP_ROUGHNESS); g.done()
def prop_mats():
    def m(n, col=None, ro=.5, me=0.0, tx=None, nm=None, us=1.0, glow=0.0, spc=.5):
        g = G(n); vc = g.n("VertexColor"); uv = g.mul(g.n("TextureCoordinate"), g.f(us)); c = V3(g, *col) if col else tint(g, vc)
        if tx: c = g.mul(c, g.mul((g.tex("BaseColor", tx, uv, CL), "RGB"), g.f(1.6)))
        mc = g.tex("M", "T_Macro_M", g.mul(uv, g.f(.8)), MK); g.out(g.mul(c, g.lerp(g.f(.82), g.f(1.1), (mc, "R"))), MP.MP_BASE_COLOR); g.out(sat(g, g.add(g.f(ro - .1), g.mul((mc, "G"), g.f(.22)))) if col else sat(g, g.add((vc, "A"), g.mul((mc, "G"), g.f(.12)))), MP.MP_ROUGHNESS); g.out(g.f(me), MP.MP_METALLIC); g.out(g.f(spc), MP.MP_SPECULAR)
        if nm: g.out((g.tex("Normal", nm, uv, NM), "RGB"), MP.MP_NORMAL)
        if glow: g.out(g.mul(c, g.f(glow)), MP.MP_EMISSIVE_COLOR)
        g.done(NAN, INS)
    m("M_P_Wood", tx="T_P_Wood_BC", nm="T_P_Wood_N", us=1.2); m("M_P_Hay", tx="T_P_Hay_BC", nm="T_P_Hay_N", us=1.0); m("M_P_Rubber"); m("M_P_Plastic"); m("M_P_Lacquer", tx="T_P_Wood_BC", us=1.0); m("M_P_Skin"); m("M_P_Brass", (.72, .50, .20), .28, .95); m("M_P_Pad", (.012, .016, .024), .35); m("M_P_Glow", (.05, .42, 1.0), .4, glow=14.0)
    # 車
    g = G("M_CarPaint", shading_model=S.MSM_CLEAR_COAT); col = g.vec("Color", .43, .006, .009, 1); fr = g.n("Fresnel", exponent=3.0, base_reflect_fraction=.0); g.out(g.mul(g.lerp((col, ""), g.mul((col, ""), g.f(.45)), fr), g.f(.72)), MP.MP_BASE_COLOR); g.out(g.f(.48), MP.MP_METALLIC); g.out(g.f(.30), MP.MP_ROUGHNESS); [g.out(g.f(v_), getattr(MP, a_)) for a_, v_ in (("MP_CUSTOM_DATA0", 1.0), ("MP_CUSTOM_DATA1", .03)) if hasattr(MP, a_)]; g.done(NAN)
    def s(n, col, ro, me=0.0, spc=.5, em=None, glow=None):
        g = G(n); g.out(V3(g, *col), MP.MP_BASE_COLOR); g.out(g.f(ro), MP.MP_ROUGHNESS); g.out(g.f(me), MP.MP_METALLIC); g.out(g.f(spc), MP.MP_SPECULAR)
        if em: g.out(g.mul(V3(g, *em), g.add(g.f(glow[0]), g.mul(g.sc("Glow", 0), g.f(glow[1])))), MP.MP_EMISSIVE_COLOR)
        g.done(NAN)
    s("M_CarPaint2", (.008, .008, .010), .28, .2, .6); s("M_CarGlass", (.004, .006, .007), .03, 0, 1.0); s("M_CarBlack", (.012, .012, .013), .55); s("M_CarInt", (.02, .02, .021), .7); s("M_CarMetal", (.5, .5, .5), .3, 1.0); s("M_CarRed", (.20, .012, .010), .6); s("M_CarCaliper", (.5, .02, .012), .4); s("M_CarDisc", (.32, .32, .33), .35, 1.0); s("M_CarTire", (.012, .012, .012), .82); s("M_CarRim1", (.035, .036, .04), .3, .9); s("M_CarRim2", (.62, .63, .65), .18, 1.0); s("M_CarMirror", (.8, .8, .8), .03, 1.0)
    s("M_CarSignal", (.4, .12, .01), .25); s("M_CarBrake", (.25, .006, .004), .2, em=(1, .02, .008), glow=(1.2, 26.0)); s("M_CarHead", (.8, .82, .84), .1, em=(1, .95, .85), glow=(5.0, 0.0))
    # 特效
    T_ = unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL
    g = G("M_Puff", blend_mode=B.BLEND_TRANSLUCENT, two_sided=True, translucency_lighting_mode=T_); t = g.tex("Mask", "T_P_Puff_M", g.n("TextureCoordinate"), MK); a = g.n("PerInstanceCustomData", data_index=0, const_default_value=1.0); b = g.n("PerInstanceCustomData", data_index=1, const_default_value=1.0); op = g.mul((t, "R"), a); fd = g.n("DepthFade", {"Opacity": sat(g, op)}, fade_distance_default=60.0); h = g.n("PerInstanceCustomData", data_index=2, const_default_value=0.0); hue = sat(g, g.add(g.n("Abs", {"": g.add(g.n("Frac", {"": g.add(g.n("AppendVector", {"A": g.n("AppendVector", {"A": h, "B": g.add(h, g.f(.667))}), "B": g.add(h, g.f(.333))}), g.f(0))}), g.f(-.5))}), g.f(0))); hue = sat(g, g.add(g.mul(hue, g.f(6.0)), g.f(-1.0))); g.out(V3(g, .60, .60, .62), MP.MP_BASE_COLOR); g.out(g.mul(g.mul(hue, b), g.f(2.0)), MP.MP_EMISSIVE_COLOR); g.out(fd, MP.MP_OPACITY); g.out(g.f(1), MP.MP_ROUGHNESS); g.done(INS)
    g = G("M_Skid", blend_mode=B.BLEND_TRANSLUCENT, two_sided=True, translucency_lighting_mode=T_); a = g.n("PerInstanceCustomData", data_index=0, const_default_value=1.0); v = ch(g, g.n("TextureCoordinate"), "g"); e = g.mul(ramp(g, v, 0.0, .2), inv(g, ramp(g, v, .8, 1.0))); m = g.tex("M", "T_Macro_M", g.world(90), MK); g.out(V3(g, .006, .006, .006), MP.MP_BASE_COLOR); g.out(g.mul(g.mul(e, a), g.mul(g.add((m, "R"), g.f(.35)), g.f(.75))), MP.MP_OPACITY); g.out(g.f(.8), MP.MP_ROUGHNESS); g.done(INS)
    g = G("M_Flame", blend_mode=B.BLEND_ADDITIVE, shading_model=S.MSM_UNLIT, two_sided=True); u = ch(g, g.n("TextureCoordinate"), "r"); k = inv(g, u); fl = g.add(g.f(.8), g.mul(g.n("Sine", {"": g.mul(g.n("Time"), g.f(17))}, period=1.0), g.f(.25))); c = g.lerp(V3(g, 1.6, 3.4, 9.0), V3(g, .4, 1.2, 7.0), ramp(g, u, 0.0, .5)); g.out(g.mul(g.mul(c, g.mul(k, k)), g.mul(fl, g.f(4.0))), MP.MP_EMISSIVE_COLOR); g.done(INS)
def mi(n, parent, **tx_):
    p = MA + "/" + n; m = unreal.load_asset(p) if eal.does_asset_exist(p) else tools.create_asset(n, MA, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); mel.set_material_instance_parent(m, unreal.load_asset(MA + "/" + parent))
    for k, t in tx_.items():
        a = unreal.load_asset(T + "/" + t)
        if a: mel.set_material_instance_texture_parameter_value(m, k, a)
        else: err("no tex " + t)
    mel.update_material_instance(m); eal.save_asset(p, False); return m
SLOT = {"Paint": "M_W_Paint", "Glass": "M_W_Glass", "LampC": "M_W_Lamp", "Leaf": "M_T_LeafS", "CWater": "M_C_Water", "CGround": "M_C_Ground", "CGroundOut": "M_C_GroundOut", "CGrass": "M_T_Grass", "Road": "M_R_Road", "KerbR": "M_R_KerbR", "KerbW": "M_R_KerbW", "LineW": "M_R_LineW", "LineY": "M_R_LineY", "RailSteel": "M_R_Rail", "FPuff": "M_Puff", "FSkid": "M_Skid", "FFlame": "M_Flame", "TBark": "M_T_Bark", "TLeaf": "M_T_Leaf", "TPalm": "M_T_PalmBark"}
_mat = {}
def slotmat(k):
    if k in _mat: return _mat[k]
    p = None
    if k in SLOT: p = SLOT[k]
    elif k.startswith("Car"): p = "M_" + k
    elif k.startswith("P") and eal.does_asset_exist(MA + "/M_P_" + k[1:]): p = "M_P_" + k[1:]
    m = unreal.load_asset(MA + "/" + p) if p else None
    if not m:
        if k.startswith("T_"): m = mi(k, "M_W_Tex", BaseColor="T_W_%s_BC" % k[2:], Normal="T_W_%s_N" % k[2:])
        elif k.startswith("SignA_"): m = mi(k, "M_W_SignA", BaseColor="T_S_%s_BC" % k[6:])
        elif k.startswith("Sign_"): m = mi(k, "M_W_Sign", BaseColor="T_S_%s_BC" % k[5:])
        elif k.startswith("Flag_"): m = mi(k, "M_W_Flag", BaseColor="T_S_%s_BC" % k[5:])
    if not m: err("no material for slot " + k); m = unreal.load_asset(MA + "/M_W_Paint")
    _mat[k] = m; return m
def fbxui(nan):
    ui = unreal.FbxImportUI()
    for k, v in dict(automated_import_should_detect_type=False, mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH, import_mesh=True, import_as_skeletal=False, import_materials=False, import_textures=False, import_animations=False).items(): sp(ui, k, v)
    d = ui.get_editor_property("static_mesh_import_data")
    for k, v in dict(import_uniform_scale=100.0, combine_meshes=True, auto_generate_collision=False, generate_lightmap_u_vs=False, build_nanite=nan, vertex_color_import_option=unreal.VertexColorImportOption.REPLACE, normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS).items(): sp(d, k, v, k == "build_nanite")
    return ui
def dest(n): return "/Game/Race/Car" if n.startswith("SM_Car") else "/Game/Race/Prop" if n.startswith("SM_O_") else "/Game/Race/FX" if n in ("SM_Puff", "SM_Skid", "SM_Flame") else ME
def meshes():
    D_ = os.path.join(RAW, "Mesh"); fs = sorted(f for f in os.listdir(D_) if f.endswith(".fbx")); un, uf = fbxui(True), fbxui(False); k = 0
    for i, f in enumerate(fs):
        if i % 15 == 0: status("MESH %d/%d" % (i, len(fs)))
        n = f[:-4]
        if fresh([os.path.join(D_, f)], dest(n) + "/" + n): continue
        try:
            nan = not (n in ("SM_Puff", "SM_Skid", "SM_Flame") or n.startswith(("SM_CGrass", "SM_CG_Water", "SM_R_Line")))
            m, n = imp(os.path.join(D_, f), dest(n), un if nan else uf)
            if not m: err("mesh " + f); continue
            ns = m.get_editor_property("nanite_settings")
            if ns.get_editor_property("enabled") != nan: sp(ns, "enabled", nan); sp(m, "nanite_settings", ns)
            for j, s in enumerate(m.get_editor_property("static_materials")): m.set_material(j, slotmat(str(s.get_editor_property("material_slot_name"))))
            eal.save_asset(dest(n) + "/" + n, False); k += 1
        except Exception: err("mesh " + f, traceback.format_exc()[-500:])
    rep["meshes"] = dict(total=len(fs), done=k)
def tree_mats():
    pass
    def wind(g, w, amp):
        wp = g.n("WorldPosition"); ph = g.add(g.mul(g.n("Time"), g.f(.35)), g.mul(g.add(ch(g, wp, "r"), ch(g, wp, "g")), g.f(1 / 900.0))); q = g.add(g.mul(g.n("Time"), g.f(1.7)), g.mul(g.add(ch(g, wp, "r"), ch(g, wp, "b")), g.f(1 / 70.0)))
        s = g.add(g.mul(g.n("Sine", {"": ph}, period=1.0), g.f(amp)), g.mul(g.n("Sine", {"": q}, period=1.0), g.f(1.1))); g.out(g.mul(V3(g, 1, .55, .1), g.mul(s, w)), MP.MP_WORLD_POSITION_OFFSET)
    def leaf(nm, own):
        # own：葉片貼圖直接取自引擎內建素材
        g = G(nm, shading_model=S.MSM_TWO_SIDED_FOLIAGE, two_sided=True); uv = g.n("TextureCoordinate"); ts = [unreal.load_asset(p) for p in own]
        def smp(t, st):
            if t.get_editor_property("virtual_texture_streaming"): st = {CL: ST.SAMPLERTYPE_VIRTUAL_COLOR, MK: ST.SAMPLERTYPE_VIRTUAL_MASKS, ST.SAMPLERTYPE_LINEAR_COLOR: ST.SAMPLERTYPE_VIRTUAL_LINEAR_COLOR}.get(st, st)
            return g.n("TextureSample", {"UVs": uv}, texture=t, sampler_type=st)
        c = smp(ts[0], CL); n = smp(ts[1], MK if "MASKS" in str(ts[1].get_editor_property("compression_settings")) else ST.SAMPLERTYPE_LINEAR_COLOR)
        rn = g.n("PerInstanceRandom"); cd = g.n("PerInstanceCustomData", data_index=0, const_default_value=1.0); hue = g.lerp(V3(g, .86, 1.0, .62), V3(g, 1.16, 1.02, .70), rn)
        col = g.mul(g.mul((c, "RGB"), hue), g.mul(cd, g.f(.92))); g.out(col, MP.MP_BASE_COLOR); g.out(g.mul(col, V3(g, .95, 1.10, .42)), MP.MP_SUBSURFACE_COLOR); g.out(g.f(.52), MP.MP_ROUGHNESS); g.out(g.f(.35), MP.MP_SPECULAR)
        xy = g.add(g.mul(g.n("AppendVector", {"A": (n, "R"), "B": (n, "G")}), g.f(2.0)), g.f(-1.0)); g.out(g.n("DeriveNormalZ", {"": xy}), MP.MP_NORMAL); wind(g, g.f(1), 5.0); g.done(NAN, INS)
    P_ = "/ProceduralVegetationEditor/SampleAssets/StarterContent"
    leaf("M_T_Leaf", (P_ + "/DeciduousTree_01/Textures/T_LeafTree_01_Foliage_CA", P_ + "/DeciduousTree_01/Textures/T_LeafTree_01_Foliage_NT"))
    g = G("M_T_LeafS", blend_mode=B.BLEND_MASKED, shading_model=S.MSM_TWO_SIDED_FOLIAGE, two_sided=True, opacity_mask_clip_value=.38); vc = g.n("VertexColor"); t = g.tex("BaseColor", "T_CLeaf_BC", g.n("TextureCoordinate"), CL); c = g.mul((t, "RGB"), tint(g, vc)); g.out(c, MP.MP_BASE_COLOR); g.out(g.mul(c, V3(g, .8, 1.0, .4)), MP.MP_SUBSURFACE_COLOR); g.out((t, "A"), MP.MP_OPACITY_MASK); g.out(g.f(.7), MP.MP_ROUGHNESS); g.done(NAN, INS)
    for nm, b, n_, sat_ in (("M_T_Bark", "T_Bark_BC", "T_Bark_N", 1.0), ("M_T_PalmBark", "T_PalmBark_BC", "T_PalmBark_N", 1.0), ("M_T_Bam", None, None, 1.0)):
        g = G(nm); vc = g.n("VertexColor"); uv = g.n("TextureCoordinate"); c = tint(g, vc); m = g.tex("M", "T_Macro_M", g.mul(uv, g.f(.35)), MK)
        if nm == "M_T_Bark":
            ts = [unreal.load_asset(P_ + "/DeciduousTree_01/Textures/Source/T_Bark_01_" + q) for q in "CN"]; vt = [t.get_editor_property("virtual_texture_streaming") for t in ts]; c = g.mul(g.mul((g.n("TextureSample", {"UVs": uv}, texture=ts[0], sampler_type=ST.SAMPLERTYPE_VIRTUAL_COLOR if vt[0] else CL), "RGB"), c), g.add(g.f(.75), g.mul((m, "R"), g.f(.6)))); g.out((g.n("TextureSample", {"UVs": uv}, texture=ts[1], sampler_type=ST.SAMPLERTYPE_VIRTUAL_NORMAL if vt[1] else NM), "RGB"), MP.MP_NORMAL)
        elif b: c = g.mul(g.mul((g.tex("BaseColor", b, uv, CL), "RGB"), c), g.add(g.f(.7), g.mul((m, "R"), g.f(.6)))); g.out(flat(g, (g.tex("Normal", n_, uv, NM), "RGB"), 1.4), MP.MP_NORMAL)
        else: c = g.mul(c, g.add(g.mul(V3(g, .30, .34, .10), g.add(g.f(.5), (m, "R"))), g.f(0)))
        g.out(c, MP.MP_BASE_COLOR); g.out(g.f(.9 if b else .45), MP.MP_ROUGHNESS); wp = g.n("WorldPosition"); g.out(g.mul(V3(g, 1, .55, .1), g.mul(g.n("Sine", {"": g.add(g.mul(g.n("Time"), g.f(.35)), g.mul(g.add(ch(g, wp, "r"), ch(g, wp, "g")), g.f(1 / 900.0)))}, period=1.0), g.mul(g.mul((vc, "A"), (vc, "A")), g.f(5.0)))), MP.MP_WORLD_POSITION_OFFSET); g.done(NAN, INS)
    g = G("M_T_PalmLeaf", shading_model=S.MSM_TWO_SIDED_FOLIAGE, two_sided=True); vc = g.n("VertexColor"); c = g.mul(tint(g, vc), g.lerp(g.f(.8), g.f(1.15), g.n("PerInstanceRandom"))); g.out(c, MP.MP_BASE_COLOR); g.out(g.mul(c, V3(g, 1.1, 1.2, .5)), MP.MP_SUBSURFACE_COLOR); g.out(g.f(.45), MP.MP_ROUGHNESS); wind(g, g.f(1), 6.0); g.done(NAN, INS)
    g = G("M_T_Grass", shading_model=S.MSM_TWO_SIDED_FOLIAGE, two_sided=True); vc = g.n("VertexColor"); c = g.mul(g.lerp(V3(g, .085, .165, .035), V3(g, .190, .235, .065), g.n("PerInstanceRandom")), tint(g, vc)); g.out(c, MP.MP_BASE_COLOR); g.out(g.mul(c, g.f(1.2)), MP.MP_SUBSURFACE_COLOR); g.out(g.f(.7), MP.MP_ROUGHNESS); g.out(g.f(.2), MP.MP_SPECULAR); wind(g, (vc, "A"), 2.0); g.done(INS)
SLOT.update(TBam="M_T_Bam", TPalmLeaf="M_T_PalmLeaf")
def trees_build():
    """把內建素材的小枝（真的葉片模型）掛到樹枝上，合成 Nanite 樹"""
    GE, GA = unreal.GeometryScript_MeshEdits, unreal.GeometryScript_AssetUtils; TW = json.load(open(os.path.join(RAW, "twigs.json"))); CFG = json.load(open(os.path.join(RAW, "leaf.json"))); P_ = "/ProceduralVegetationEditor/SampleAssets/StarterContent/DeciduousTree_01/Instances/"
    def dyn(sm):
        d = unreal.DynamicMesh(); r = GA.copy_mesh_from_static_mesh_v2(sm, d, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD()); return d
    leaf, bark = unreal.load_asset(MA + "/M_T_Leaf"), unreal.load_asset(MA + "/M_T_Bark"); tg = []
    for n in CFG["twigs"]:
        sm = unreal.load_asset(P_ + n); d = dyn(sm); tg.append(d)
    ML = unreal.MathLibrary; st = {}; more, tf = os.path.join(OUT, "more.txt"), os.path.join(OUT, "tries.json"); tries = json.load(open(tf)) if os.path.exists(tf) else {}; made = 0
    if os.path.exists(more): os.remove(more)
    for n, L in TW.items():
        dst = ME + "/" + n.replace("SM_T_", "SM_TT_"); src = os.path.join(RAW, "Mesh", n + ".fbx")
        if not L: continue
        if fresh([src, os.path.join(RAW, "twigs.json"), os.path.join(RAW, "leaf.json")], dst): continue
        with open(more, "w") as f: f.write(n)
        if made: return   # 一次只做一棵，重開編輯器才會把記憶體還回去
        made += 1; tries[n] = tries.get(n, 0) + 1
        with open(tf, "w") as f: json.dump(tries, f)
        if tries[n] > 2: L = L[::2]
        status("TREE " + n); base = unreal.load_asset(ME + "/" + n); d = dyn(base); mats = [s.get_editor_property("material_interface") for s in base.get_editor_property("static_materials")]
        by = {}
        for q in L: by.setdefault(int(q[8]) % len(tg), []).append(q)
        for k, qs in by.items():
            X = []
            for x, y, z, dx, dy, dz, roll, s, _, sq in qs:   # Blender y 反向
                v = unreal.Vector(dx, -dy, dz); a_ = math.radians(roll); r = ML.make_rot_from_zx(v, unreal.Vector(math.cos(a_), math.sin(a_), .31)); f = s * CFG["scale"]; X.append(unreal.Transform(unreal.Vector(x * 100, -y * 100, z * 100), r, unreal.Vector(*[f * sq, f * sq, f])))
            out = GE.append_mesh_transformed_with_materials(d, mats, tg[k], [leaf, bark], X, unreal.Transform()); mats = [m for m in (out[-1] if isinstance(out, tuple) else out)]
        if eal.does_asset_exist(dst): eal.delete_asset(dst)
        t = eal.duplicate_asset(ME + "/" + n, dst); o = unreal.GeometryScriptCopyMeshToAssetOptions(); sp(o, "replace_materials", True); sp(o, "new_materials", mats); sp(o, "enable_recompute_tangents", True, True)
        GA.copy_mesh_to_static_mesh(d, t, o, unreal.GeometryScriptMeshWriteLOD())
        q = t.get_editor_property("nanite_settings"); sp(q, "enabled", True); sp(q, "preserve_area", True, True); sp(q, "shape_preservation", unreal.NaniteShapePreservation.PRESERVE_AREA, True) if hasattr(unreal, "NaniteShapePreservation") else None; sp(t, "nanite_settings", q); eal.save_asset(dst, False); st[n] = [len(L), [m.get_name() if m else None for m in mats], [round(v) for v in t.get_bounding_box().max.to_tuple()]]; rep["trees"] = st; dump()
    if os.path.exists(more): os.remove(more)
def phone_mats():
    """手機沒有 Lumen、Nanite、虛擬貼圖：天空用照片，樹皮用普通貼圖"""
    C = unreal.TextureCompressionSettings; A = unreal.TextureAddress
    for k in ("day", "dusk", "night"):
        n = "T_Sky_%s_BC" % k; f = os.path.join(RAW, "Tex", n + ".png")
        if not has(n) or not fresh([f], T + "/" + n):
            x, _ = imp(f, T)
            if not x: err("sky " + k); continue
        x = unreal.load_asset(T + "/" + n); sp(x, "srgb", True); sp(x, "compression_settings", C.TC_DEFAULT); sp(x, "mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS); sp(x, "address_y", A.TA_CLAMP, True); eal.save_asset(T + "/" + n, False)
    g = G("M_M_Sky", shading_model=S.MSM_UNLIT, two_sided=True); sp(g.m, "is_sky", True, True); d = g.mul(g.n("CameraVectorWS"), g.f(-1.0)); x, y, z = ch(g, d, "r"), ch(g, d, "g"), ch(g, d, "b")
    u = g.mul(g.n("Arctangent2", {"Y": x, "X": g.mul(y, g.f(-1.0))}), g.f(1 / 6.2831853)); v = inv(g, g.mul(g.n("Arcsine", {"": sat(g, z)}), g.f(1 / 1.5707963)))
    t = g.n("TextureSampleParameter2D", {"UVs": g.n("AppendVector", {"A": u, "B": v})}, parameter_name="Sky", texture=unreal.load_asset(T + "/T_Sky_dusk_BC"), sampler_type=CL)
    lum = g.n("Desaturation", {"": (t, "RGB"), "Fraction": g.sc("SkyGrey", 0)}); g.out(g.mul(lum, g.sc("SkyBright", 1.0)), MP.MP_EMISSIVE_COLOR); g.done()
    g = G("M_M_Bark"); uv = g.n("TextureCoordinate"); g.out(g.mul((g.tex("BaseColor", "T_Bark_BC", uv, CL), "RGB"), tint(g, g.n("VertexColor"))), MP.MP_BASE_COLOR); g.out(g.f(.9), MP.MP_ROUGHNESS); g.done(NAN, INS)
    # 手機畫的是 Nanite 的備用模型；樹和路面要留完整，不然會缺葉子、破邊
    FT = getattr(unreal, "NaniteFallbackTarget", None)
    for f in sorted(os.listdir(os.path.join(RAW, "Mesh"))):
        n = f[:-4]
        if not f.endswith(".fbx") or not n.startswith(("SM_T_", "SM_R_", "SM_CG")) : continue
        m = unreal.load_asset(ME + "/" + n)
        if not m: continue
        q = m.get_editor_property("nanite_settings")
        if not q.get_editor_property("enabled") or q.get_editor_property("fallback_percent_triangles") > .99 and rep.get("fb"): continue
        if FT: sp(q, "fallback_target", FT.PERCENT_TRIANGLES, True)
        sp(q, "fallback_percent_triangles", 1.0, True); sp(q, "fallback_relative_error", 0.0, True); sp(m, "nanite_settings", q); eal.save_asset(ME + "/" + n, False)
def level(mob=False):
    MAP = MAPM if mob else globals()["MAP"]
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); ea = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); V0 = unreal.Vector; NOC = unreal.CollisionEnabled.NO_COLLISION
    if eal.does_asset_exist(MAP):
        les.load_level(MAP); [ea.destroy_actor(a) for a in ea.get_all_level_actors() if a.get_actor_label().startswith("NR_")]
    else: les.new_level(MAP)
    def spawn(c, n, p=(0, 0, 0), r=(0, 0, 0)): a = ea.spawn_actor_from_class(c, V0(*p), unreal.Rotator(pitch=r[0], yaw=r[1], roll=r[2])); a.set_actor_label("NR_" + n); return a
    skip = ("SM_O_", "SM_Car", "SM_Puff", "SM_Skid", "SM_Flame", "SM_T_", "SM_CGrass"); k = 0
    for f in sorted(os.listdir(os.path.join(RAW, "Mesh"))):
        n = f[:-4]
        if not f.endswith(".fbx") or n.startswith(skip): continue
        m = unreal.load_asset(ME + "/" + n)
        if not m: err("level no " + n); continue
        a = spawn(unreal.StaticMeshActor, n); c = a.static_mesh_component; c.set_static_mesh(m); sp(c, "mobility", unreal.ComponentMobility.STATIC); c.set_collision_enabled(NOC); k += 1
        if "Water" in n or "Ring" in n or n.startswith("SM_R_Line"): sp(c, "cast_shadow", False)
        if n.endswith(("_D", "_F")) or "Rail" in n or "Line" in n or "Kerb" in n: sp(c, "affect_distance_field_lighting", False, True)
    rep["placed"] = k
    def ism(n, m, inst, cull=None, shadow=True, custom=None):
        a = spawn(unreal.Actor, n); h = sds.k2_gather_subobject_data_for_instance(a)[0]; K = unreal.InstancedStaticMeshComponent if cull is None else unreal.HierarchicalInstancedStaticMeshComponent
        sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=h, new_class=K.static_class())); c = a.get_component_by_class(K)
        if not c: err("no ism " + n); return
        c.set_static_mesh(m); c.set_collision_enabled(NOC); sp(c, "affect_distance_field_lighting", False, True)
        if mob:
            for j, q in enumerate(m.get_editor_property("static_materials")):
                w = q.get_editor_property("material_interface")
                if w and w.get_name() == "M_T_Bark": c.set_material(j, unreal.load_asset(MA + "/M_M_Bark"))
        if cull: c.set_cull_distances(int(cull * .75), int(cull))
        else: sp(c, "world_position_offset_disable_distance", 6000, True)
        if not shadow: sp(c, "cast_shadow", False); sp(c, "affect_dynamic_indirect_lighting", False, True)
        if custom: sp(c, "num_custom_data_floats", 1)
        c.add_instances([unreal.Transform(V0(*i[:3]), unreal.Rotator(pitch=0, yaw=i[3], roll=0), V0(i[4], i[4], i[4])) for i in inst], False, True)
        if custom:
            for j, v in enumerate(custom): c.set_custom_data_value(j, 0, float(v), j == len(custom) - 1)
        rep.setdefault("inst", {}); q = n.split("@")[0]; rep["inst"][q] = rep["inst"].get(q, 0) + c.get_instance_count()
    def cells(L, s):
        d = {}
        for i in L: d.setdefault((int(i[0] // s), int(i[1] // s)), []).append(i)
        return d
    TR = json.load(open(os.path.join(RAW, "trees.json"))); TR = TR if isinstance(TR, dict) else {str(k_): [t[:5] + t[6:] for t in TR if int(t[5]) == k_] for k_ in range(12)}
    for k_, L in TR.items():
        vs = [m for m in (unreal.load_asset(ME + "/SM_TT_%s_%d" % (k_, i)) if not mob and eal.does_asset_exist(ME + "/SM_TT_%s_%d" % (k_, i)) else unreal.load_asset(ME + "/SM_T_%s_%d" % (k_, i)) if eal.does_asset_exist(ME + "/SM_T_%s_%d" % (k_, i)) else None for i in range(2)) if m]
        if not vs: err("tree %s" % k_); continue
        for vi, m in enumerate(vs):
            for ck, l in cells([t for j, t in enumerate(L) if j % len(vs) == vi], 9000 if mob else 20000).items(): ism("T%s_%d@%d_%d" % (k_, vi, *ck), m, l, 26000 if mob else None, custom=[t[5] if len(t) > 5 else 1 for t in l])
    gj = os.path.join(RAW, "grass.json")
    if os.path.exists(gj) and not mob:
        for n, L in json.load(open(gj)).items():
            m = unreal.load_asset(ME + "/" + n)
            if not m: err("grass " + n); continue
            for ck, l in cells(L, 4000).items(): ism("%s@%d_%d" % (n, *ck), m, l, 6500, False)
    if mob:
        q = spawn(unreal.StaticMeshActor, "Sky"); c = q.static_mesh_component; c.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Sphere")); c.set_collision_enabled(NOC); c.set_material(0, unreal.load_asset(MA + "/M_M_Sky")); sp(c, "cast_shadow", False); q.set_actor_scale3d(V0(8000, 8000, 8000))
        s = spawn(unreal.DirectionalLight, "Sun", (0, 0, 9000), (-16, -28.8, 0)).light_component; s.set_mobility(unreal.ComponentMobility.MOVABLE)
        for a_, v in dict(intensity=5.5, use_temperature=True, temperature=3900.0, dynamic_shadow_distance_movable_light=5500.0, dynamic_shadow_cascades=2, cascade_distribution_exponent=2.0, atmosphere_sun_light=False).items(): sp(s, a_, v, True)
        q = spawn(unreal.SkyLight, "SkyLight", (0, 0, 9000)).light_component; q.set_mobility(unreal.ComponentMobility.MOVABLE); sp(q, "source_type", unreal.SkyLightSourceType.SLS_CAPTURED_SCENE, True); sp(q, "real_time_capture", False, True); sp(q, "intensity", 1.0)
        f = spawn(unreal.ExponentialHeightFog, "Fog", (0, 0, 800)).component; [sp(f, a_, v, True) for a_, v in dict(fog_density=.008, fog_height_falloff=.08, enable_volumetric_fog=False).items()]
        pp = spawn(unreal.PostProcessVolume, "Post"); sp(pp, "unbound", True); st = pp.get_editor_property("settings")
        for a_, v in dict(bloom_intensity=.35, vignette_intensity=.25, motion_blur_amount=0.0, lens_flare_intensity=0.0, film_grain_intensity=0.0, ambient_occlusion_intensity=0.0).items():
            if sp(st, "override_" + a_, True, True): sp(st, a_, v, True)
        sp(pp, "settings", st); spawn(unreal.PlayerStart, "Start", (0, 0, 5000)); les.save_current_level(); return
    # 光：傍晚前的斜陽
    s = spawn(unreal.DirectionalLight, "Sun", (0, 0, 9000), (-27, 62, 0)).light_component
    for a_, v in dict(intensity=8.5, light_source_angle=.6, atmosphere_sun_light=True, use_temperature=True, temperature=5200.0, dynamic_shadow_distance_movable_light=20000.0, volumetric_scattering_intensity=1.6, enable_light_shaft_bloom=True, bloom_scale=.08).items(): sp(s, a_, v, True)
    s.set_mobility(unreal.ComponentMobility.MOVABLE); spawn(unreal.SkyAtmosphere, "Atmosphere"); spawn(unreal.VolumetricCloud, "Cloud")
    q = spawn(unreal.SkyLight, "SkyLight", (0, 0, 9000)).light_component; q.set_mobility(unreal.ComponentMobility.MOVABLE); sp(q, "real_time_capture", True); sp(q, "intensity", 1.25)
    f = spawn(unreal.ExponentialHeightFog, "Fog", (0, 0, 800)).component; [sp(f, a_, v, True) for a_, v in dict(fog_density=.010, fog_height_falloff=.10, enable_volumetric_fog=True, volumetric_fog_scattering_distribution=.55, volumetric_fog_extinction_scale=.8, volumetric_fog_distance=9000.0).items()]
    pp = spawn(unreal.PostProcessVolume, "Post"); sp(pp, "unbound", True); st = pp.get_editor_property("settings")
    for a_, v in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_HISTOGRAM, auto_exposure_bias=.25, auto_exposure_min_brightness=0.0, auto_exposure_max_brightness=4.0, auto_exposure_speed_up=2.5, auto_exposure_speed_down=1.5, bloom_intensity=.45, vignette_intensity=.32, motion_blur_amount=.32, motion_blur_max=3.0, lens_flare_intensity=.25, color_saturation=unreal.Vector4(1.02, 1.02, 1.02, 1), color_contrast=unreal.Vector4(1.06, 1.06, 1.06, 1), film_grain_intensity=0.0, lumen_scene_lighting_quality=1.0, lumen_final_gather_quality=1.0, lumen_reflection_quality=1.0, dynamic_global_illumination_method=unreal.DynamicGlobalIlluminationMethod.LUMEN, reflection_method=unreal.ReflectionMethod.LUMEN).items():
        if sp(st, "override_" + a_, True, True): sp(st, a_, v, True)
    sp(pp, "settings", st); spawn(unreal.PlayerStart, "Start", (0, 0, 5000)); les.save_current_level()
def main():
    try: globals()["GROUNDS"] = [tuple(x) for x in json.load(open(os.path.join(RAW, "ground.json")))]
    except Exception as e: err("ground.json", e); globals()["GROUNDS"] = []
    ST_ = os.environ.get("NRSTAGE", "")
    if ST_ == "trees": step("TREES", trees_build); return
    if ST_ == "phone": step("M_WORLD", world_mats); step("M_ROAD", road_mats); step("M_GROUND", ground_mats); step("M_PROP", prop_mats); step("PHONE_MATS", phone_mats); step("PHONE_LEVEL", lambda: level(True)); status("PHONE_DONE"); dump(); return
    if ST_ == "tune": step("M_ROAD", road_mats); step("M_GROUND", ground_mats); step("M_PROP", prop_mats); step("TREEMATS", tree_mats); status("TUNE_DONE"); dump(); return
    if ST_ == "level": step("LEVEL", level); status("LEVEL_DONE"); dump(); return
    if MODE in ("all", "mesh", "look"): step("TEXTURES", textures)
    if MODE in ("all", "look"): step("M_WORLD", world_mats); step("M_ROAD", road_mats); step("M_GROUND", ground_mats); step("M_PROP", prop_mats); step("TREEMATS", tree_mats)
    if MODE in ("all", "mesh"): step("MESHES", meshes)
try: main()
finally: unreal.SystemLibrary.quit_editor()
