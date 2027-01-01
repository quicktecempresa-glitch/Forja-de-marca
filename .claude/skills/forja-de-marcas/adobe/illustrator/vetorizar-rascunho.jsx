/*
  vetorizar-rascunho.jsx (Adobe Illustrator)

  Coloca a foto ou o scan do rascunho, roda o Traçado de imagem com ajuste para logo e expande.
  A foto fica embaixo, clara e bloqueada, para você redesenhar por cima.

  Como usar: Arquivo > Scripts > Outro script... e escolha a imagem.
  Para foto com sombra, passe antes em preparar-rascunho.jsx, no Photoshop.
  O traçado copia o tremor da mão: use como guia e refaça com formas exatas.
*/
#target illustrator

var FORJA_ARGS = (typeof arguments !== "undefined" && arguments.length) ? arguments : [];

(function (args) {
  var arq = args.length ? new File(args[0]) : File.openDialog("Qual é a imagem do rascunho?");
  if (!arq) { return "cancelado"; }
  if (!arq.exists) { throw new Error("Não achei " + arq.fsName); }

  var doc = app.documents.length ? app.activeDocument : app.documents.add(DocumentColorSpace.RGB, 1000, 1000);
  var r = doc.artboards[doc.artboards.getActiveArtboardIndex()].artboardRect;
  var w = r[2] - r[0], h = r[1] - r[3], camada, guia, item, copia, k, t, op, g, pontos, preto;

  guia = doc.layers.add();
  guia.name = "Rascunho";
  item = guia.placedItems.add();
  item.file = arq;
  k = Math.min(w / item.width, h / item.height) * 0.8;
  item.width *= k;
  item.height *= k;
  item.position = [r[0] + (w - item.width) / 2, r[1] - (h - item.height) / 2];

  camada = doc.layers.add();
  camada.name = "Traçado";
  copia = item.duplicate(camada, ElementPlacement.PLACEATBEGINNING);
  t = copia.trace();
  op = t.tracing.tracingOptions;
  op.tracingMode = TracingModeType.TRACINGMODEBLACKANDWHITE;
  op.threshold = 128;
  op.fills = true;
  op.strokes = false;
  op.ignoreWhite = true;
  try { // a escala destes três mudou entre versões: se recusar, fica o padrão
    op.pathFidelity = 50;
    op.cornerFidelity = 75;
    op.noiseFidelity = 25;
    op.snapCurveToLines = false;
  } catch (e) { /* segue com o padrão */ }
  app.redraw(); // sem isto o traçado ainda não existe na hora de expandir
  pontos = t.tracing.anchorCount;
  g = t.tracing.expandTracing();
  g.name = "Traçado para refazer";

  item.opacity = 25;
  guia.locked = true;
  doc.selection = null;
  g.selected = true;

  var msg = "Traçado com " + pontos + " pontos. Uma logo limpa costuma ter de 10 a 60.\nRode refinar-pontos.jsx ou refaça por cima com círculos e retângulos.";
  if (!args.length) { alert(msg); }
  return msg;
})(FORJA_ARGS);
