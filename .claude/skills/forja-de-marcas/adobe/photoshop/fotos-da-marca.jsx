/*
  fotos-da-marca.jsx (Adobe Photoshop)

  Dá às fotos de uma pasta o mesmo tratamento: sombras na cor escura da marca, luzes na cor clara.
  Fotos de origens diferentes passam a parecer da mesma marca.

  Como usar: Arquivo > Scripts > Procurar... Ele pede a pasta das fotos e as duas cores.
  Salva JPG e PSD em camadas na subpasta "na-marca". As fotos originais não mudam.
*/
#target photoshop

var FORJA_ARGS = (typeof arguments !== "undefined" && arguments.length) ? arguments : [];

(function (args) {
  function hexOk(h) { return h && /^#?[0-9a-f]{6}$/i.test(h) ? "#" + h.replace("#", "") : null; }

  function cor(hex) {
    var c = new SolidColor();
    c.rgb.red = parseInt(hex.substring(1, 3), 16);
    c.rgb.green = parseInt(hex.substring(3, 5), 16);
    c.rgb.blue = parseInt(hex.substring(5, 7), 16);
    return c;
  }

  function camada(doc, nome, hex, modo) {
    var l = doc.artLayers.add();
    l.name = nome;
    doc.selection.selectAll();
    doc.selection.fill(cor(hex));
    doc.selection.deselect();
    l.blendMode = modo;
    return l;
  }

  var pasta = args.length ? new Folder(args[0]) : Folder.selectDialog("Pasta com as fotos");
  if (!pasta) { return "cancelado"; }
  var escura = hexOk(args.length > 1 ? args[1] : prompt("Cor das sombras (a mais escura da marca)", "#14110F"));
  var clara = hexOk(args.length > 2 ? args[2] : prompt("Cor das luzes (clara ou a cor principal)", "#F4EFE6"));
  if (!escura || !clara) { throw new Error("Use cores no formato #RRGGBB."); }

  var lista = pasta.getFiles(/\.(jpe?g|png|tiff?|psd|webp)$/i), saida = new Folder(pasta.fsName + "/na-marca"), i, doc, nome, jpg, psd, n = 0, avisos = [];
  var dlg = app.displayDialogs;
  if (!saida.exists) { saida.create(); }
  app.displayDialogs = DialogModes.NO;
  jpg = new JPEGSaveOptions(); jpg.quality = 11; jpg.embedColorProfile = true;
  psd = new PhotoshopSaveOptions(); psd.layers = true;
  try {
    for (i = 0; i < lista.length; i++) {
      doc = app.open(lista[i]);
      try {
        nome = decodeURI(lista[i].name).replace(/\.[^.]+$/, "");
        doc.flatten();
        if (doc.mode !== DocumentMode.RGB) { doc.changeMode(ChangeMode.RGB); }
        doc.activeLayer.isBackgroundLayer = false;
        doc.activeLayer.name = "foto";
        doc.activeLayer.desaturate();
        doc.activeLayer.autoContrast();
        camada(doc, "luzes", clara, BlendMode.MULTIPLY);
        camada(doc, "sombras", escura, BlendMode.SCREEN);
        doc.saveAs(new File(saida.fsName + "/" + nome + ".psd"), psd, true, Extension.LOWERCASE);
        doc.saveAs(new File(saida.fsName + "/" + nome + ".jpg"), jpg, true, Extension.LOWERCASE);
        n++;
      } catch (e) {
        avisos.push(decodeURI(lista[i].name) + ": " + e.message);
      } finally {
        doc.close(SaveOptions.DONOTSAVECHANGES);
      }
    }
  } finally {
    app.displayDialogs = dlg;
  }
  var msg = n + " fotos prontas em " + saida.fsName + (avisos.length ? "\n\nAtenção:\n" + avisos.join("\n") : "");
  if (!args.length) { alert(msg); }
  return msg;
})(FORJA_ARGS);
