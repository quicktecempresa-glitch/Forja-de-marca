/*
  refinar-pontos.jsx (Adobe Illustrator)

  Faz a limpeza que todo desenho de logo pede depois do lápis:
    1. junta pontos quase no mesmo lugar e apaga alças minúsculas
    2. endireita retas e alças que ficaram quase na horizontal ou na vertical
    3. alinha pontos que deveriam estar na mesma linha
    4. põe pontos nos extremos das curvas (topo, pé, esquerda, direita)
    5. tira os pontos que não mudam a curva

  Como usar: selecione o desenho e rode em Arquivo > Scripts > Outro script...
  Uma cópia do original fica na camada "Antes do refino", escondida.
*/
#target illustrator

var FORJA_ARGS = (typeof arguments !== "undefined" && arguments.length) ? arguments : [];

(function (args) {
  var GRAUS = 2.5;        // alça ou reta com menos que isso de desvio vira reta exata
  var PERTO = 0.0025;     // fração do tamanho do desenho: pontos mais próximos que isso são o mesmo
  var conta = { caminhos: 0, antes: 0, depois: 0, retas: 0, extremos: 0, juntos: 0, alinhados: 0, sobrando: 0 };

  function dist(a, b) { return Math.sqrt((a[0] - b[0]) * (a[0] - b[0]) + (a[1] - b[1]) * (a[1] - b[1])); }
  function meio(a, b, t) { return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]; }

  function caminhos(itens, saida) {
    var i, it;
    for (i = 0; i < itens.length; i++) {
      it = itens[i];
      if (it.locked || it.hidden) { continue; }
      if (it.typename === "GroupItem") { caminhos(it.pageItems, saida); }
      else if (it.typename === "CompoundPathItem") { caminhos(it.pathItems, saida); }
      else if (it.typename === "PathItem" && !it.guides) { saida.push(it); }
    }
    return saida;
  }

  function ler(p) {
    var r = [], i, q;
    for (i = 0; i < p.pathPoints.length; i++) {
      q = p.pathPoints[i];
      r.push({ a: [q.anchor[0], q.anchor[1]], e: [q.leftDirection[0], q.leftDirection[1]], s: [q.rightDirection[0], q.rightDirection[1]] });
    }
    return r;
  }

  function temAlca(q, lado) { return dist(q.a, q[lado]) > 1e-4; }

  function juntar(ps, fechado, tol) {
    var i, a, b;
    for (i = ps.length - 1; i >= 0 && ps.length > 2; i--) {
      if (!fechado && i === 0) { break; }
      b = ps[i];
      a = ps[(i - 1 + ps.length) % ps.length];
      if (dist(a.a, b.a) < tol) { // o segundo entrega a alça de saída ao primeiro
        a.s = [b.s[0] + a.a[0] - b.a[0], b.s[1] + a.a[1] - b.a[1]];
        ps.splice(i, 1);
        conta.juntos++;
      }
    }
    for (i = 0; i < ps.length; i++) {
      if (dist(ps[i].a, ps[i].e) < tol * 0.5) { ps[i].e = [ps[i].a[0], ps[i].a[1]]; }
      if (dist(ps[i].a, ps[i].s) < tol * 0.5) { ps[i].s = [ps[i].a[0], ps[i].a[1]]; }
    }
  }

  // alças quase retas ficam retas; se as duas formavam uma curva lisa, continuam alinhadas
  function endireitar(ps) {
    var lim = Math.tan(GRAUS * Math.PI / 180), i, l, q, h, dx, dy;
    for (i = 0; i < ps.length; i++) {
      q = ps[i];
      for (l = 0; l < 2; l++) {
        h = l ? q.s : q.e;
        dx = h[0] - q.a[0]; dy = h[1] - q.a[1];
        if (Math.abs(dx) + Math.abs(dy) < 1e-4) { continue; }
        if (dy !== 0 && Math.abs(dy) < Math.abs(dx) * lim) { h[1] = q.a[1]; conta.retas++; }
        else if (dx !== 0 && Math.abs(dx) < Math.abs(dy) * lim) { h[0] = q.a[0]; conta.retas++; }
      }
    }
  }

  // coordenadas quase iguais, em todos os caminhos juntos, passam a ser iguais
  function alinhar(todos, tol) {
    var eixo, lista, i, j, k, m, soma, d;
    for (eixo = 0; eixo < 2; eixo++) {
      lista = [];
      for (i = 0; i < todos.length; i++) { for (j = 0; j < todos[i].length; j++) { lista.push(todos[i][j]); } }
      lista.sort(function (a, b) { return a.a[eixo] - b.a[eixo]; });
      i = 0;
      while (i < lista.length) {
        j = i; soma = 0;
        while (j < lista.length && lista[j].a[eixo] - lista[i].a[eixo] < tol) { soma += lista[j].a[eixo]; j++; }
        m = soma / (j - i);
        for (k = i; k < j && j - i > 1; k++) {
          d = m - lista[k].a[eixo];
          if (Math.abs(d) > 1e-5) {
            lista[k].a[eixo] += d; lista[k].e[eixo] += d; lista[k].s[eixo] += d;
            conta.alinhados++;
          }
        }
        i = j;
      }
    }
  }

  function raizes(a, b, c) { // derivada da curva em um eixo: a t² + b t + c
    var d, r = [];
    if (Math.abs(a) < 1e-9) { return Math.abs(b) < 1e-9 ? r : [-c / b]; }
    d = b * b - 4 * a * c;
    if (d <= 1e-12) { return r; }
    d = Math.sqrt(d);
    return [(-b + d) / (2 * a), (-b - d) / (2 * a)];
  }

  function extremos(ps, fechado, tol) {
    var novo = [], n = ps.length, i, e, p, q, ts, r, j, t, u, ult, a, b, c, ab, bc, m, x0, x1, x2, x3;
    for (i = 0; i < n; i++) {
      p = ps[i];
      novo.push(p);
      if (!fechado && i === n - 1) { break; }
      q = ps[(i + 1) % n];
      if (!temAlca(p, "s") && !temAlca(q, "e")) { continue; }
      ts = [];
      for (e = 0; e < 2; e++) {
        x0 = p.a[e]; x1 = p.s[e]; x2 = q.e[e]; x3 = q.a[e];
        r = raizes(3 * (x3 - 3 * x2 + 3 * x1 - x0), 6 * (x2 - 2 * x1 + x0), 3 * (x1 - x0));
        for (j = 0; j < r.length; j++) { if (r[j] > 0.06 && r[j] < 0.94) { ts.push(r[j]); } }
      }
      ts.sort(function (f, g) { return f - g; });
      ult = 0;
      a = { a: p.a, s: p.s };
      for (j = 0; j < ts.length; j++) {
        if (ts[j] - ult < 0.08) { continue; }
        t = (ts[j] - ult) / (1 - ult); // o que falta cortar depois do corte anterior
        ab = meio(a.a, a.s, t); m = meio(a.s, q.e, t); bc = meio(q.e, q.a, t);
        b = meio(ab, m, t); c = meio(m, bc, t); u = meio(b, c, t);
        if (dist(u, a.a) < tol || dist(u, q.a) < tol) { continue; }
        a.s[0] = ab[0]; a.s[1] = ab[1];
        q.e = bc;
        a = { a: u, e: b, s: c };
        novo.push(a);
        conta.extremos++;
        ult = ts[j];
      }
    }
    return novo;
  }

  function liso(q) {
    var ax = q.a[0] - q.e[0], ay = q.a[1] - q.e[1], bx = q.s[0] - q.a[0], by = q.s[1] - q.a[1];
    var m = Math.sqrt((ax * ax + ay * ay) * (bx * bx + by * by));
    return m > 1e-6 && (ax * bx + ay * by) / m > 0.9990;
  }

  function noExtremo(q) { // alça deitada ou em pé: o ponto está no topo, no pé ou no lado de uma curva
    var dx = Math.abs(q.s[0] - q.e[0]), dy = Math.abs(q.s[1] - q.e[1]);
    return Math.min(dx, dy) < Math.max(dx, dy) * 0.004;
  }

  function bez(p, t) {
    var z = 1 - t, r = [], i;
    for (i = 0; i < 2; i++) { r.push(z * z * z * p[0][i] + 3 * z * z * t * p[1][i] + 3 * z * t * t * p[2][i] + t * t * t * p[3][i]); }
    return r;
  }

  // uma curva só que passe pelas duas, mantendo a direção das pontas (mínimos quadrados de Schneider)
  function umaCurva(a, b, c) {
    var pts = [], u = [0], i, k, volta, m, t1, t2, c00, c01, c11, x0, x1, b0, b1, b2, b3, d, al, be, q, e, p, h, g, n, pior = 0;
    for (i = 0; i <= 12; i++) { pts.push(bez([a.a, a.s, b.e, b.a], i / 12)); }
    for (i = 1; i <= 12; i++) { pts.push(bez([b.a, b.s, c.e, c.a], i / 12)); }
    for (i = 1; i < pts.length; i++) { u.push(u[i - 1] + dist(pts[i], pts[i - 1])); }
    m = u[u.length - 1];
    for (i = 0; i < u.length; i++) { u[i] /= m; }
    d = dist(a.a, a.s); t1 = [(a.s[0] - a.a[0]) / d, (a.s[1] - a.a[1]) / d];
    d = dist(c.a, c.e); t2 = [(c.e[0] - c.a[0]) / d, (c.e[1] - c.a[1]) / d];
    for (volta = 0; volta < 6; volta++) {
      c00 = c01 = c11 = x0 = x1 = 0;
      for (i = 0; i < pts.length; i++) {
        k = 1 - u[i];
        b0 = k * k * k; b1 = 3 * u[i] * k * k; b2 = 3 * u[i] * u[i] * k; b3 = u[i] * u[i] * u[i];
        c00 += b1 * b1; c01 += b1 * b2 * (t1[0] * t2[0] + t1[1] * t2[1]); c11 += b2 * b2;
        e = [pts[i][0] - a.a[0] * (b0 + b1) - c.a[0] * (b2 + b3), pts[i][1] - a.a[1] * (b0 + b1) - c.a[1] * (b2 + b3)];
        x0 += b1 * (t1[0] * e[0] + t1[1] * e[1]);
        x1 += b2 * (t2[0] * e[0] + t2[1] * e[1]);
      }
      d = c00 * c11 - c01 * c01;
      if (Math.abs(d) < 1e-9) { return null; }
      al = (x0 * c11 - x1 * c01) / d;
      be = (c00 * x1 - c01 * x0) / d;
      if (al <= 0 || be <= 0) { return null; }
      q = [a.a, [a.a[0] + t1[0] * al, a.a[1] + t1[1] * al], [c.a[0] + t2[0] * be, c.a[1] + t2[1] * be], c.a];
      pior = 0;
      for (i = 1; i < pts.length - 1; i++) { // aproxima cada amostra do ponto mais perto na curva nova
        p = bez(q, u[i]);
        pior = Math.max(pior, dist(p, pts[i]));
        h = bez(q, Math.min(1, u[i] + 0.001));
        g = [(h[0] - p[0]) / 0.001, (h[1] - p[1]) / 0.001];
        n = g[0] * g[0] + g[1] * g[1];
        if (n > 1e-9) { u[i] = Math.max(0, Math.min(1, u[i] + ((pts[i][0] - p[0]) * g[0] + (pts[i][1] - p[1]) * g[1]) / n)); }
      }
    }
    return { s: q[1], e: q[2], erro: pior };
  }

  // ponto liso que não está num extremo e não muda a curva: sai
  function fundir(ps, fechado, tol) {
    var i, n, a, b, c, r;
    for (i = ps.length - 1; i >= 0; i--) {
      n = ps.length;
      if (n < 4 || (!fechado && (i === 0 || i === n - 1))) { continue; }
      a = ps[(i - 1 + n) % n]; b = ps[i]; c = ps[(i + 1) % n];
      if (!liso(b) || noExtremo(b) || !temAlca(a, "s") || !temAlca(c, "e")) { continue; }
      r = umaCurva(a, b, c);
      if (r && r.erro < tol) { a.s = r.s; c.e = r.e; ps.splice(i, 1); conta.sobrando++; }
    }
  }

  function gravar(p, ps) {
    var i, q, fechado = p.closed, anc = [];
    for (i = 0; i < ps.length; i++) { anc.push(ps[i].a); }
    p.setEntirePath(anc);
    for (i = 0; i < ps.length; i++) {
      q = p.pathPoints[i];
      q.leftDirection = ps[i].e;
      q.rightDirection = ps[i].s;
      q.pointType = liso(ps[i]) ? PointType.SMOOTH : PointType.CORNER;
    }
    p.closed = fechado;
  }

  if (!app.documents.length) { throw new Error("Abra o desenho antes."); }
  var doc = app.activeDocument, sel = doc.selection, i, guarda, alvo, lista, dados = [], x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, lado, tol, ps, msg;
  if (!sel || !sel.length) { throw new Error("Selecione o desenho que você quer limpar."); }
  lista = caminhos(sel, []);
  if (!lista.length) { throw new Error("A seleção não tem caminhos. Texto precisa virar contorno antes."); }

  alvo = doc.activeLayer;
  guarda = doc.layers.add();
  guarda.name = "Antes do refino";
  for (i = sel.length - 1; i >= 0; i--) { sel[i].duplicate(guarda, ElementPlacement.PLACEATBEGINNING); }
  guarda.visible = false;
  guarda.locked = true;
  doc.activeLayer = alvo;

  for (i = 0; i < lista.length; i++) {
    ps = ler(lista[i]);
    dados.push(ps);
    conta.antes += ps.length;
    x0 = Math.min(x0, lista[i].geometricBounds[0]); y1 = Math.max(y1, lista[i].geometricBounds[1]);
    x1 = Math.max(x1, lista[i].geometricBounds[2]); y0 = Math.min(y0, lista[i].geometricBounds[3]);
  }
  lado = Math.max(x1 - x0, y1 - y0);
  tol = lado * PERTO;
  for (i = 0; i < dados.length; i++) { juntar(dados[i], lista[i].closed, tol); endireitar(dados[i]); }
  alinhar(dados, tol);
  for (i = 0; i < dados.length; i++) {
    dados[i] = extremos(dados[i], lista[i].closed, tol * 2);
    fundir(dados[i], lista[i].closed, tol * 0.4);
  }
  for (i = 0; i < dados.length; i++) {
    gravar(lista[i], dados[i]);
    conta.caminhos++;
    conta.depois += dados[i].length;
  }
  msg = conta.caminhos + " caminhos. Pontos: " + conta.antes + " antes, " + conta.depois + " depois.\n" +
    conta.juntos + " pontos repetidos juntados, " + conta.alinhados + " alinhados, " + conta.retas + " alças endireitadas, " + conta.extremos + " pontos postos nos extremos, " + conta.sobrando + " que sobravam retirados.\n" +
    "O original está na camada escondida \"Antes do refino\".";
  if (!args.length) { alert(msg); }
  return msg;
})(FORJA_ARGS);
