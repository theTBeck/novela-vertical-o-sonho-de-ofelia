// Sala de revisão de O Sonho de Ofélia: guarda marcas e comentários e avisa todas as telas abertas.
const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, PUT, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type",
  "Cache-Control": "no-store"
};
const ID = /^[a-z0-9][a-z0-9-]{0,120}$/;
const CHAVE = /^[a-z0-9]{8,48}$/;
const MAX_ITENS = 500, MAX_COMENTARIOS = 80, MAX_PESSOAS = 40;

const json = (dados, status = 200) => new Response(JSON.stringify(dados), {
  status, headers: { ...CORS, "Content-Type": "application/json; charset=utf-8" }
});
const limpo = (v, n) => (typeof v === "string" ? v.replace(/[\u0000-\u0009\u000b-\u001f\u007f]/g, " ").trim().slice(0, n) : "");
// a chave de quem escreveu nunca sai da sala
const visivel = (l) => ({ nome: l.nome, marcas: l.marcas, falas: l.falas.map(({ dono, ...f }) => f) });

export class SalaOfelia {
  constructor(state) { this.state = state; }

  async tudo() {
    const v = {};
    for (const [k, l] of await this.state.storage.list({ prefix: "r:" })) v[k.slice(2)] = visivel(l);
    return v;
  }

  async fetch(req) {
    if (req.headers.get("Upgrade") === "websocket") {
      const [cliente, servidor] = Object.values(new WebSocketPair());
      this.state.acceptWebSocket(servidor);
      servidor.send(JSON.stringify({ tudo: await this.tudo() }));
      return new Response(null, { status: 101, webSocket: cliente });
    }
    if (req.method === "GET") return json({ tudo: await this.tudo() });

    const corpo = await req.text();
    if (corpo.length > 12000) return json({ erro: "tamanho" }, 413);
    let p;
    try { p = JSON.parse(corpo); } catch { return json({ erro: "json" }, 400); }
    const pessoa = limpo(p?.pessoa, 60).replace(/\s+/g, " ");
    if (!p || !ID.test(p.id) || !pessoa || pessoa === "__proto__") return json({ erro: "dados" }, 400);

    const k = "r:" + p.id;
    let l = await this.state.storage.get(k);
    if (!l) {
      if ((await this.state.storage.list({ prefix: "r:" })).size >= MAX_ITENS) return json({ erro: "cheio" }, 413);
      l = { nome: "", marcas: {}, falas: [] };
    }
    l.nome = limpo(p.nome, 200) || l.nome;

    if ("marca" in p) {
      if (p.marca === "approved" || p.marca === "not approved") {
        if (!(pessoa in l.marcas) && Object.keys(l.marcas).length >= MAX_PESSOAS) return json({ erro: "cheio" }, 413);
        l.marcas[pessoa] = p.marca;
      } else delete l.marcas[pessoa];
    }
    if (p.fala) {
      const texto = limpo(p.fala.texto, 2000);
      if (!texto || !CHAVE.test(p.fala.id) || !CHAVE.test(p.dono)) return json({ erro: "dados" }, 400);
      if (!l.falas.some((f) => f.id === p.fala.id)) {
        if (l.falas.length >= MAX_COMENTARIOS) return json({ erro: "cheio" }, 413);
        l.falas.push({ id: p.fala.id, pessoa, texto, hora: Date.now(), dono: p.dono });
      }
    }
    if (p.apagar) l.falas = l.falas.filter((f) => !(f.id === p.apagar && f.dono === p.dono));

    const vazio = !l.falas.length && !Object.keys(l.marcas).length;
    if (vazio) await this.state.storage.delete(k); else await this.state.storage.put(k, l);
    const aviso = { id: p.id, item: vazio ? null : visivel(l) };
    for (const s of this.state.getWebSockets()) { try { s.send(JSON.stringify(aviso)); } catch { /* a tela já fechou */ } }
    return json(aviso);
  }

  webSocketMessage(s, m) { if (m === "ping") s.send("pong"); }
  webSocketClose(s) { try { s.close(1000, "fim"); } catch { /* já fechada */ } }
}

export default {
  async fetch(req, env) {
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: CORS });
    if (new URL(req.url).pathname !== "/sala") return json({ erro: "caminho" }, 404);
    if (req.method !== "GET" && req.method !== "PUT") return json({ erro: "metodo" }, 405);
    return env.SALA.get(env.SALA.idFromName("ofelia")).fetch(req);
  }
};
