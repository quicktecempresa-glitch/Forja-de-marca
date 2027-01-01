/*
  exportar-pacote.jsx (Adobe Illustrator)

  Exporta todas as pranchetas do arquivo mestre, com o nome da prancheta virando o nome do arquivo.
  Documento RGB: SVG, PNG em 3 tamanhos e JPG.  Documento CMYK: PDF e EPS.
  Rode uma vez com o mestre-tela aberto e outra com o mestre-impressao aberto.

  Camadas bloqueadas ou ocultas ficam de fora (é assim que o fundo escuro não sai na arte).
  Como usar: Arquivo > Scripts > Outro script...
*/
#target illustrator

var FORJA_ARGS = (typeof arguments !== "undefined" && arguments.length) ? arguments : [];

(function (args) {
  var PNG = [2400, 1200, 600];

  function pasta(p) {
    var f = new Folder(p);
    if (!f.exists && !f.create()) { throw new Error("Não consegui criar " + f.fsName); }
    return f.fsName;
  }

  function prefixo(doc) {
    return decodeURI(doc.name).replace(/\.ai$/i, "").replace(/-mestre(-tela|-impressao)?$/i, "");
  }

  // copia o que está na prancheta para um documento novo, do mesmo tamanho
  function separar(doc, i) {
    var r, sel, novo, w, h, j, c, p;
    app.activeDocument = doc;
    doc.artboards.setActiveArtboardIndex(i);
    doc.selection = null;
    doc.selectObjectsOnActiveArtboard();
    sel = doc.selection;
    if (!sel || !sel.length) { return null; }
    r = doc.artboards[i].artboardRect;
    w = r[2] - r[0]; h = r[1] - r[3];
    novo = app.documents.add(doc.documentColorSpace, w, h);
    novo.artboards[0].artboardRect = [0, h, w, 0];
    for (j = 0; j < sel.length; j++) { // a seleção vem da frente para trás
      p = sel[j].position;
      c = sel[j].duplicate(novo, ElementPlacement.PLACEATEND);
      c.position = [p[0] - r[0], p[1] - r[1] + h];
    }
    return { doc: novo, largura: w, altura: h };
  }

  function exportarTela(a, raiz, logo, nome) {
    var svg = new ExportOptionsSVG(), png, jpg, i, escala, maior = Math.max(a.largura, a.altura);
    svg.coordinatePrecision = 3;
    svg.cssProperties = SVGCSSPropertyLocation.PRESENTATIONATTRIBUTES;
    svg.fontType = SVGFontType.OUTLINEFONT;
    svg.embedRasterImages = true;
    a.doc.exportFile(new File(pasta(raiz + "/svg") + "/" + nome + ".svg"), ExportType.SVG, svg);
    for (i = 0; i < PNG.length; i++) {
      escala = Math.min(PNG[i] / maior * 100, 776); // limite do Illustrator
      png = new ExportOptionsPNG24();
      png.artBoardClipping = true;
      png.antiAliasing = true;
      png.transparency = true;
      png.horizontalScale = escala;
      png.verticalScale = escala;
      a.doc.exportFile(new File(pasta(raiz + "/png") + "/" + nome + "_" + PNG[i] + "px.png"), ExportType.PNG24, png);
    }
    if (!/(negativo|branco)$/.test(nome)) { // JPG tem fundo branco: a versão clara sumiria
      jpg = new ExportOptionsJPEG();
      jpg.artBoardClipping = true;
      jpg.antiAliasing = true;
      jpg.qualitySetting = 95;
      jpg.horizontalScale = Math.min(2000 / maior * 100, 776);
      jpg.verticalScale = jpg.horizontalScale;
      a.doc.exportFile(new File(pasta(raiz + "/jpg") + "/" + nome + ".jpg"), ExportType.JPEG, jpg);
    }
  }

  function exportarImpressao(a, raiz, logo, nome) {
    var pdf = new PDFSaveOptions(), eps = new EPSSaveOptions();
    try { pdf.pDFPreset = "[PDF/X-4:2008]"; } catch (e) { /* nome do ajuste muda com o idioma: segue com o padrão */ }
    pdf.preserveEditability = false;
    pdf.viewAfterSaving = false;
    a.doc.saveAs(new File(pasta(raiz + "/pdf") + "/" + nome + "_cmyk.pdf"), pdf);
    eps.cmykPostScript = true;
    eps.embedAllFonts = true;
    a.doc.saveAs(new File(pasta(raiz + "/eps") + "/" + nome + "_cmyk.eps"), eps);
  }

  var doc = args.length ? app.open(new File(args[0])) : (app.documents.length ? app.activeDocument : null);
  if (!doc) { throw new Error("Abra o arquivo mestre antes."); }
  var destino = args.length > 1 ? new Folder(args[1]) : Folder.selectDialog("Onde salvar os arquivos?");
  if (!destino) { return "cancelado"; }

  var cmyk = doc.documentColorSpace === DocumentColorSpace.CMYK, antes = app.userInteractionLevel, slug = prefixo(doc);
  var n = 0, vazias = [], i, partes, logo, nome, a, raiz;
  app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
  pasta(destino.fsName);
  raiz = pasta(destino.fsName + (cmyk ? "/02-impressao" : "/01-tela"));
  try {
    for (i = 0; i < doc.artboards.length; i++) {
      partes = doc.artboards[i].name.split("-");
      logo = partes[0];
      nome = slug + "_" + partes.join("_");
      a = separar(doc, i);
      if (!a) { vazias.push(doc.artboards[i].name); continue; }
      try {
        if (cmyk) { exportarImpressao(a, pasta(raiz + "/" + logo), logo, nome); } else { exportarTela(a, pasta(raiz + "/" + logo), logo, nome); }
        n++;
      } finally {
        a.doc.close(SaveOptions.DONOTSAVECHANGES);
      }
    }
  } finally {
    app.userInteractionLevel = antes;
    app.activeDocument = doc;
  }
  var msg = n + " pranchetas exportadas em " + raiz + (vazias.length ? "\nVazias ou bloqueadas: " + vazias.join(", ") : "");
  if (!args.length) { alert(msg); }
  return msg;
})(FORJA_ARGS);
