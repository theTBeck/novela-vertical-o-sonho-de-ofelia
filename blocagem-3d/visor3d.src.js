// Visualizador da blocagem 3D do documento mestre. Fonte de visor3d.js.
// Montar: esbuild visor3d.src.js --bundle --minify --format=iife --outfile=visor3d.js (com three instalado)
import * as T from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

const ORDEM = ["M", "P", "A", "B", "C", "D"];

function placa(nome, cor, topo) {
  const c = document.createElement("canvas"), x = c.getContext("2d"), f = "600 40px system-ui, sans-serif";
  x.font = f; c.width = Math.ceil(x.measureText(nome).width) + 62; c.height = 60;
  x.font = f; x.fillStyle = "rgba(255,252,247,.94)"; x.beginPath(); x.roundRect(0, 0, c.width, 60, 10); x.fill();
  x.fillStyle = cor; x.beginPath(); x.arc(28, 30, 13, 0, 7); x.fill();
  x.fillStyle = "#1a1814"; x.textBaseline = "middle"; x.fillText(nome, 50, 32);
  const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace;
  const s = new T.Sprite(new T.SpriteMaterial({ map: t, depthTest: false, sizeAttenuation: false, toneMapped: false }));
  s.userData.razao = c.width / 60; s.center.set(.5, 0); s.position.y = topo + .08; s.renderOrder = 9; return s;
}
const botao = (txt, pai, fn) => {
  const b = document.createElement("button"); b.type = "button"; b.className = "chip"; b.textContent = txt; b.setAttribute("aria-pressed", "false");
  b.addEventListener("click", fn); pai.append(b); return b;
};
const fila = (caixa, rotulo) => {
  const d = document.createElement("div"); d.className = "chips"; d.setAttribute("role", "group"); d.setAttribute("aria-label", rotulo); caixa.append(d); return d;
};
const marcar = (lista, i) => lista.forEach((b, k) => b.setAttribute("aria-pressed", String(k === i)));

window.abrirBloco3D = async function (caixa, base64) {
  const dados = Uint8Array.from(atob(base64), c => c.charCodeAt(0)).buffer;
  const gltf = await new GLTFLoader().parseAsync(dados, "");
  const raiz = gltf.scene, palco = caixa.querySelector(".palco3d"), painel = caixa.querySelector(".comandos3d");
  const render = new T.WebGLRenderer({ antialias: true });
  render.setPixelRatio(Math.min(devicePixelRatio, 2));
  const cena = new T.Scene(); cena.background = new T.Color("#dbe5ea");
  cena.add(raiz, new T.HemisphereLight("#ffffff", "#b9ad9c", 2.1));
  const sol = new T.DirectionalLight("#ffffff", 1.5); sol.position.set(5, 12, 8); cena.add(sol);
  const cam = new T.PerspectiveCamera(50, 1, .05, 300);
  const tela = render.domElement; tela.tabIndex = 0; tela.setAttribute("role", "img");
  tela.setAttribute("aria-label", "Maquete 3D: " + caixa.dataset.nome + ". Setas giram; mais e menos aproximam.");
  const ctl = new OrbitControls(cam, tela);

  const grupos = [], vistas = [], placas = [];
  raiz.traverse(o => {
    if (o.userData.grupo) grupos.push(o);
    if (o.userData.vista) vistas.push(o);
    if (o.userData.ator) placas.push([o, placa(o.userData.ator, o.userData.cor, o.userData.topo)]);
  });
  placas.forEach(([o, s]) => o.add(s));
  grupos.sort((a, b) => a.userData.grupo.localeCompare(b.userData.grupo));
  vistas.sort((a, b) => ORDEM.indexOf(a.userData.vista) - ORDEM.indexOf(b.userData.vista));
  raiz.updateMatrixWorld(true);

  let abertura = 1, pedido = 0;
  const pintar = () => { if (!pedido) pedido = requestAnimationFrame(() => { pedido = 0; render.render(cena, cam); }); };
  function lente() {
    const w = palco.clientWidth, h = palco.clientHeight; if (!w || !h) return;
    render.setSize(w, h, false); cam.aspect = w / h;
    cam.fov = T.MathUtils.radToDeg(2 * Math.atan(abertura / cam.aspect));  // a largura do quadro é sempre a da vista
    cam.updateProjectionMatrix();
    const alt = 2 * Math.tan(T.MathUtils.degToRad(cam.fov / 2)) * (w < 600 ? 17 : 22) / h;
    placas.forEach(([, s]) => s.scale.set(alt * s.userData.razao, alt, 1));
    pintar();
  }
  let bVistas = [], bGrupos = [];
  function irPara(i) {
    const v = vistas[i], c = v.isCamera ? v : v.getObjectByProperty("isCamera", true);
    abertura = Math.tan(T.MathUtils.degToRad(c.fov / 2)) * c.aspect;
    c.getWorldPosition(cam.position); cam.near = c.near;
    const d = c.getWorldDirection(new T.Vector3());
    ctl.target.copy(cam.position).addScaledVector(d, v.userData.alvo);
    ctl.update(); lente(); marcar(bVistas, i);
  }
  const cenaDe = i => { grupos.forEach((g, k) => { g.visible = k === i; }); marcar(bGrupos, i); pintar(); };

  const f1 = fila(painel, "Marcação dos atores"); bGrupos = grupos.map((g, i) => botao(g.userData.titulo, f1, () => cenaDe(i)));
  const f2 = fila(painel, "Vista"); bVistas = vistas.map((v, i) => botao("ABCD".includes(v.userData.vista) ? v.userData.vista + " · " + v.userData.titulo : v.userData.titulo, f2, () => irPara(i)));
  const bNomes = botao("Nomes", f2, () => { const on = bNomes.getAttribute("aria-pressed") !== "true"; bNomes.setAttribute("aria-pressed", String(on)); placas.forEach(([, s]) => { s.visible = on; }); pintar(); });
  bNomes.setAttribute("aria-pressed", "true");
  if (document.fullscreenEnabled) botao("Tela cheia", f2, () => document.fullscreenElement ? document.exitFullscreen() : caixa.requestFullscreen()).removeAttribute("aria-pressed");

  ctl.addEventListener("start", () => { if (cam.near > .05) { cam.near = .05; cam.updateProjectionMatrix(); } marcar(bVistas, -1); });
  ctl.addEventListener("change", pintar);
  tela.addEventListener("keydown", e => {
    const giro = { ArrowLeft: [-.12, 0], ArrowRight: [.12, 0], ArrowUp: [0, -.1], ArrowDown: [0, .1] }[e.key], zoom = { "+": .9, "=": .9, "-": 1.1 }[e.key];
    if (!giro && !zoom) return;
    e.preventDefault(); marcar(bVistas, -1); cam.near = .05; cam.updateProjectionMatrix();
    const p = cam.position.clone().sub(ctl.target), s = new T.Spherical().setFromVector3(p);
    if (giro) { s.theta += giro[0]; s.phi = T.MathUtils.clamp(s.phi + giro[1], .02, 3.1); } else s.radius *= zoom;
    cam.position.copy(ctl.target).add(p.setFromSpherical(s)); ctl.update(); pintar();
  });
  palco.replaceChildren(tela);
  new ResizeObserver(lente).observe(palco);
  cenaDe(0); irPara(0); tela.focus({ preventScroll: true });
};
