// Visor de imagens e revisão ao vivo do documento mestre de O Sonho de Ofélia.
(function () {
  var local = /^(127\.0\.0\.1|localhost)$/.test(location.hostname) && /[?&]sala=teste/.test(location.search);
  var SALA = local ? "http://127.0.0.1:8787/sala" : "https://ofelia-revisao.studio-photon.workers.dev/sala";
  var $ = function (id) { return document.getElementById(id); };
  var guarda = {
    ler: function (k) { try { return localStorage.getItem(k) || ""; } catch (e) { return ""; } },
    por: function (k, v) { try { localStorage.setItem(k, v); } catch (e) { /* vale só nesta tela */ } },
    tirar: function (k) { try { localStorage.removeItem(k); } catch (e) { /* nada a tirar */ } }
  };
  function chave() {
    return Array.from(crypto.getRandomValues(new Uint8Array(12)), function (n) { return n.toString(16).padStart(2, "0"); }).join("");
  }
  function novo(tag, classe, texto) {
    var el = document.createElement(tag);
    if (classe) el.className = classe;
    if (texto) el.textContent = texto;
    return el;
  }
  var dono = guarda.ler("ofelia-dono");
  if (!dono) { dono = chave(); guarda.por("ofelia-dono", dono); }
  var sala = {}, visor = $("visor"), lista = [], pos = 0, idAtual = "", nomeAtual = "", origem = null;
  var minhas = {};
  try { minhas = JSON.parse(guarda.ler("ofelia-minhas")) || {}; } catch (e) { minhas = {}; }

  // textos que também recebem comentário: cenas, personagens, locações e decisões
  function botaoTexto(alvo, id, nome, onde) {
    alvo.dataset.rev = id;
    var b = novo("button", "comentar", "Comentar");
    b.type = "button";
    b.dataset.nome = nome;
    b.setAttribute("aria-label", "Comentar: " + nome);
    onde.append(b, novo("span", "marca"));
  }
  document.querySelectorAll(".cena").forEach(function (s) {
    var h = s.querySelector("h4"), linha = novo("p", "linha-rev");
    h.after(linha);
    botaoTexto(s, "texto-" + s.id, h.textContent, linha);
  });
  document.querySelectorAll("#pessoas > article, #lugares > article").forEach(function (a) {
    var linha = novo("p", "linha-rev");
    a.append(linha);
    botaoTexto(a, "texto-" + a.id, a.querySelector("h3").textContent, linha);
  });
  document.querySelectorAll("#decisoes + .rolo-x tbody tr").forEach(function (tr, i) {
    var th = tr.querySelector("th"), nome = "Decisão " + th.firstChild.textContent, linha = novo("p", "linha-rev");
    tr.cells[2].append(linha);
    botaoTexto(tr, "decisao-" + (i + 1), nome, linha);
  });
  botaoTexto($("geral"), "documento-geral", "Documento inteiro", $("geral"));

  var alvos = Array.from(document.querySelectorAll("[data-rev]"));
  function plural(n, um, muitos) { return n + " " + (n === 1 ? um : muitos); }
  function contar(r) {
    var m = Object.values((r && r.marcas) || {});
    return { sim: m.filter(function (x) { return x === "approved"; }).length, nao: m.filter(function (x) { return x === "not approved"; }).length, falas: r ? r.falas.length : 0 };
  }
  function resumo(r) {
    var c = contar(r);
    return [c.sim ? c.sim + " approved" : "", c.nao ? c.nao + " not approved" : "", c.falas ? plural(c.falas, "comentário", "comentários") : ""].filter(Boolean).join(" · ");
  }
  function pintar(id) {
    alvos.forEach(function (el) {
      if (id && el.dataset.rev !== id) return;
      var r = sala[el.dataset.rev], c = contar(r);
      if (el.matches("figure")) {
        el.classList.toggle("sim", c.sim > 0 && !c.nao);
        el.classList.toggle("nao", c.nao > 0);
      }
      var m = el.querySelector(el.matches("figure") ? ".marca" : ".linha-rev > .marca, :scope > .marca");
      if (m) m.textContent = resumo(r);
    });
    var t = { sim: 0, nao: 0, falas: 0 };
    Object.values(sala).forEach(function (r) { var c = contar(r); t.sim += c.sim; t.nao += c.nao; t.falas += c.falas; });
    $("conta").textContent = t.sim + " approved · " + t.nao + " not approved · " + plural(t.falas, "comentário", "comentários");
    quadro();
    if (visor.open && (!id || id === idAtual)) ficha();
  }
  function quadro() {
    var corpo = $("quadro"), ids = Object.keys(sala);
    corpo.replaceChildren();
    $("quadro-vazio").hidden = ids.length > 0;
    $("quadro-tab").hidden = !ids.length;
    ids.sort(function (a, b) { return sala[b].falas.length - sala[a].falas.length || sala[a].nome.localeCompare(sala[b].nome, "pt-BR"); });
    ids.forEach(function (id) {
      var r = sala[id], tr = novo("tr"), th = novo("th"), b = novo("button", "ir", r.nome || id);
      th.scope = "row";
      b.type = "button";
      b.addEventListener("click", function () { abrirItem(id, b); });
      th.append(b);
      var quem = function (m) { return novo("td", "", Object.keys(r.marcas).filter(function (n) { return r.marcas[n] === m; }).join(", ")); };
      var td = novo("td");
      r.falas.forEach(function (f) { var p = novo("p"); p.append(novo("strong", "", f.pessoa + ": "), f.texto); td.append(p); });
      tr.append(th, quem("approved"), quem("not approved"), td);
      corpo.append(tr);
    });
  }

  // ficha: quem marcou e o que foi dito sobre o item aberto
  var pessoa = function () { return $("pessoa").value.replace(/\s+/g, " ").trim(); };
  function ficha() {
    var r = sala[idAtual] || { marcas: {}, falas: [] }, eu = pessoa();
    document.querySelectorAll('input[name="rev"]').forEach(function (x) { x.checked = x.value === (r.marcas[eu] || ""); });
    $("quem").replaceChildren.apply($("quem"), Object.keys(r.marcas).map(function (n) {
      return novo("li", r.marcas[n] === "approved" ? "sim" : "nao", n + " · " + r.marcas[n]);
    }));
    $("falas").replaceChildren.apply($("falas"), r.falas.map(function (f) {
      var li = novo("li"), quem = novo("strong", "", f.pessoa);
      li.append(quem, novo("small", "", new Date(f.hora).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" })), novo("p", "", f.texto));
      if (minhas[f.id]) {
        var b = novo("button", "apagar", "Apagar");
        b.type = "button";
        b.addEventListener("click", function () { b.disabled = true; enviar({ apagar: f.id }).catch(function () { b.disabled = false; }); });
        li.append(b);
      }
      return li;
    }));
  }
  function aviso(t) { $("aviso").textContent = t || ""; }
  function enviar(dados, id, nome) {
    if (!pessoa()) {
      aviso("Escreva seu nome para marcar ou comentar.");
      ficha();
      $("pessoa").focus();
      return Promise.reject(new Error("sem nome"));
    }
    aviso("");
    return fetch(SALA, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(Object.assign({ id: id || idAtual, nome: nome || nomeAtual, pessoa: pessoa(), dono: dono }, dados)),
      signal: AbortSignal.timeout(10000)
    }).then(function (res) {
      if (!res.ok) throw new Error("HTTP " + res.status);
      return res.json();
    }).then(receber).catch(function (e) {
      aviso("Não foi enviado. Confira a internet e tente de novo.");
      ficha();
      throw e;
    });
  }
  function receber(d) {
    if (d.tudo) { sala = d.tudo; pintar(); return; }
    if (d.item) sala[d.id] = d.item; else delete sala[d.id];
    pintar(d.id);
  }
  $("pessoa").value = guarda.ler("ofelia-pessoa");
  $("pessoa").addEventListener("input", function () { guarda.por("ofelia-pessoa", pessoa()); aviso(""); if (idAtual) ficha(); });
  document.querySelectorAll('input[name="rev"]').forEach(function (x) {
    x.addEventListener("change", function () { enviar({ marca: x.value }).catch(function () {}); });
  });
  // ao tentar de novo o mesmo texto, a chave é a mesma: a sala não grava duas vezes
  var pendente = {};
  $("publicar").addEventListener("click", function () {
    var texto = $("nota").value.trim(), b = this;
    if (pendente.id !== idAtual || pendente.texto !== texto) pendente = { id: idAtual, texto: texto, k: chave() };
    var k = pendente.k;
    if (!texto) { aviso("Escreva o comentário antes de publicar."); $("nota").focus(); return; }
    b.disabled = true;
    minhas[k] = 1;
    enviar({ fala: { id: k, texto: texto } }).then(function () {
      guarda.por("ofelia-minhas", JSON.stringify(minhas));
      pendente = {};
      $("nota").value = "";
      aviso("Comentário publicado.");
    }).catch(function () {}).finally(function () { b.disabled = false; });
  });

  // visor
  function trocar(id, nome) { idAtual = id; nomeAtual = nome; $("nota").value = ""; aviso(""); $("visor-t").textContent = $("visor-b").textContent = nome; ficha(); }
  // vídeo aprovado ao lado do fotograma, e o trecho do roteiro tirado do próprio documento
  function filme(b) {
    var v = $("visor-v"), url = b ? b.dataset.video : "";
    v.pause();
    v.hidden = !url;
    $("visor-c").classList.toggle("com-video", !!url);
    if (url) {
      v.poster = b.querySelector("img").getAttribute("src");
      v.setAttribute("aria-label", "Vídeo: " + b.querySelector("img").alt);
      v.src = url;
    } else if (v.hasAttribute("src")) {
      v.removeAttribute("src");
      v.removeAttribute("poster");
      v.load();
    }
  }
  function roteiro(b) {
    var plano = b.parentNode.dataset.plano, cena = b.closest(".cena");
    var falas = plano && cena ? Array.from(cena.querySelectorAll('.rolo [data-planos~="' + plano + '"]')) : [];
    $("visor-roteiro").hidden = !falas.length;
    $("visor-r").replaceChildren.apply($("visor-r"), falas.map(function (p) { return p.cloneNode(true); }));
    $("visor-r").scrollTop = 0;
  }
  function mostrar(i) {
    pos = (i + lista.length) % lista.length;
    var b = lista[pos], img = b.querySelector("img");
    $("visor-i").src = img.getAttribute("src");
    $("visor-i").alt = img.alt;
    $("visor-n").textContent = (pos + 1) + " de " + lista.length;
    $("orig").disabled = false;
    $("orig").textContent = "Ver o original em alta";
    $("ant").disabled = $("prox").disabled = lista.length < 2;
    filme(b);
    roteiro(b);
    trocar(b.parentNode.dataset.rev, img.alt);
  }
  // abrir o visor cria um passo no histórico: o voltar do navegador fecha o visor e continua no documento
  function abrir(de, modo) {
    origem = de;
    visor.className = modo;
    visor.showModal();
    document.body.style.overflow = "hidden";
    history.pushState({ visor: true }, "");
  }
  function abrirImagem(b, de) {
    lista = Array.from(document.querySelectorAll('.abrir[data-g="' + b.dataset.g + '"]'));
    mostrar(lista.indexOf(b));
    abrir(de || b, "");
  }
  function abrirItem(id, de) {
    var el = alvos.find(function (x) { return x.dataset.rev === id; });
    if (el && el.matches("figure")) { abrirImagem(el.querySelector(".abrir"), de); return; }
    trocar(id, el ? el.querySelector(".comentar").dataset.nome : sala[id].nome);
    abrir(de, "texto");
  }
  if (history.state && history.state.visor) history.replaceState(null, "");
  document.addEventListener("click", function (ev) {
    var b = ev.target.closest(".abrir"), c = ev.target.closest(".comentar"), a = ev.target.closest('main a[href$=".pdf"]');
    if (b) abrirImagem(b);
    else if (c) abrirItem(c.closest("[data-rev]").dataset.rev, c);
    else if (a && !ev.ctrlKey && !ev.metaKey && !ev.shiftKey) {
      ev.preventDefault();
      var f = novo("iframe");
      f.src = a.getAttribute("href");
      f.title = $("visor-b").textContent = a.textContent;
      $("visor-c").append(f);
      idAtual = "";
      abrir(a, "doc");
    }
  });
  visor.addEventListener("close", function () {
    document.body.style.overflow = "";
    filme(null);
    var f = visor.querySelector("iframe");
    if (f) f.remove();
    if (history.state && history.state.visor) history.back();
    if (origem && origem.isConnected) origem.focus({ preventScroll: true });
  });
  window.addEventListener("popstate", function () { if (visor.open) visor.close(); });
  $("voltar").addEventListener("click", function () { visor.close(); });
  $("orig").addEventListener("click", function () {
    $("visor-i").src = lista[pos].dataset.orig;
    this.disabled = true;
    this.textContent = "Original em alta";
  });
  $("ant").addEventListener("click", function () { mostrar(pos - 1); });
  $("prox").addEventListener("click", function () { mostrar(pos + 1); });
  visor.addEventListener("keydown", function (ev) {
    if (visor.className || ev.target.matches("textarea, input, video") || lista.length < 2) return;
    if (ev.key === "ArrowLeft") mostrar(pos - 1);
    if (ev.key === "ArrowRight") mostrar(pos + 1);
  });
  // o link do menu fecha o painel antes de rolar a página
  document.querySelectorAll(".mega a").forEach(function (a) {
    a.addEventListener("click", function () {
      if (!window.bootstrap) return;
      bootstrap.Dropdown.getOrCreateInstance(a.closest(".dropdown").querySelector(".dropdown-toggle")).hide();
      if ($("navPrincipal").classList.contains("show")) bootstrap.Collapse.getOrCreateInstance($("navPrincipal")).hide();
    });
  });

  // menu Cartões: abre o cartão grande; Anterior e Próxima passam por todos os cartões do menu
  document.querySelectorAll(".mega a[data-cartao]").forEach(function (a) {
    a.addEventListener("click", function (ev) {
      if (ev.ctrlKey || ev.metaKey || ev.shiftKey) return;
      ev.preventDefault();
      lista = Array.from(document.querySelectorAll(".cartoes li a[data-cartao]"), function (x) {
        return document.querySelector('figure[data-rev="' + x.dataset.cartao + '"] .abrir');
      });
      mostrar(lista.indexOf(document.querySelector('figure[data-rev="' + a.dataset.cartao + '"] .abrir')));
      abrir(a.closest(".dropdown").querySelector(".dropdown-toggle"), "");
    });
  });
  // com mouse em tela larga, o menu abre ao passar por cima; no toque e no teclado continua no clique
  var largo = window.matchMedia("(min-width: 992px) and (hover: hover)");
  document.querySelectorAll("#navPrincipal .dropdown").forEach(function (li) {
    var bt = li.querySelector(".dropdown-toggle"), sair = 0;
    function menu() { return bootstrap.Dropdown.getOrCreateInstance(bt); }
    li.addEventListener("pointerenter", function (ev) {
      clearTimeout(sair);
      if (!window.bootstrap || ev.pointerType !== "mouse" || !largo.matches || bt.classList.contains("show")) return;
      document.querySelectorAll("#navPrincipal .dropdown-toggle.show").forEach(function (o) { bootstrap.Dropdown.getOrCreateInstance(o).hide(); });
      menu().show();
      bt.blur();
    });
    li.addEventListener("pointerleave", function (ev) {
      if (!window.bootstrap || ev.pointerType !== "mouse" || !largo.matches) return;
      sair = setTimeout(function () { menu().hide(); }, 250);
    });
    // já aberto pelo mouse, o clique não fecha
    bt.addEventListener("click", function (ev) {
      if (ev.pointerType === "mouse" && largo.matches && bt.classList.contains("show")) ev.stopPropagation();
    }, true);
  });

  // marcas da versão 1.1, que ficavam só no navegador
  var antigas = {};
  try { antigas = JSON.parse(guarda.ler("ofelia-revisao-v1")) || {}; } catch (e) { antigas = {}; }
  if (Object.keys(antigas).length) {
    var bt = $("antigas");
    bt.hidden = false;
    bt.textContent = "Enviar o que marquei antes (" + Object.keys(antigas).length + ")";
    bt.addEventListener("click", async function () {
      if (!pessoa()) { $("ao-vivo").textContent = "Abra uma imagem e escreva seu nome primeiro"; return; }
      bt.disabled = true;
      try {
        for (var id of Object.keys(antigas)) {
          var el = alvos.find(function (x) { return x.dataset.rev === id; }), dados = {}, k = antigas[id].k = antigas[id].k || chave();
          guarda.por("ofelia-revisao-v1", JSON.stringify(antigas));
          if (antigas[id].marca) dados.marca = antigas[id].marca;
          if (antigas[id].nota) { dados.fala = { id: k, texto: antigas[id].nota }; minhas[k] = 1; }
          await enviar(dados, id, el ? el.querySelector("img").alt : id);
          delete antigas[id];
          guarda.por("ofelia-revisao-v1", JSON.stringify(antigas));
        }
        guarda.por("ofelia-minhas", JSON.stringify(minhas));
        guarda.tirar("ofelia-revisao-v1");
        bt.hidden = true;
      } catch (e) { bt.disabled = false; }
    });
  }

  // conexão ao vivo; sem ela, a página busca a sala a cada 5 segundos
  var ws = null, espera = 1000, vivo = false;
  function estado() { $("ao-vivo").textContent = vivo ? "● Ao vivo" : "○ Reconectando"; $("ao-vivo").classList.toggle("on", vivo); }
  function ligar() {
    if (ws && ws.readyState < 2) return;
    ws = new WebSocket(SALA.replace(/^http/, "ws"));
    ws.addEventListener("open", function () { vivo = true; espera = 1000; estado(); });
    ws.addEventListener("message", function (ev) { if (ev.data !== "pong") receber(JSON.parse(ev.data)); });
    ws.addEventListener("close", function () { vivo = false; estado(); setTimeout(ligar, espera); espera = Math.min(espera * 2, 15000); });
  }
  setInterval(function () { if (vivo) ws.send("ping"); }, 25000);
  setInterval(function () {
    if (!vivo && !document.hidden) fetch(SALA).then(function (r) { return r.json(); }).then(receber).catch(function () {});
  }, 5000);
  document.addEventListener("visibilitychange", function () { if (!document.hidden) ligar(); });
  pintar();
  estado();
  ligar();
})();
