"""Blocagem 3D das locações dos episódios 1 a 3 de O Sonho de Ofélia.
Uso: blender -b --factory-startup -P montar-blocagem.py -- 001|002|003 [pasta-de-conferencia]
Gera loc-XXX.blend, loc-XXX.glb e loc-XXX.glb.js. Medidas em metros, estimadas pelas quatro vistas aprovadas.
"""
import bpy, bmesh, sys, os, math, base64
from mathutils import Matrix, Vector
AQUI = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[sys.argv.index("--") + 1:]
DIRECAO = os.environ.get("DIRECAO") == "1"  # monta o arquivo de direção: atores que andam, sentam e levantam
LOC, CONF = args[0], (args[1] if len(args) > 1 else None)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
cena = bpy.context.scene

def colecao(n):
    c = bpy.data.collections.new(n); cena.collection.children.link(c); return c
CEN, CAM = colecao("CENARIO"), colecao("CAMERAS")

CORES = dict(madeira="C99A63", nogueira="5A2E1C", couro="34343A", metal="A9ABAE", tapete="5B5D61", pedra="D8CCBA",
  marmore="E3D5C0", teto="F1ECE4", vidro="9CC4DA", tela="0E1116", vermelho="A3122A", branco="F4F1EA", verde="4C7A45",
  grama="6E9A5C", caminho="8E9499", tecido="B9A48E", porta="EFE7D8", caixao="4A2015", ouro="C79A3B", proposta="6F8FB5",
  pele="D9A98A", destaque="D9A21B",
  ofelia="7C8A2E", hfilho="2F6FD0", hpai="7A1F9C", gertrudes="E0A35A", claudio="138A8A", apolonio="6B4A2B", rose="E0679A", figurante="9B9B9B")
MATS = {}
def mat(n):
    if n in MATS: return MATS[n]
    m = bpy.data.materials.new(n); m.use_nodes = True
    h = CORES[n]; c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    lin = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]
    a = .22 if n == "vidro" else 1
    b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*lin, 1); b.inputs["Roughness"].default_value = .8; b.inputs["Alpha"].default_value = a
    m.diffuse_color = (*lin, a); m.use_backface_culling = True
    if a < 1: m.surface_render_method = "BLENDED"
    MATS[n] = m; return m

class Peca:
    """Junta volumes simples numa malha só."""
    def __init__(s): s.bm, s.ms = bmesh.new(), []
    def _m(s, antes, m):
        if m not in s.ms: s.ms.append(m)
        for f in s.bm.faces:
            if f.index == -1 or f not in antes: f.material_index = s.ms.index(m)
    def _faz(s, m, fn):
        antes = set(s.bm.faces); fn(); s._m(antes, m); return s
    def caixa(s, x, y, z, a, b, c, m, rz=0):
        M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Diagonal((a, b, c, 1))
        return s._faz(m, lambda: bmesh.ops.create_cube(s.bm, size=1, matrix=M))
    def lim(s, x0, x1, y0, y1, z0, z1, m):
        return s.caixa((x0+x1)/2, (y0+y1)/2, (z0+z1)/2, x1-x0, y1-y0, z1-z0, m)
    def bola(s, x, y, z, a, b, c, m):
        return s._faz(m, lambda: bmesh.ops.create_uvsphere(s.bm, u_segments=10, v_segments=6, radius=1, matrix=Matrix.Translation((x, y, z)) @ Matrix.Diagonal((a, b, c, 1))))
    def tubo(s, p, q, r, m, r2=None, n=8):
        p, q = Vector(p), Vector(q); d = q - p
        M = Matrix.Translation((p + q) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        return s._faz(m, lambda: bmesh.ops.create_cone(s.bm, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=d.length, matrix=M))
    def plano(s, pts, m):
        return s._faz(m, lambda: s.bm.faces.new([s.bm.verts.new(p) for p in pts]))
    def malha(s, nome):
        me = bpy.data.meshes.new(nome); s.bm.to_mesh(me); s.bm.free()
        for m in s.ms: me.materials.append(mat(m))
        return me
    def por(s, nome, col=None, loc=(0, 0, 0), rz=0, pai=None): return por(s.malha(nome), nome, col, loc, rz, pai)
def por(me, nome, col=None, loc=(0, 0, 0), rz=0, pai=None):
    o = bpy.data.objects.new(nome, me); (col or CEN).objects.link(o); o.location = loc; o.rotation_euler[2] = rz
    if pai: o.parent = pai
    return o
def parede(nome, p, q, z0, z1, m):  # visível só do lado esquerdo de quem vai de p a q: de fora some, como maquete
    return Peca().plano([(*p, z0), (*p, z1), (*q, z1), (*q, z0)], m).por(nome)
def piso(nome, x0, x1, y0, y1, z, m, baixo=False):
    v = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    return Peca().plano(v[::-1] if baixo else v, m).por(nome)
def rumo(a, b): return math.atan2(b[1] - a[1], b[0] - a[0]) + math.pi / 2

# ---------- atores
def boneco(cor, sentado, alt):
    p = Peca(); k = alt / 1.75
    if sentado:
        q = .50
        for x in (-.1, .1):
            p.tubo((x, .02, q), (x, -.44, q), .075, cor); p.tubo((x, -.44, q), (x, -.46, .04), .055, cor); p.caixa(x, -.51, .04, .09, .24, .08, "couro")
        t = q - .02
    else:
        for x in (-.1, .1): p.tubo((x, 0, .05), (x, 0, .88*k), .06, cor, .085); p.caixa(x, -.05, .04, .1, .27, .08, "couro")
        t = .84*k
    p.tubo((0, 0, t), (0, 0, t+.58*k), .15, cor, .2, 10)
    for x in (-.24, .24): p.tubo((x, 0, t+.55*k), (x, -.12 if not sentado else -.2, t+(.02 if not sentado else .2)), .05, cor)
    p.tubo((0, 0, t+.56*k), (0, 0, t+.68*k), .05, "pele"); p.bola(0, 0, t+.79*k, .095, .11, .13, "pele")
    p.tubo((0, -.1, t+.79*k), (0, -.17, t+.77*k), .03, "pele", 0.005)          # nariz: para onde olha
    topo = t + .92*k
    return p, topo
MOVIMENTOS = ("Idle_Loop", "Idle_Talking_Loop", "Walk_Loop", "Jog_Fwd_Loop", "Sitting_Idle_Loop", "Sitting_Talking_Loop", "Sitting_Exit")
MANEQUIM = {}
def manequim():
    """Manequim e movimentos da Universal Animation Library (Quaternius, CC0)."""
    if not MANEQUIM:
        antes = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(AQUI, "direcao", "manequim", "UAL1_Standard.glb"))
        novos = set(bpy.data.objects) - antes; MANEQUIM["pele"] = bpy.data.objects["Mannequin"]; MANEQUIM["ossos"] = next(o for o in novos if o.type == "ARMATURE")
        MANEQUIM["lixo"] = novos; pele = MANEQUIM["pele"]; grupos_v = [g.name for g in pele.vertex_groups]; pele.modifiers.clear()
        pele.modifiers.new("Leve", "DECIMATE").ratio = .2; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        pele.data = bpy.data.meshes.new_from_object(pele.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); pele.modifiers.clear(); print("manequim", len(pele.data.polygons), "faces")
        assert [g.name for g in pele.vertex_groups] == grupos_v; MANEQUIM["ossos"].animation_data_clear()
        for a in list(bpy.data.actions):
            if a.name in MOVIMENTOS: a.use_fake_user = True
            else: bpy.data.actions.remove(a)
    return MANEQUIM
def vestir(o, quem, h):
    """Troca o boneco de blocos pelo manequim: a malha é o ator; o esqueleto vai junto, por dentro."""
    m = manequim(); velha = o.data; o.data = m["pele"].data; bpy.data.meshes.remove(velha); k = h / 1.83; o.scale = (k, k, k)
    for g in m["pele"].vertex_groups: o.vertex_groups.get(g.name) or o.vertex_groups.new(name=g.name)
    for s, c in zip(o.material_slots, (quem, "couro")): s.link = "OBJECT"; s.material = mat(c)
    e = m["ossos"].copy(); e.name = "OSSOS " + o.name; o.users_collection[0].objects.link(e); e.parent = o; e.matrix_parent_inverse.identity(); e.location = (0, 0, 0)
    if quem in ("ofelia", "gertrudes", "rose"): e.scale = (.9, .94, 1)
    e.show_in_front = False; e.display_type = "WIRE"
    o.modifiers.new("Esqueleto", "ARMATURE").object = e; e.animation_data_clear()
    for b in e.pose.bones: b.rotation_mode = "QUATERNION"
    o["ossos"] = e.name; return 1.83 * k
ELENCO = dict(ofelia=("Ofélia", 1.70), hfilho=("Henrique Filho", 1.83), hpai=("Henrique Pai", 1.80), gertrudes=("Gertrudes", 1.68),
  claudio=("Cláudio", 1.80), apolonio=("Apolônio", 1.74), rose=("Marie Rose", 1.68), figurante=("", 1.72))
def grupo(chave, titulo):
    c = colecao("ATORES " + chave); r = bpy.data.objects.new("GRUPO " + chave, None); c.objects.link(r)
    r["grupo"] = chave; r["titulo"] = titulo; r.empty_display_size = .2; return c, r
def ator(g, quem, pos, olha, sentado=False, nome=None):
    c, r = g; n, h = ELENCO[quem]; n = nome if nome is not None else n
    p, topo = boneco(quem, sentado, h); topo += .6 if n == "Homem de terno" else 0; o = p.por(f"{r['grupo']} {n or 'Figurante'}", c, (*pos, 0), rumo(pos, olha), r)
    if DIRECAO:
        topo = vestir(o, quem, h)
        o["figura"] = 1; o["topo"] = topo; o["sentado0"] = int(sentado); o["giro0"] = o.rotation_euler[2]
    if n:
        o["ator"] = n; o["topo"] = topo; o["cor"] = "#" + CORES[quem]
        t = bpy.data.curves.new("nome", "FONT"); t.body = n; t.size = .2; t.align_x = "CENTER"
        e = bpy.data.objects.new("NOME " + o.name, t); c.objects.link(e); e.location = (*pos, topo + .12); e.rotation_euler = (math.radians(90), 0, 0); t.materials.append(mat("tela"))
        e.constraints.new("COPY_ROTATION").target = CAMS[0]
        if DIRECAO: e.parent = o; e.location = (0, 0, (topo + .08) / o.scale[2]); e.scale = [1 / o.scale[2]] * 3
    return o
def seta(g, pts, cor):
    p = Peca(); z = .03
    for a, b in zip(pts, pts[1:]):
        d = Vector(b) - Vector(a); u = min(d.length, 99); p.caixa((a[0]+b[0])/2, (a[1]+b[1])/2, z, u, .07, .02, cor, math.atan2(d.y, d.x))
    a, b = Vector(pts[-2]), Vector(pts[-1]); d = (b-a).normalized(); n = Vector((-d.y, d.x))
    p.plano([(*(b + n*.17), z+.012), (*(b - n*.17), z+.012), (*(b + d*.34), z+.012)], cor)
    p.por(f"{g[1]['grupo']} trajeto", g[0], pai=g[1])
CAMS = []
def camera(letra, titulo, pos, alvo, hfov, corte=.05):  # corte: ignora o que fica entre a câmera e a sala
    d = bpy.data.cameras.new(letra); o = bpy.data.objects.new(f"VISTA {letra}", d); CAM.objects.link(o)
    d.sensor_fit = "HORIZONTAL"; d.angle = math.radians(hfov); d.clip_start = corte; d.clip_end = 300; d.display_size = .4
    o.location = pos; o.rotation_euler = (Vector(alvo) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    o["alvo"] = (Vector(alvo) - Vector(pos)).length; o["vista"] = letra; o["titulo"] = titulo; CAMS.append(o)

# ---------- peças repetidas
def cadeira_conselho(cor="couro"):
    p = Peca(); p.caixa(0, 0, .47, .54, .52, .09, cor); p.caixa(0, .27, .82, .52, .08, .66, cor)
    for x in (-.31, .31): p.caixa(x, .02, .67, .04, .42, .04, "metal"); p.caixa(x, .1, .56, .03, .04, .2, "metal")
    p.tubo((0, 0, .06), (0, 0, .43), .035, "metal"); p.caixa(0, 0, .05, .62, .06, .04, "metal"); p.caixa(0, 0, .05, .06, .62, .04, "metal"); return p
def coroa(alt=1.75, furo=False):
    p = Peca(); z = alt - .42
    for x, y in ((-.28, -.12), (.28, -.12), (0, .3)): p.tubo((x, y, 0), (0, 0, z+.1), .014, "couro", n=6)
    p.bola(0, -.03, z, .38, .1, .5, "verde")
    for i in range(11):
        a = i * 2*math.pi/11; p.bola(.24*math.cos(a), -.11, z+.33*math.sin(a), .085, .06, .085, "vermelho" if i % 2 else "branco")
    if not furo: p.bola(0, -.12, z, .14, .06, .16, "branco")
    p.caixa(0, -.14, z-.48, .13, .02, .45, "branco"); return p
def banco(l=1.6):
    p = Peca(); p.caixa(0, 0, .33, l, .55, .26, "tecido"); p.caixa(0, 0, .17, l-.05, .5, .06, "nogueira")
    for x in (-l/2+.06, l/2-.06):
        for y in (-.2, .2): p.caixa(x, y, .07, .06, .06, .14, "nogueira")
    return p
def arvore(x, y, z, s):
    Peca().tubo((0, 0, 0), (0, 0, 2.2*s), .13*s, "nogueira").bola(0, 0, 3.1*s, 1.5*s, 1.4*s, 1.3*s, "verde").por("Árvore", loc=(x, y, z))

# ================= LOCAÇÕES
def loc001():
    X0, X1, Y0, Y1, H = -3.6, 3.6, -5.0, 5.3, 3.0; CY = .8
    camera("M", "Maquete", (8.6, -11.5, 10.5), (0, .1, .4), 44); camera("P", "Planta", (0, .14, 21), (0, .15, 0), 55)
    camera("A", "Cabeceira e logo", (.05, -6.6, 1.62), (.05, 5.3, 1.28), 64, 1.7)
    camera("B", "Fachada de vidro", (-4.9, .9, 1.55), (3.6, .9, 1.3), 73, 1.85)
    camera("C", "Tela e aparador", (6.2, .9, 1.55), (-3.6, .9, 1.35), 63, 2.75)
    camera("D", "Esquina de vidro", (.05, 7.9, 1.62), (.05, -5, 1.28), 64, 2.75)
    piso("Piso de pedra", X0, X1, Y0, Y1, 0, "pedra"); piso("Tapete", -2.5, 2.4, -3.4, 4.8, .012, "tapete"); piso("Teto", X0, X1, Y0, Y1, H, "teto", True)
    parede("Parede do logo", (X1, Y1), (X0, Y1), 0, H, "madeira"); parede("Parede da tela", (X0, Y1), (X0, Y0), 0, H, "madeira")
    parede("Vidro lateral", (X1, Y0), (X1, Y1), 0, H, "vidro"); parede("Vidro do fundo", (X0, Y0), (X1, Y0), 0, H, "vidro")
    p = Peca()
    for i in range(9): p.caixa(X1, Y0+(Y1-Y0)*i/8, H/2, .1, .06, H, "metal")
    for i in range(1, 5): p.caixa(X0+(X1-X0)*i/5, Y0, H/2, .06, .1, H, "metal")
    p.por("Montantes verticais")
    Peca().lim(X0, X0+.07, -2.65, .87, 1.13, 2.57, "tela").por("Tela")
    Peca().lim(X0, X0+.45, -3.6, 2.8, 0, .85, "madeira").por("Aparador")
    Peca().lim(X0+.1, X0+.32, 1.1, 1.32, .85, 1.15, "pedra").lim(X0+.1, X0+.32, 1.4, 1.65, .85, 1.42, "pedra").por("Blocos de pedra")
    Peca().lim(X0, X0+.04, 2.95, 4.7, 0, 2.5, "nogueira").lim(X0+.01, X0+.06, 2.99, 4.66, 0, 2.46, "madeira").lim(X0+.06, X0+.12, 3.75, 3.95, 1.02, 1.06, "metal").por("Porta")
    # logo em volume simples: monograma e duas linhas de nome
    t = bpy.data.curves.new("logo", "FONT"); t.body = "GA"; t.size = 1.05; t.align_x = "CENTER"; t.extrude = .03
    for corpo, tam, z, cor in (("GA", 1.0, 1.85, "vermelho"), ("GRUPO", .2, 1.6, "tela"), ("AZEVEDO", .36, 1.2, "tela")):
        t = bpy.data.curves.new("logo", "FONT"); t.body = corpo; t.size = tam; t.align_x = "CENTER"; t.extrude = .025; t.resolution_u = 3
        o = bpy.data.objects.new("tmp", t); cena.collection.objects.link(o); bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
        me.materials.clear(); me.materials.append(mat(cor)); e = por(me, "Logo " + corpo, loc=(.1, Y1-.04, z)); e.rotation_euler = (math.radians(90), 0, 0)
    L, W = 6.2, 2.1
    p = Peca().caixa(0, CY, .72, W, L-.3, .07, "nogueira").caixa(0, CY, .72, W-.3, L, .07, "nogueira").caixa(0, CY, .1, .2, L-1.6, .08, "metal")
    for s in (-1, 1):
        for x in (-1, 1): p.tubo((x*.35, CY+s*(L/2-.95), .05), (x*.72, CY+s*(L/2-.8), .69), .09, "metal", n=4)
    for y in (-1.2, 1.2): p.caixa(0, CY+y, .76, .4, .26, .012, "metal")
    p.por("Mesa")
    ch, pr = cadeira_conselho().malha("Cadeira"), cadeira_conselho("destaque").malha("Cadeira do presidente")
    ys = [CY - 2.45 + .98*i for i in range(6)]
    E, D = [(-1.32, y) for y in ys], [(1.32, y) for y in ys]          # E = lado da tela, D = lado das janelas; 1 é a mais longe do logo
    for i, q in enumerate(E): por(ch, f"Cadeira tela {i+1}", loc=(*q, 0), rz=rumo(q, (0, q[1])))
    for i, q in enumerate(D): por(ch, f"Cadeira janela {i+1}", loc=(*q, 0), rz=rumo(q, (0, q[1])))
    PRES, PE = (0, CY+L/2+.28), (.25, CY-L/2-.45)
    por(pr, "Cadeira do presidente", loc=(*PRES, 0), rz=rumo(PRES, (0, 0))); por(ch, "Cadeira do pé da mesa", loc=(*PE, 0), rz=rumo(PE, (.25, 0)))
    def laptop(g):
        Peca().caixa(0, 0, .77, .36, .25, .02, "metal").caixa(0, .13, .89, .36, .02, .24, "tela").por(g[1]["grupo"]+" Laptop", g[0], (-.45, CY-L/2+.35, 0), math.pi, g[1])
    porta = (X0+.55, 3.8); of = (-.65, CY-L/2-.4)
    a = grupo("1.1 A", "Cena 1.1 · Apresentação"); b = grupo("1.1 B", "Cena 1.1 · Confronto, depois das saídas"); c = grupo("3.1", "Cena 3.1 · Cadeira do presidente vazia")
    for g in (a, b, c): laptop(g) if g is not c else None
    def s(g, q, p): ator(g, q, p, (0, p[1]) if q == "figurante" else of, True)
    ator(a, "ofelia", of, (0, 2)); ator(a, "hpai", (-1.0, CY+L/2+.35), of)
    s(a, "apolonio", E[0]); s(a, "claudio", E[2]); s(a, "gertrudes", D[0]); s(a, "hfilho", D[2])
    seta(a, [(-1.35, CY+L/2+.3), porta], "hpai")
    for g in (a, b):
        for q in (E[4], D[4], D[5]): s(g, "figurante", q)
    ator(b, "ofelia", of, D[0]); s(b, "gertrudes", D[0])
    seta(b, [(-1.85, E[0][1]), (-2.45, E[0][1]+.5), (-2.45, 3.4), porta], "apolonio"); seta(b, [(-1.85, E[2][1]), (-2.2, E[2][1]+.4), (-2.2, 3.2), (porta[0]+.1, porta[1]-.15)], "claudio")
    seta(b, [(1.9, D[2][1]), (2.1, 4.75), (-1.9, 4.75), (porta[0]+.2, porta[1]+.2)], "hfilho")
    tela = (X0, -.9)
    ator(c, "ofelia", of, D[2]); ator(c, "claudio", E[5], D[2], True); ator(c, "gertrudes", D[0], of, True); ator(c, "hfilho", D[2], tela, True)
    seta(c, [porta, (-2.45, 3.4), (-2.45, -2.4), (of[0]-.45, of[1])], "ofelia")

def loc002():
    X0, X1, Y0, Y1, H = -4.2, 4.2, -6.0, 5.0, 3.3
    camera("M", "Maquete", (9.6, -13, 11.5), (0, -.3, .3), 44); camera("P", "Planta", (0, -.51, 23), (0, -.5, 0), 55)
    camera("A", "Vista lateral", (-.5, -3.1, 1.8), (.3, 5, 1.0), 76)
    camera("B", "Contraplano", (.3, 7.0, 1.8), (.3, -6, 1.0), 66, 2.75)
    camera("C", "Entrada", (4.6, .7, 1.75), (-4.2, .0, 1.2), 78, .5)
    camera("D", "Caixão e coroas", (-3.2, -1.6, 1.75), (1.7, 5, 1.1), 74)
    piso("Piso de mármore", X0, X1, Y0, Y1, 0, "marmore"); piso("Teto", X0, X1, Y0, Y1, H, "teto", True)
    parede("Parede das coroas", (X1, Y1), (X0, Y1), 0, H, "marmore"); parede("Parede dos bancos", (X0, Y1), (X0, Y0), 0, H, "marmore")
    parede("Parede da entrada", (X0, Y0), (X1, Y0), 0, H, "marmore"); parede("Vidro para o jardim", (X1, Y0), (X1, Y1), 0, H, "vidro")
    p = Peca()
    for i in range(8): p.caixa(X1, Y0+(Y1-Y0)*i/7, H/2, .08, .06, H, "couro")
    p.por("Montantes")
    Peca().lim(-1.1, 1.7, Y0, Y0+.05, 0, 2.65, "tecido").lim(-.9, .28, Y0+.01, Y0+.08, 0, 2.45, "porta").lim(.32, 1.5, Y0+.01, Y0+.08, 0, 2.45, "porta").lim(.18, .22, Y0+.08, Y0+.13, .9, 1.5, "metal").lim(.38, .42, Y0+.08, Y0+.13, .9, 1.5, "metal").por("Porta dupla")
    cx, cy = .3, 2.9
    Peca().caixa(cx, cy, .22, 3.3, 1.4, .44, "pedra").por("Base de mármore")
    p = Peca().caixa(cx, cy, .52, 2.3, .82, .14, "caixao").caixa(cx, cy, .77, 2.2, .74, .38, "caixao").caixa(cx, cy, .99, 2.32, .84, .07, "caixao").caixa(cx, cy, 1.06, 2.0, .55, .08, "caixao")
    for x in (-.75, 0, .75):
        for s in (-1, 1): p.caixa(cx+x, cy+s*.4, .78, .3, .05, .04, "ouro")
    for i in range(13): p.bola(cx-.55+(i % 7)*.18, cy-.12+.22*(i//7), 1.17+.05*(i % 2), .14, .13, .11, ("vermelho", "branco", "verde")[i % 3])
    p.por("Caixão com flores")
    co, cf = coroa().malha("Coroa"), coroa(1.85, True).malha("Coroa aberta")
    for i, (x, m) in enumerate(((-2.9, co), (-1.4, cf), (1.4, cf), (2.9, co))): por(m, f"Coroa fundo {i+1}", loc=(x, Y1-.45, 0))
    for i, (y, m) in enumerate(((-4.0, co), (-1.7, co), (1.6, cf), (3.3, co))): por(m, f"Coroa lateral {i+1}", loc=(X0+.45, y, 0), rz=math.pi/2)
    bc = banco(2.0).malha("Banco")
    for i, y in enumerate((-3.6, -.8)): por(bc, f"Banco encostado {i+1}", loc=(X0+1.05, y, 0), rz=math.pi/2)
    # fileiras: não existem nas referências; são a base que falta para o roteiro
    p = Peca().caixa(0, 0, .45, .5, .48, .07, "proposta").caixa(0, .23, .75, .5, .05, .55, "proposta")
    for x in (-.22, .22):
        for y in (-.2, .2): p.caixa(x, y, .21, .04, .04, .42, "couro")
    cd = p.malha("Cadeira proposta"); A = {}
    for f, y in enumerate((.55, -.6, -1.75)):
        for lado, xs in (("E", (-.45, -1.05, -1.65, -2.25)), ("D", (1.05, 1.65, 2.25, 2.85))):
            for k, x in enumerate(xs): A[f+1, lado, k+1] = (x, y); por(cd, f"PROPOSTA fileira {f+1} {lado}{k+1}", loc=(x, y, 0), rz=math.pi)
    cx_ = lambda q: (q[0], 5)
    a = grupo("2.1 A", "Cena 2.1 · Rose chama Ofélia"); b = grupo("2.1 B", "Cena 2.1 · Ofélia ao lado de Henrique")
    # Henrique vê Ofélia por cima do ombro do homem: os três ficam na mesma linha
    H1, R1, G1 = A[1, "D", 1], A[1, "D", 2], A[1, "E", 2]; fundo = (-2.3, -3.7); homem = (.42, -.18)
    ator(a, "hfilho", H1, homem, True); ator(a, "rose", R1, fundo, True); ator(a, "gertrudes", G1, cx_(G1), True); ator(a, "figurante", homem, H1, nome="Homem de terno"); ator(a, "ofelia", fundo, H1)
    seta(a, [(fundo[0]+.35, fundo[1]+.05), (.3, -3.2), (.3, 1.25), (R1[0]-.35, R1[1]+.7)], "ofelia"); seta(a, [(R1[0]+.05, R1[1]+.75), (.9, 1.6), (G1[0]+.5, 1.45)], "rose")
    ator(b, "hfilho", H1, R1, True); ator(b, "ofelia", R1, H1, True); ator(b, "gertrudes", G1, (-.6, 1.5), True); ator(b, "rose", (-.55, 1.45), G1); ator(b, "figurante", (-1.5, 1.6), G1, nome="Homem de terno")
    Peca().caixa(-.2, 1.42, .72, .1, .3, .22, "couro").por("2.1 B Bolsa de Gertrudes", b[0], pai=b[1])
    for g in (a, b):
        for k in ((1, "E", 4), (1, "D", 4), (2, "E", 1), (2, "E", 3), (2, "D", 2), (2, "D", 3), (3, "E", 2), (3, "D", 1), (3, "D", 4)): ator(g, "figurante", A[k], cx_(A[k]), True)

def loc003():
    X0, Y0, H = -13.0, -4.6, 3.0
    camera("M", "Maquete", (-9.5, -13, 8.5), (-2.6, -1.6, .5), 50); camera("P", "Planta", (-3, -2.61, 19), (-3, -2.6, 0), 55)
    camera("A", "Bebedouro", (-2.2, -4.35, 1.6), (-.44, 0, 1.2), 92)
    camera("B", "Vista reversa", (1.6, -1.9, 1.6), (-13, -3.2, 1.2), 91, 2.15)
    camera("C", "Jardim", (-3.1, 2.4, 1.6), (-3.1, -9, 1.1), 84, 3.14)
    camera("D", "Porta", (-4.6, -1.4, 1.6), (0, -2.63, 1.25), 93)
    piso("Piso da galeria", X0, 0, Y0, 0, 0, "marmore"); piso("Teto", X0, 0, Y0-.4, 0, H, "teto", True)
    # parede do bebedouro com nicho
    NX0, NX1, NZ0, NZ1, F = -1.9, -.55, .95, 2.35, .42
    parede("Parede do bebedouro 1", (NX0, 0), (X0, 0), 0, H, "marmore"); parede("Parede do bebedouro 2", (0, 0), (NX1, 0), 0, H, "marmore")
    parede("Parede sob o nicho", (NX1, 0), (NX0, 0), 0, NZ0, "marmore"); parede("Parede sobre o nicho", (NX1, 0), (NX0, 0), NZ1, H, "marmore")
    parede("Fundo do nicho", (NX1, F), (NX0, F), NZ0, NZ1, "tecido"); parede("Lado do nicho 1", (NX1, 0), (NX1, F), NZ0, NZ1, "tecido"); parede("Lado do nicho 2", (NX0, F), (NX0, 0), NZ0, NZ1, "tecido")
    piso("Teto do nicho", NX0, NX1, 0, F, NZ1, "tecido", True)
    Peca().lim(NX0-.05, NX1+.05, -.18, F, NZ0-.14, NZ0, "pedra").por("Bancada do nicho")
    Peca().lim(-1.6, -1.25, .0, .34, NZ0, NZ0+.62, "metal").lim(-1.55, -1.3, -.03, .0, NZ0+.12, NZ0+.4, "couro").por("Bebedouro")
    Peca().tubo((-.98, .12, NZ0), (-.98, .12, NZ0+.22), .05, "metal").tubo((-.98, .12, NZ0+.22), (-.98, .12, NZ0+.34), .045, "branco").tubo((-.84, .12, NZ0), (-.84, .12, NZ0+.22), .05, "metal").tubo((-.84, .12, NZ0+.22), (-.84, .12, NZ0+.34), .045, "branco").por("Copos")
    banco(1.7).por("Banco", loc=(-2.88, -.4, 0))
    # parede da porta, com vão de verdade
    PY0, PY1, PH = -2.8, -.5, 2.45
    parede("Parede da porta 1", (0, Y0), (0, PY0), 0, H, "marmore"); parede("Parede da porta 2", (0, PY1), (0, 0), 0, H, "marmore"); parede("Parede sobre a porta", (0, PY0), (0, PY1), PH, H, "marmore")
    Peca().lim(-.05, .12, PY0-.18, PY0, 0, PH+.18, "tecido").lim(-.05, .12, PY1, PY1+.18, 0, PH+.18, "tecido").lim(-.05, .12, PY0, PY1, PH, PH+.18, "tecido").por("Batente")
    m = (PY0+PY1)/2
    Peca().lim(.02, .08, PY0, m, 0, PH, "porta").lim(-.05, .02, m-.2, m-.16, .9, 1.5, "metal").por("Folha fechada")
    Peca().caixa(0, -.575, PH/2, .06, 1.15, PH, "porta").caixa(-.05, -1.0, 1.2, .05, .04, .6, "metal").por("Folha aberta", loc=(.06, PY1, 0), rz=math.radians(68))
    piso("Piso dentro da capela", 0, 3.6, -4.2, .8, 0, "marmore"); coroa().por("Coroa dentro da capela", loc=(3.1, -1.0, 0), rz=-math.pi/2)
    co = coroa(1.85).malha("Coroa")
    for i, y in enumerate((-3.35, -4.1)): por(co, f"Coroa da galeria {i+1}", loc=(-.42, y, 0), rz=-math.pi/2)
    p = Peca().tubo((X0, Y0, 1.08), (0, Y0, 1.08), .03, "metal").lim(X0, 0, Y0-.03, Y0+.03, 0, .06, "metal")
    for i in range(10): p.caixa(X0*i/9-.03, Y0, .54, .05, .05, 1.08, "metal")
    p.por("Guarda-corpo"); Peca().plano([(X0, Y0, .08), (0, Y0, .08), (0, Y0, 1.03), (X0, Y0, 1.03)], "vidro").plano([(X0, Y0, 1.03), (0, Y0, 1.03), (0, Y0, .08), (X0, Y0, .08)], "vidro").por("Vidro do guarda-corpo")
    Peca().lim(X0, X0+.25, Y0, Y0+.5, 0, H, "marmore").lim(X0, X0+.25, -.6, 0, 0, H, "marmore").por("Portal do corredor")
    Peca().lim(X0, 0, Y0, 0, -1.1, -.01, "pedra").por("Base da galeria")
    piso("Jardim", -20, 8, -26, Y0-.05, -1.1, "grama")
    p = Peca(); c = [(7, -8.5), (2, -9.5), (-3, -12), (-7, -14.5), (-12, -15.5), (-20, -18)]
    for u, v in zip(c, c[1:]): p.plano([(u[0], u[1]-.8, -1.08), (u[0], u[1]+.8, -1.08), (v[0], v[1]+.8, -1.08), (v[0], v[1]-.8, -1.08)], "caminho")
    p.por("Caminho molhado")
    for x, y, s in ((3.5, -12.5, 1.1), (-1.2, -15.5, 1.2), (-5.5, -10, 1), (-10, -11, 1.25), (-14.5, -13, 1.2), (-8, -20, 1.3), (4, -20, 1.3), (-16, -21, 1.4)): arvore(x, y, -1.1, s)
    a = grupo("2.2 A", "Cena 2.2 · Ofélia e Rose no bebedouro"); b = grupo("2.2 B", "Cena 2.2 · Rose e Gertrudes")
    O, R, HF = (-.95, -.85), (-1.95, -1.0), (1.3, -1.35)
    ator(a, "ofelia", O, R); ator(a, "rose", R, O); ator(a, "hfilho", HF, O); seta(a, [(-.7, -1.15), (-.35, -1.3), (.55, -1.35)], "ofelia")
    G = (-.95, -1.15); ator(b, "rose", R, G); ator(b, "gertrudes", G, R); ator(b, "ofelia", (1.25, -.95), (3, -1.6)); ator(b, "hfilho", (1.85, -1.5), (1.25, -.95)); seta(b, [(.6, -1.5), (-.1, -1.45), (-.5, -1.3)], "gertrudes")

{"001": loc001, "002": loc002, "003": loc003}[LOC]()

# ---------- cena do Blender, arquivo e exportação
s = bpy.data.lights.new("Sol", "SUN"); s.energy = 3; o = bpy.data.objects.new("Sol", s); cena.collection.objects.link(o); o.rotation_euler = (.7, .3, .6)
cena.camera = CAMS[0]; cena.render.resolution_x, cena.render.resolution_y = 1600, 900
cena.render.engine = "BLENDER_WORKBENCH"; sh = cena.display.shading
sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_cavity = True; sh.show_object_outline = True; sh.show_backface_culling = True; sh.background_type = "VIEWPORT"; sh.background_color = (.80, .86, .90)
cena.view_settings.view_transform = "Standard"
grupos = [c for c in bpy.data.collections if c.name.startswith("ATORES")]
for i, c in enumerate(grupos): c.hide_render = i > 0
def visivel(c, v):
    bpy.context.view_layer.layer_collection.children[c.name].hide_viewport = not v
for i, c in enumerate(grupos): visivel(c, i == 0)
base = os.path.join(AQUI, f"loc-{LOC}")
if DIRECAO:
    alvo = os.path.join(AQUI, "direcao", f"loc-{LOC}-direcao.blend")
    if os.path.exists(alvo): sys.exit("Já existe, e pode ter trabalho do Mestre: " + alvo)
    for x in MANEQUIM["lixo"]: bpy.data.objects.remove(x)
    bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=alvo, compress=True); print("PRONTO", LOC, "direção"); sys.exit(0)
if CONF:
    for k in CAMS:
        cena.camera = k; cena.render.filepath = os.path.join(CONF, f"r{LOC}{k['vista']}.png"); cena.render.resolution_percentage = 56; bpy.ops.render.render(write_still=True)
    d = bpy.data.cameras.new("planta"); q = bpy.data.objects.new("PLANTA", d); cena.collection.objects.link(q); d.type = "ORTHO"; d.ortho_scale = 20
    q.location = {"001": (0, 0, 30), "002": (0, -.5, 30), "003": (-4.5, -4, 30)}[LOC]; cena.camera = q
    for c in grupos:
        for e in grupos: e.hide_render = e is not c
        cena.render.filepath = os.path.join(CONF, f"p{LOC}-{grupos.index(c)}.png"); bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(q); cena.render.resolution_percentage = 100
    for i, c in enumerate(grupos): c.hide_render = i > 0
cena.render.filepath = base + ".webp"; cena.render.image_settings.file_format = "WEBP"; cena.render.image_settings.quality = 82; cena.camera = CAMS[0]
bpy.ops.render.render(write_still=True)
for w in bpy.data.window_managers[0].windows if bpy.data.window_managers else []:
    for ar in w.screen.areas:
        if ar.type == "VIEW_3D":
            sp = ar.spaces.active; sp.shading.type = "SOLID"; sp.shading.color_type = "MATERIAL"; sp.shading.show_backface_culling = True; sp.region_3d.view_perspective = "CAMERA"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=base + ".blend", compress=True, check_existing=False)
for i, c in enumerate(grupos): visivel(c, True)
for x in [x for x in bpy.data.objects if x.name.startswith("NOME ")]: bpy.data.objects.remove(x)
bpy.ops.export_scene.gltf(filepath=base + ".glb", export_format="GLB", export_cameras=True, export_extras=True, export_apply=True, export_animations=False, export_texcoords=False, export_lights=False)
with open(base + ".glb", "rb") as f, open(base + ".glb.js", "w") as g: g.write(f'(window.BLOCO3D=window.BLOCO3D||{{}})["{LOC}"]="{base64.b64encode(f.read()).decode()}";\n')
print("PRONTO", LOC, os.path.getsize(base + ".glb") // 1024, "KB", len(bpy.data.objects), "objetos")
