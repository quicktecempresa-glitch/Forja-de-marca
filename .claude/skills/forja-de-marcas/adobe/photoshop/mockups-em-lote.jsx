/*
  mockups-em-lote.jsx (Adobe Photoshop)

  Abre cada mockup (PSD ou PSB) de uma pasta, troca a arte dentro do objeto inteligente e salva JPG.
  Os arquivos de mockup originais não são alterados.

  Como usar: Arquivo > Scripts > Procurar... e escolha este arquivo.
  Ele pede: a pasta dos mockups, a arte (SVG, PNG, PDF ou AI) e a pasta de saída.

  Quer artes diferentes para cada lugar? Ponha um mockups.json na pasta dos mockups:
  {
    "padrao":  {"arte": "C:/marca/principal_cor.png", "ocupa": 0.6},
    "camadas": {
      "frente": {"arte": "C:/marca/simbolo_branco.png", "fundo": "#14110F", "ocupa": 1.4},
      "verso":  {"arte": "C:/marca/principal_cor.png",  "fundo": "#FFFFFF", "ocupa": 0.5}
    }
  }
  "camadas" compara com o nome da camada no PSD, sem diferenciar maiúsculas. "ocupa" é a fração da área; passa de 1 para cortar.
*/
#target photoshop

var FORJA_ARGS = (typeof arguments !== "undefined" && arguments.length) ? arguments : [];

(function (args) {
  // nomes que os mockups prontos costumam usar na camada que recebe a arte
  var SINAIS = /logo|arte|design|artwork|your|seu |sua |place|insert|edit|change|replace|simbolo|símbolo|frente|verso|front|back|screen|tela/i;

  function lerJson(arq) {
    arq.encoding = "UTF-8";
    if (!arq.open("r")) { throw new Error("Não consegui abrir " + arq.fsName); }
    var t = arq.read(), resto;
    arq.close();
    if (t.charCodeAt(0) === 0xFEFF) { t = t.substring(1); }
    resto = t.replace(/\\(?:["\\\/bfnrt]|u[0-9a-fA-F]{4})/g, "@")
      .replace(/"[^"\\\n\r]*"|true|false|null|-?\d+(?:\.\d*)?(?:[eE][+\-]?\d+)?/g, "]")
      .replace(/(?:^|:|,)(?:\s*\[)+/g, "");
    if (!/^[\],:{}\s]*$/.test(resto)) { throw new Error(arq.name + " está com erro de escrita."); }
    return eval("(" + t + ")");
  }

  function inteligentes(dono, saida) {
    var i, l;
    for (i = 0; i < dono.layers.length; i++) {
      l = dono.layers[i];
      if (l.typename === "LayerSet") { inteligentes(l, saida); }
      else if (l.kind === LayerKind.SMARTOBJECT && !l.allLocked) { saida.push(l); }
    }
    return saida;
  }

  function ligado(l) { // objeto vinculado a arquivo de fora: editar mudaria o arquivo de alguém
    var r = new ActionReference(), d, k = stringIDToTypeID("smartObject");
    r.putIdentifier(charIDToTypeID("Lyr "), l.id);
    d = executeActionGet(r);
    if (!d.hasKey(k)) { return false; }
    d = d.getObjectValue(k);
    return d.hasKey(stringIDToTypeID("linked")) && d.getBoolean(stringIDToTypeID("linked"));
  }

  function receita(nome, cfg) {
    var k;
    for (k in cfg.camadas) { if (cfg.camadas.hasOwnProperty(k) && nome.toLowerCase().indexOf(k.toLowerCase()) >= 0) { return cfg.camadas[k]; } }
    return null;
  }

  function cor(hex) {
    var c = new SolidColor();
    c.rgb.red = parseInt(hex.substring(1, 3), 16);
    c.rgb.green = parseInt(hex.substring(3, 5), 16);
    c.rgb.blue = parseInt(hex.substring(5, 7), 16);
    return c;
  }

  function colocar(arq) {
    var d = new ActionDescriptor();
    d.putPath(charIDToTypeID("null"), arq);
    d.putEnumerated(charIDToTypeID("FTcs"), charIDToTypeID("QCSt"), charIDToTypeID("Qcsa"));
    executeAction(charIDToTypeID("Plc "), d, DialogModes.NO);
    return app.activeDocument.activeLayer;
  }

  function trocar(camada, r, mock) {
    var d, i, b, w, h, k, l, fundo;
    app.activeDocument = mock;
    mock.activeLayer = camada;
    executeAction(stringIDToTypeID("placedLayerEditContents"), new ActionDescriptor(), DialogModes.NO);
    d = app.activeDocument;
    if (d === mock) { throw new Error("o conteúdo de \"" + camada.name + "\" não abriu"); }
    try {
      if (d.mode !== DocumentMode.RGB) { d.changeMode(ChangeMode.RGB); }
      for (i = 0; i < d.layers.length; i++) { if (!d.layers[i].isBackgroundLayer) { d.layers[i].visible = false; } }
      if (r.fundo) {
        fundo = d.artLayers.add();
        fundo.name = "fundo da marca";
        d.selection.selectAll();
        d.selection.fill(cor(r.fundo));
        d.selection.deselect();
      }
      l = colocar(new File(r.arte));
      b = l.bounds;
      w = b[2].as("px") - b[0].as("px"); h = b[3].as("px") - b[1].as("px");
      k = Math.min(d.width.as("px") / w, d.height.as("px") / h) * (r.ocupa || 0.6) * 100;
      l.resize(k, k, AnchorPosition.MIDDLECENTER);
      b = l.bounds;
      l.translate(new UnitValue(d.width.as("px") / 2 - (b[0].as("px") + b[2].as("px")) / 2, "px"), new UnitValue(d.height.as("px") / 2 - (b[1].as("px") + b[3].as("px")) / 2, "px"));
      d.close(SaveOptions.SAVECHANGES); // grava só dentro do mockup aberto na memória
    } catch (e) {
      d.close(SaveOptions.DONOTSAVECHANGES);
      throw e;
    }
    app.activeDocument = mock;
  }

  var entrada = args.length ? new Folder(args[0]) : Folder.selectDialog("Pasta com os mockups (PSD ou PSB)");
  if (!entrada) { return "cancelado"; }
  var cfgArq = new File(entrada.fsName + "/mockups.json"), cfg = cfgArq.exists ? lerJson(cfgArq) : { padrao: {}, camadas: {} }, arte, saida;
  cfg.padrao = cfg.padrao || {};
  cfg.camadas = cfg.camadas || {};
  if (args.length > 1 && args[1]) { cfg.padrao.arte = args[1]; }
  if (!cfg.padrao.arte && !cfgArq.exists) {
    arte = File.openDialog("Qual arte vai nos mockups?");
    if (!arte) { return "cancelado"; }
    cfg.padrao.arte = arte.fsName;
  }
  saida = args.length > 2 ? new Folder(args[2]) : Folder.selectDialog("Onde salvar as imagens?");
  if (!saida) { return "cancelado"; }
  if (!saida.exists) { saida.create(); }

  var lista = entrada.getFiles(/\.(psd|psb)$/i), i, j, doc, sos, alvos, r, jpg, feitas = 0, trocadas, avisos = [], dlg = app.displayDialogs, regua = app.preferences.rulerUnits;
  app.displayDialogs = DialogModes.NO;
  app.preferences.rulerUnits = Units.PIXELS;
  jpg = new JPEGSaveOptions();
  jpg.quality = 11;
  jpg.embedColorProfile = true;
  try {
    for (i = 0; i < lista.length; i++) {
      doc = app.open(lista[i]);
      try {
        sos = inteligentes(doc, []);
        alvos = [];
        for (j = 0; j < sos.length; j++) { r = receita(sos[j].name, cfg); if (r) { alvos.push([sos[j], r]); } }
        if (!alvos.length && cfg.padrao.arte) { // sem regra para este mockup: usa o nome da camada, ou a única que existir
          for (j = 0; j < sos.length; j++) { if (SINAIS.test(sos[j].name) || sos.length === 1) { alvos.push([sos[j], cfg.padrao]); } }
        }
        if (!alvos.length) { avisos.push(decodeURI(lista[i].name) + ": não sei qual camada recebe a arte. Renomeie para LOGO."); continue; }
        trocadas = 0;
        for (j = 0; j < alvos.length; j++) {
          if (ligado(alvos[j][0])) { avisos.push(decodeURI(lista[i].name) + ": \"" + alvos[j][0].name + "\" é vinculada a outro arquivo, deixei como está."); continue; }
          trocar(alvos[j][0], { arte: alvos[j][1].arte || cfg.padrao.arte, fundo: alvos[j][1].fundo, ocupa: alvos[j][1].ocupa || cfg.padrao.ocupa }, doc);
          trocadas++;
        }
        if (!trocadas) { continue; }
        doc.saveAs(new File(saida.fsName + "/" + decodeURI(lista[i].name).replace(/\.(psd|psb)$/i, "") + ".jpg"), jpg, true, Extension.LOWERCASE);
        feitas++;
      } catch (e) {
        avisos.push(decodeURI(lista[i].name) + ": " + e.message);
      } finally {
        doc.close(SaveOptions.DONOTSAVECHANGES);
      }
    }
  } finally {
    app.displayDialogs = dlg;
    app.preferences.rulerUnits = regua;
  }
  var msg = feitas + " de " + lista.length + " mockups prontos em " + saida.fsName + (avisos.length ? "\n\nAtenção:\n" + avisos.join("\n") : "");
  if (!args.length) { alert(msg); }
  return msg;
})(FORJA_ARGS);
