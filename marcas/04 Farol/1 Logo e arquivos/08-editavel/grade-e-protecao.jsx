/*
  grade-e-protecao.jsx (Adobe Illustrator)

  Desenha em volta da seleção o que mostra como a logo foi construída:
  módulo, linhas de alinhamento, círculos que geram as curvas, pontos com alças e área de proteção.

  Como usar: selecione a logo e rode em Arquivo > Scripts > Outro script...
  Tudo fica na camada "Construção", que você pode esconder ou apagar.
*/
#target illustrator

var FORJA_ARGS = (typeof arguments !== "undefined" && arguments.length) ? arguments : [];

(function (args) {
  function caminhos(itens, saida) {
    for (var i = 0; i < itens.length; i++) {
      var it = itens[i];
      if (it.typename === "GroupItem") { caminhos(it.pageItems, saida); }
      else if (it.typename === "CompoundPathItem") { caminhos(it.pathItems, saida); }
      else if (it.typename === "PathItem" && !it.guides) { saida.push(it); }
    }
    return saida;
  }

  function dist(a, b) { return Math.sqrt((a[0] - b[0]) * (a[0] - b[0]) + (a[1] - b[1]) * (a[1] - b[1])); }

  function ponto(p, q, t) {
    var u = 1 - t, r = [], i;
    for (i = 0; i < 2; i++) { r.push(u * u * u * p.anchor[i] + 3 * u * u * t * p.rightDirection[i] + 3 * u * t * t * q.leftDirection[i] + t * t * t * q.anchor[i]); }
    return r;
  }

  // círculo que passa por três pontos da curva; só vale se os outros também caem nele
  function circuloDe(p, q) {
    var a = ponto(p, q, 0), b = ponto(p, q, 0.5), c = ponto(p, q, 1), d, x, y, r, t;
    d = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]));
    if (Math.abs(d) < 1e-3) { return null; }
    function s(v) { return v[0] * v[0] + v[1] * v[1]; }
    x = (s(a) * (b[1] - c[1]) + s(b) * (c[1] - a[1]) + s(c) * (a[1] - b[1])) / d;
    y = (s(a) * (c[0] - b[0]) + s(b) * (a[0] - c[0]) + s(c) * (b[0] - a[0])) / d;
    r = dist([x, y], a);
    for (t = 0.15; t < 1; t += 0.2) { if (Math.abs(dist([x, y], ponto(p, q, t)) - r) > r * 0.006) { return null; } }
    return { x: x, y: y, r: r };
  }

  function pergunta(texto, padrao) {
    if (args.length) { return padrao; }
    var v = prompt(texto, padrao);
    return v === null ? null : parseFloat(String(v).replace(",", "."));
  }

  if (!app.documents.length) { throw new Error("Abra a logo antes."); }
  var doc = app.activeDocument, sel = doc.selection;
  if (!sel || !sel.length) { throw new Error("Selecione a logo."); }
  var ps = caminhos(sel, []), x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, i, j, b, modulo, fracao, cmyk = doc.documentColorSpace === DocumentColorSpace.CMYK;
  if (!ps.length) { throw new Error("A seleção não tem caminhos. Converta o texto em contornos."); }
  for (i = 0; i < ps.length; i++) {
    b = ps[i].geometricBounds; // esquerda, topo, direita, base
    x0 = Math.min(x0, b[0]); y1 = Math.max(y1, b[1]); x1 = Math.max(x1, b[2]); y0 = Math.min(y0, b[3]);
  }
  modulo = pergunta("Tamanho do módulo, em pontos. Use a espessura do traço principal. 0 deixa sem malha.", args.length ? parseFloat(args[0]) || 0 : Math.round((y1 - y0) / 10 * 100) / 100);
  if (modulo === null) { return "cancelado"; }
  fracao = pergunta("Área de proteção: fração da altura da logo", args.length > 1 ? parseFloat(args[1]) : 0.5);
  if (fracao === null) { return "cancelado"; }

  function cor(r, g, b2, c, m, y, k) {
    var q;
    if (cmyk) { q = new CMYKColor(); q.cyan = c; q.magenta = m; q.yellow = y; q.black = k; }
    else { q = new RGBColor(); q.red = r; q.green = g; q.blue = b2; }
    return q;
  }
  var guia = cor(255, 60, 60, 0, 85, 70, 0), claro = cor(255, 190, 185, 0, 30, 20, 0), azul = cor(30, 110, 240, 80, 50, 0, 0);
  var camada = doc.layers.add(), g, esp = Math.max((y1 - y0) / 600, 0.1), folga, c, feitos = [], novo, q, p, n, circulos = 0, lado, v;
  camada.name = "Construção";

  function grupo(nome) { var r = camada.groupItems.add(); r.name = nome; return r; }
  function traco(item, qual, peso) { item.filled = false; item.stroked = true; item.strokeColor = qual; item.strokeWidth = peso; return item; }
  function linha(onde, a, z, qual, peso) { var l = onde.pathItems.add(); l.setEntirePath([a, z]); return traco(l, qual, peso); }

  if (modulo > 0) {
    g = grupo("Malha");
    for (v = 0; x0 + v <= x1 + modulo * 1.001; v += modulo) { linha(g, [x0 + v, y0 - modulo], [x0 + v, y1 + modulo], claro, esp * 0.6); }
    for (v = 0; y1 - v >= y0 - modulo * 1.001; v += modulo) { linha(g, [x0 - modulo, y1 - v], [x1 + modulo, y1 - v], claro, esp * 0.6); }
  }

  g = grupo("Alinhamentos");
  folga = (y1 - y0) * 0.25;
  linha(g, [x0 - folga, y1], [x1 + folga, y1], guia, esp);
  linha(g, [x0 - folga, y0], [x1 + folga, y0], guia, esp);
  linha(g, [x0, y0 - folga], [x0, y1 + folga], guia, esp);
  linha(g, [x1, y0 - folga], [x1, y1 + folga], guia, esp);

  g = grupo("Círculos");
  for (i = 0; i < ps.length; i++) {
    n = ps[i].pathPoints.length;
    for (j = 0; j < n; j++) {
      if (!ps[i].closed && j === n - 1) { break; }
      c = circuloDe(ps[i].pathPoints[j], ps[i].pathPoints[(j + 1) % n]);
      if (!c || c.r > (x1 - x0 + y1 - y0) || c.r < (y1 - y0) * 0.01) { continue; }
      novo = true;
      for (q = 0; q < feitos.length; q++) { if (dist([feitos[q].x, feitos[q].y], [c.x, c.y]) < c.r * 0.02 && Math.abs(feitos[q].r - c.r) < c.r * 0.02) { novo = false; } }
      if (!novo) { continue; }
      feitos.push(c);
      traco(g.pathItems.ellipse(c.y + c.r, c.x - c.r, c.r * 2, c.r * 2), guia, esp);
      circulos++;
    }
  }

  g = grupo("Pontos e alças");
  lado = esp * 7;
  for (i = 0; i < ps.length; i++) {
    for (j = 0; j < ps[i].pathPoints.length; j++) {
      p = ps[i].pathPoints[j];
      if (dist(p.anchor, p.leftDirection) > 0.01) { linha(g, p.anchor, p.leftDirection, azul, esp * 0.7); }
      if (dist(p.anchor, p.rightDirection) > 0.01) { linha(g, p.anchor, p.rightDirection, azul, esp * 0.7); }
      q = g.pathItems.rectangle(p.anchor[1] + lado / 2, p.anchor[0] - lado / 2, lado, lado);
      q.stroked = false; q.filled = true; q.fillColor = azul;
    }
  }

  g = grupo("Área de proteção");
  folga = (y1 - y0) * fracao;
  q = traco(g.pathItems.rectangle(y1 + folga, x0 - folga, x1 - x0 + 2 * folga, y1 - y0 + 2 * folga), azul, esp);
  q.strokeDashes = [esp * 5, esp * 4];

  var msg = "Construção desenhada: " + circulos + " círculos encontrados nas curvas.";
  if (!args.length) { alert(msg); }
  return msg;
})(FORJA_ARGS);
