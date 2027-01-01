/*
  preparar-rascunho.jsx (Adobe Photoshop)

  Transforma a foto do caderno em preto no branco limpo, pronto para vetorizar no Illustrator:
  tira sombra e luz desigual, limpa o grão do papel e aumenta a imagem se ela for pequena.

  Como usar: Arquivo > Scripts > Procurar... e escolha a foto.
  Salva NOME-limpo.png ao lado da foto. A foto original não muda.
*/
#target photoshop

var FORJA_ARGS = (typeof arguments !== "undefined" && arguments.length) ? arguments : [];

(function (args) {
  var arq = args.length ? new File(args[0]) : File.openDialog("Qual é a foto do rascunho?");
  if (!arq) { return "cancelado"; }
  if (!arq.exists) { throw new Error("Não achei " + arq.fsName); }
  var corte = args.length > 1 ? parseInt(args[1], 10) : 176; // menor: traço mais fino; maior: traço mais cheio

  var dlg = app.displayDialogs, regua = app.preferences.rulerUnits, doc, base, luz, maior, k, png, saida;
  app.displayDialogs = DialogModes.NO;
  app.preferences.rulerUnits = Units.PIXELS;
  doc = app.open(arq);
  try {
    doc.flatten();
    if (doc.mode !== DocumentMode.GRAYSCALE) { doc.changeMode(ChangeMode.GRAYSCALE); }
    if (doc.bitsPerChannel !== BitsPerChannelType.EIGHT) { doc.bitsPerChannel = BitsPerChannelType.EIGHT; }
    maior = Math.max(doc.width.as("px"), doc.height.as("px"));
    if (maior < 2400 || maior > 4000) { // pequena serrilha; grande demais só pesa
      k = (maior < 2400 ? 2400 : 4000) / maior;
      doc.resizeImage(new UnitValue(Math.round(doc.width.as("px") * k), "px"), new UnitValue(Math.round(doc.height.as("px") * k), "px"), 300, ResampleMethod.BICUBIC);
      maior *= k;
    }
    base = doc.activeLayer;
    luz = base.duplicate();
    doc.activeLayer = luz;
    luz.applyMaximum(Math.min(60, Math.round(maior / 80))); // apaga o traço, sobra só o papel
    luz.applyGaussianBlur(Math.min(250, maior / 45));
    luz.blendMode = BlendMode.DIVIDE; // foto dividida pelo papel: a sombra some
    doc.flatten();
    doc.activeLayer.applyMedianNoise(3);
    doc.activeLayer.applyGaussianBlur(2);
    doc.activeLayer.threshold(corte);
    saida = new File(arq.parent.fsName + "/" + decodeURI(arq.name).replace(/\.[^.]+$/, "") + "-limpo.png");
    png = new PNGSaveOptions();
    doc.saveAs(saida, png, true, Extension.LOWERCASE);
  } finally {
    doc.close(SaveOptions.DONOTSAVECHANGES);
    app.displayDialogs = dlg;
    app.preferences.rulerUnits = regua;
  }
  var msg = "Rascunho limpo em " + saida.fsName + "\nAgora rode vetorizar-rascunho.jsx no Illustrator.";
  if (!args.length) { alert(msg); }
  return msg;
})(FORJA_ARGS);
