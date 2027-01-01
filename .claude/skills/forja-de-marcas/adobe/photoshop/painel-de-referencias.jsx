/*
  painel-de-referencias.jsx (Adobe Photoshop)

  Monta um painel com as imagens de uma pasta, em linhas encaixadas, sem distorcer nem cortar.
  Cada imagem vira uma camada com o nome do arquivo.

  Como usar: Arquivo > Scripts > Procurar... e escolha a pasta.
  Salva painel.psd e painel.jpg dentro da própria pasta.
*/
#target photoshop

var FORJA_ARGS = (typeof arguments !== "undefined" && arguments.length) ? arguments : [];

(function (args) {
  var LARG = 3840, MARGEM = 90, VAO = 28;
  var pasta = args.length ? new Folder(args[0]) : Folder.selectDialog("Pasta com as referências");
  if (!pasta) { return "cancelado"; }
  var todos = pasta.getFiles(/\.(jpe?g|png|tiff?|psd|webp)$/i), lista = [], i, j, linhas = [], linha = [], soma = 0, alvo, y, x, h, doc, d, l, q, jpg, psd, medidas = [], cor;
  for (i = 0; i < todos.length; i++) { if (!/^painel\./i.test(todos[i].name)) { lista.push(todos[i]); } }
  if (!lista.length) { throw new Error("A pasta não tem imagens."); }
  lista.sort(function (a, b) { return a.name < b.name ? -1 : 1; });

  var dlg = app.displayDialogs, regua = app.preferences.rulerUnits, util = LARG - 2 * MARGEM;
  app.displayDialogs = DialogModes.NO;
  app.preferences.rulerUnits = Units.PIXELS;
  try {
    for (i = 0; i < lista.length; i++) {
      d = app.open(lista[i]);
      medidas.push({ arq: lista[i], prop: d.width.as("px") / d.height.as("px") });
      d.close(SaveOptions.DONOTSAVECHANGES);
    }
    // altura de linha que dá um painel perto de 16:9
    soma = 0;
    for (i = 0; i < medidas.length; i++) { soma += medidas[i].prop; }
    alvo = Math.sqrt(util * (LARG * 9 / 16 - 2 * MARGEM) / soma);
    soma = 0;
    for (i = 0; i < medidas.length; i++) {
      linha.push(medidas[i]);
      soma += medidas[i].prop;
      if (soma * alvo + VAO * (linha.length - 1) >= util || i === medidas.length - 1) {
        h = (util - VAO * (linha.length - 1)) / soma;
        if (i === medidas.length - 1) { h = Math.min(h, alvo * 1.35); } // a última linha não estoura
        linhas.push({ itens: linha, h: h });
        linha = [];
        soma = 0;
      }
    }
    y = MARGEM;
    for (i = 0; i < linhas.length; i++) { linhas[i].y = y; y += linhas[i].h + VAO; }
    doc = app.documents.add(new UnitValue(LARG, "px"), new UnitValue(Math.round(y - VAO + MARGEM), "px"), 72, "painel", NewDocumentMode.RGB, DocumentFill.WHITE);
    for (i = 0; i < linhas.length; i++) {
      x = MARGEM;
      for (j = 0; j < linhas[i].itens.length; j++) {
        q = linhas[i].itens[j];
        h = linhas[i].h;
        d = app.open(q.arq);
        d.flatten();
        if (d.mode !== DocumentMode.RGB) { d.changeMode(ChangeMode.RGB); }
        d.resizeImage(new UnitValue(Math.round(h * q.prop), "px"), new UnitValue(Math.round(h), "px"), 72, ResampleMethod.BICUBICSHARPER);
        l = d.activeLayer.duplicate(doc, ElementPlacement.PLACEATBEGINNING);
        d.close(SaveOptions.DONOTSAVECHANGES);
        app.activeDocument = doc;
        l.name = decodeURI(q.arq.name);
        l.translate(new UnitValue(Math.round(x) - l.bounds[0].as("px"), "px"), new UnitValue(Math.round(linhas[i].y) - l.bounds[1].as("px"), "px"));
        x += h * q.prop + VAO;
      }
    }
    psd = new PhotoshopSaveOptions();
    psd.layers = true;
    doc.saveAs(new File(pasta.fsName + "/painel.psd"), psd, true, Extension.LOWERCASE);
    jpg = new JPEGSaveOptions();
    jpg.quality = 10;
    doc.saveAs(new File(pasta.fsName + "/painel.jpg"), jpg, true, Extension.LOWERCASE);
  } finally {
    app.displayDialogs = dlg;
    app.preferences.rulerUnits = regua;
  }
  var msg = medidas.length + " referências em " + linhas.length + " linhas. Painel salvo em " + pasta.fsName;
  if (!args.length) { alert(msg); }
  return msg;
})(FORJA_ARGS);
