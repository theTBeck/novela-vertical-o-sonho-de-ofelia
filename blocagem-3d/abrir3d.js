// Só baixa o visualizador e a maquete quando alguém pede para abrir.
(function () {
  const pasta = "blocagem-3d/", feitos = {};
  const script = src => feitos[src] ||= new Promise((ok, erro) => {
    const s = document.createElement("script"); s.src = pasta + src; s.onload = ok;
    s.onerror = () => { delete feitos[src]; s.remove(); erro(new Error(src)); }; document.head.append(s);
  });
  document.querySelectorAll(".bloco3d").forEach(caixa => {
    const b = caixa.querySelector(".abrir3d"), txt = b.querySelector("span"), rotulo = txt.textContent;
    b.addEventListener("click", async () => {
      if (b.disabled) return;
      b.disabled = true; txt.textContent = "Abrindo…";
      try {
        const loc = caixa.dataset.loc;
        await Promise.all([script("visor3d.js?v=1"), script("loc-" + loc + ".glb.js?v=1")]);
        await window.abrirBloco3D(caixa, window.BLOCO3D[loc]);
      } catch (e) { console.error(e); b.disabled = false; txt.textContent = "Não abriu. Tentar de novo"; caixa.querySelector(".comandos3d").replaceChildren(); return; }
      if (b.isConnected) txt.textContent = rotulo;
    });
  });
})();
