/*
  montar-mestre.jsx (Adobe Illustrator)

  Monta o arquivo .ai de trabalho a partir de marca.json e da pasta logos:
  uma prancheta por versão, camadas com nome, cores globais (mudou a amostra, mudou a logo inteira).

  Como usar: no Illustrator, Arquivo > Scripts > Outro script... e escolha este arquivo.
  Ele precisa estar na mesma pasta de marca.json e de logos.
  Resultado: NOME-mestre-tela.ai (RGB) e NOME-mestre-impressao.ai (CMYK).
*/
#target illustrator

var FORJA_ARGS = (typeof arguments !== "undefined" && arguments.length) ? arguments : [];

(function (args) {
  var ORDEM = ["principal", "linha", "vertical", "descricao", "simbolo", "selo", "nome", "favicon"];
  var VERSOES = ["cor", "negativo", "preto", "branco"];
  var LARGURA = 640, ALTURA_MAX = 420, VAO = 120;

  // ---------- arquivos ----------
  function lerTexto(arq) {
    arq.encoding = "UTF-8";
    if (!arq.open("r")) { throw new Error("Não consegui abrir " + arq.fsName); }
    var t = arq.read();
    arq.close();
    return t.charCodeAt(0) === 0xFEFF ? t.substring(1) : t;
  }

  function lerJson(arq) {
    var t = lerTexto(arq);
    // só avalia se for JSON puro (mesma trava do json2.js)
    var resto = t.replace(/\\(?:["\\\/bfnrt]|u[0-9a-fA-F]{4})/g, "@")
      .replace(/"[^"\\\n\r]*"|true|false|null|-?\d+(?:\.\d*)?(?:[eE][+\-]?\d+)?/g, "]")
      .replace(/(?:^|:|,)(?:\s*\[)+/g, "");
    if (!/^[\],:{}\s]*$/.test(resto)) { throw new Error("marca.json está com erro de escrita."); }
    return eval("(" + t + ")");
  }

  // ---------- desenho ----------
  function lerSvg(arq) {
    var t = lerTexto(arq), partes = [], grupo = "logo", m, a, d, cor, fill;
    var vb = /viewBox="([^"]+)"/.exec(t);
    var re = /<g id="([^"]+)"[^>]*>|<path([^>]*?)\/?>/g;
    if (!vb || /<(rect|circle|ellipse|polygon|line|use|text|image)[ >]/.test(t) || / transform="/.test(t)) { return null; }
    while ((m = re.exec(t)) !== null) {
      if (m[1]) { grupo = m[1]; continue; }
      a = m[2];
      d = / d="([^"]+)"/.exec(a);
      cor = /data-cor="([^"]+)"/.exec(a);
      fill = /fill="(#[0-9A-Fa-f]{6})"/.exec(a);
      if (!d || !/^[MLCZ0-9eE .,\-]+$/.test(d[1])) { return null; }
      partes.push({ grupo: grupo, cor: cor ? cor[1] : "", hex: fill ? fill[1] : "#000000", contornos: contornos(d[1]) });
    }
    vb = vb[1].split(/[ ,]+/);
    return partes.length ? { partes: partes, largura: parseFloat(vb[2]), altura: parseFloat(vb[3]) } : null;
  }

  function contornos(d) {
    var tk = d.match(/[MLCZ]|-?\d*\.?\d+(?:[eE]-?\d+)?/g), i = 0, todos = [], c = null, cmd = "", x, y, h, u, p, j;
    function n() { return parseFloat(tk[i++]); }
    while (i < tk.length) {
      if (/^[MLCZ]$/.test(tk[i])) { cmd = tk[i++]; }
      if (cmd === "Z") { continue; }
      if (cmd === "M") {
        x = n(); y = n();
        c = [{ a: [x, y], e: [x, y], s: [x, y] }];
        todos.push(c);
        cmd = "L";
      } else if (cmd === "L") {
        x = n(); y = n();
        c.push({ a: [x, y], e: [x, y], s: [x, y] });
      } else {
        h = [n(), n(), n(), n()];
        x = n(); y = n();
        c[c.length - 1].s = [h[0], h[1]];
        c.push({ a: [x, y], e: [h[2], h[3]], s: [x, y] });
      }
    }
    for (j = 0; j < todos.length; j++) { // o fim encosta no começo: é o mesmo ponto
      c = todos[j]; u = c[c.length - 1]; p = c[0];
      if (c.length > 2 && Math.abs(u.a[0] - p.a[0]) < 0.011 && Math.abs(u.a[1] - p.a[1]) < 0.011) { p.e = u.e; c.pop(); }
    }
    return todos;
  }

  function liso(pt) {
    var ax = pt.a[0] - pt.e[0], ay = pt.a[1] - pt.e[1], bx = pt.s[0] - pt.a[0], by = pt.s[1] - pt.a[1];
    var m = Math.sqrt((ax * ax + ay * ay) * (bx * bx + by * by));
    return m > 1e-6 && (ax * bx + ay * by) / m > 0.9995;
  }

  function desenhar(onde, parte, k, ox, oy, cor) {
    function P(q) { return [ox + q[0] * k, oy - q[1] * k]; }
    var cs = parte.contornos, junto = cs.length > 1 ? onde.compoundPathItems.add() : null, i, j, item, pp, q;
    for (i = 0; i < cs.length; i++) {
      item = junto ? junto.pathItems.add() : onde.pathItems.add();
      for (j = 0; j < cs[i].length; j++) {
        q = cs[i][j];
        pp = item.pathPoints.add();
        pp.anchor = P(q.a);
        pp.leftDirection = P(q.e);
        pp.rightDirection = P(q.s);
        pp.pointType = liso(q) ? PointType.SMOOTH : PointType.CORNER;
      }
      item.closed = true;
      item.evenodd = true; // os furos ficam furos, seja qual for o sentido do desenho
      item.stroked = false;
      item.filled = true;
      item.fillColor = cor;
    }
    return junto || item;
  }

  // ---------- cor ----------
  function corRgb(hex) {
    var c = new RGBColor();
    c.red = parseInt(hex.substring(1, 3), 16);
    c.green = parseInt(hex.substring(3, 5), 16);
    c.blue = parseInt(hex.substring(5, 7), 16);
    return c;
  }

  function corCmyk(v) {
    var c = new CMYKColor();
    c.cyan = v[0]; c.magenta = v[1]; c.yellow = v[2]; c.black = v[3];
    return c;
  }

  function neutra(hex, cmyk) {
    if (!cmyk) { return corRgb(hex); }
    return corCmyk(hex.toUpperCase() === "#FFFFFF" ? [0, 0, 0, 0] : [0, 0, 0, 100]);
  }

  function amostras(doc, marca, cmyk) {
    var mapa = {}, i, c, s, sc, grupo, esp;
    for (i = doc.swatches.length - 1; i >= 0; i--) { try { doc.swatches[i].remove(); } catch (e1) { /* nenhum e registro não saem */ } }
    for (i = doc.swatchGroups.length - 1; i >= 0; i--) { try { doc.swatchGroups[i].remove(); } catch (e2) { /* grupo padrão */ } }
    grupo = doc.swatchGroups.add();
    grupo.name = marca.nome;
    for (i = 0; i < marca.cores.length; i++) {
      c = marca.cores[i];
      s = doc.spots.add();
      s.name = c.nome || c.id;
      s.colorType = ColorModel.PROCESS; // cor global: a amostra manda em todos os desenhos
      s.color = cmyk ? corCmyk(c.cmyk) : corRgb(c.hex);
      grupo.addSpot(s);
      sc = new SpotColor();
      sc.spot = s;
      sc.tint = 100;
      mapa[c.id] = sc;
      if (cmyk && c.pantone) { // pronta para trocar quando a gráfica imprimir com cor especial
        esp = doc.spots.add();
        esp.name = /^pantone/i.test(c.pantone) ? c.pantone : "PANTONE " + c.pantone;
        esp.colorType = ColorModel.SPOT;
        esp.color = corCmyk(c.cmyk);
        grupo.addSpot(esp);
      }
    }
    return mapa;
  }

  function hexDoToken(marca, id) {
    for (var i = 0; i < marca.cores.length; i++) { if (marca.cores[i].id === id) { return marca.cores[i].hex; } }
    return "";
  }

  function alturaSimbolo(svg) { // a área de proteção usa a altura do símbolo, não a da logo inteira
    var a = 1e9, b = -1e9, i, j, k, y;
    for (i = 0; i < svg.partes.length; i++) {
      if (svg.partes[i].grupo !== "simbolo") { continue; }
      for (j = 0; j < svg.partes[i].contornos.length; j++) {
        for (k = 0; k < svg.partes[i].contornos[j].length; k++) { y = svg.partes[i].contornos[j][k].a[1]; a = Math.min(a, y); b = Math.max(b, y); }
      }
    }
    return b > a ? b - a : svg.altura;
  }

  // ---------- montagem ----------
  function montar(base, marca, logos, cmyk) {
    var doc = app.documents.add(cmyk ? DocumentColorSpace.CMYK : DocumentColorSpace.RGB, LARGURA, ALTURA_MAX);
    var globais = amostras(doc, marca, cmyk), versoes = marca.versoes || {};
    var camada = doc.layers[0], fundo, prot, y = 0, n = 0, i, j, l, k, w, h, x, v, g, sub, parte, trocas, t, hex, r, f, rect, mg, op, arq;
    camada.name = "Logos";
    fundo = doc.layers.add();
    fundo.name = "Fundo (não exportar)";
    fundo.zOrder(ZOrderMethod.SENDTOBACK);
    prot = doc.layers.add();
    prot.name = "Área de proteção (não exportar)";
    f = marca.area_protecao && marca.area_protecao.fracao_do_simbolo ? marca.area_protecao.fracao_do_simbolo : 0.5;

    for (i = 0; i < logos.length; i++) {
      l = logos[i];
      w = l.svg ? l.svg.largura : 1000;
      h = l.svg ? l.svg.altura : 400;
      k = Math.min(LARGURA / w, ALTURA_MAX / h);
      for (j = 0; j < VERSOES.length; j++) {
        v = VERSOES[j];
        x = j * (LARGURA + VAO);
        rect = [x, y, x + w * k, y - h * k];
        if (n === 0) { doc.artboards[0].artboardRect = rect; } else { doc.artboards.add(rect); }
        doc.artboards[n].name = l.chave + "-" + v;
        n++;
        g = camada.groupItems.add();
        g.name = l.chave + "-" + v;
        trocas = v === "preto" ? { "*": "#000000" } : v === "branco" ? { "*": "#FFFFFF" } : v === "negativo" ? (versoes.negativo || {}) : {};
        if (l.svg) {
          sub = {};
          for (t = 0; t < l.svg.partes.length; t++) { // mesma ordem do SVG: o último criado fica na frente
            parte = l.svg.partes[t];
            if (!sub[parte.grupo]) { sub[parte.grupo] = g.groupItems.add(); sub[parte.grupo].name = parte.grupo; }
            hex = trocas[parte.cor] || trocas["*"] || "";
            desenhar(sub[parte.grupo], parte, k, x, y, hex ? corDe(marca, globais, hex, cmyk) : (globais[parte.cor] || (cmyk ? neutra(parte.hex, true) : corRgb(parte.hex))));
          }
        } else if (v === "cor") { // desenho que não veio da forja: entra do jeito comum
          r = g.groupItems.createFromFile(l.arquivo);
          r.width = w * k; r.height = h * k;
          r.position = [x, y];
        }
        if (v === "negativo" || v === "branco") {
          r = fundo.pathItems.rectangle(y + VAO / 3, x - VAO / 3, w * k + VAO / 1.5, h * k + VAO / 1.5);
          r.stroked = false;
          r.filled = true;
          r.fillColor = corDe(marca, globais, v === "negativo" ? (versoes.fundo_escuro || "#111111") : "#8C8C8C", cmyk);
        }
        if (v === "cor") {
          mg = f * (l.svg ? alturaSimbolo(l.svg) : h) * k;
          r = prot.pathItems.rectangle(y + mg, x - mg, w * k + 2 * mg, h * k + 2 * mg);
          r.filled = false;
          r.stroked = true;
          r.strokeWidth = 0.5;
          r.strokeDashes = [3, 3];
          r.strokeColor = neutra("#000000", cmyk);
        }
      }
      y -= h * k + VAO * 1.4;
    }
    fundo.locked = true;
    prot.visible = false;
    prot.locked = true;

    op = new IllustratorSaveOptions();
    op.pdfCompatible = true;
    op.embedICCProfile = true;
    arq = new File(base.fsName + "/" + marca.slug + (cmyk ? "-mestre-impressao.ai" : "-mestre-tela.ai"));
    doc.saveAs(arq, op);
    return arq;
  }

  function corDe(marca, globais, hex, cmyk) {
    for (var i = 0; i < marca.cores.length; i++) {
      if (marca.cores[i].hex.toUpperCase() === hex.toUpperCase()) { return globais[marca.cores[i].id]; }
    }
    if (!cmyk) { return corRgb(hex); }
    if (/^#8C8C8C$/i.test(hex)) { return corCmyk([0, 0, 0, 45]); }
    return neutra(hex, true);
  }

  // ---------- começo ----------
  var base = args.length ? new Folder(args[0]) : (new File($.fileName)).parent;
  var ficha = new File(base.fsName + "/marca.json");
  if (!ficha.exists && !args.length) {
    ficha = File.openDialog("Onde está o marca.json?");
    if (!ficha) { return "cancelado"; }
    base = ficha.parent;
  }
  if (!ficha.exists) { throw new Error("Não achei marca.json em " + base.fsName); }
  var marca = lerJson(ficha), logos = [], avisos = [], i, chave, arq, svg;
  for (i = 0; i < ORDEM.length; i++) {
    chave = ORDEM[i];
    if (!marca.logos || !marca.logos[chave]) { continue; }
    arq = new File(base.fsName + "/" + marca.logos[chave]);
    if (!arq.exists) { avisos.push("faltou " + marca.logos[chave]); continue; }
    svg = lerSvg(arq);
    if (!svg) { avisos.push(chave + ": desenho de outro programa, entrou só na versão colorida"); }
    logos.push({ chave: chave, arquivo: arq, svg: svg });
  }
  if (!logos.length) { throw new Error("Nenhuma logo encontrada. Confira a pasta logos."); }
  for (i = 0; i < marca.cores.length; i++) {
    if (!marca.cores[i].cmyk) { throw new Error("Falta o CMYK da cor " + marca.cores[i].id + ". Use o marca.json da pasta 08-editavel."); }
  }

  var antes = app.userInteractionLevel, feitos = [], msg;
  if (args.length) { app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS; }
  try {
    feitos.push(montar(base, marca, logos, false).fsName);
    feitos.push(montar(base, marca, logos, true).fsName);
  } finally {
    app.userInteractionLevel = antes;
  }
  msg = "Pronto:\n" + feitos.join("\n") + (avisos.length ? "\n\nAtenção:\n" + avisos.join("\n") : "");
  if (!args.length) { alert(msg); }
  return msg;
})(FORJA_ARGS);
