// Montaggio automatico videoclip - Sport & Services Padel
// Modulo -> GitHub (montatore) -> Drive "2 Da approvare" -> tu approvi -> YouTube

var CARTELLE = {
  principale: '1VcuWfE5Sk3YPNVevq6JIHBtPvo_awXvx',
  montare: '1yliYAhdNbcOCJzdpsA3IRMAV1i0dOEJg',
  approvare: '1M6rFB9pl6_yWZdD25ndBKIFRwqRcMh-C',
  approvati: '1JTky-fanmqyLx3k276_W-Wm-w-SJsrfl',
  rifare: '1hoEamwHu1Rby2H4JNjPe1GJxwLlmM-wa',
  musiche: '1kfQ1PggGappeSpwuxl_eLhUd9Os7AIMK'
};
var REPO = 'csainpadelclubcup/montatore-video';
var MAIL = 'gianluca.micarelli@gmail.com';
var PROP = PropertiesService.getScriptProperties();
// Colonne del foglio "Stato"
var C = { data: 1, video: 2, descr: 3, durata: 4, modello: 5, stato: 6, clip: 7, youtube: 8, avvisato: 9, sport: 10 };

// ---------------------------------------------------------------- 1. da eseguire una volta
function impostaTutto() {
  var cart = DriveApp.getFolderById(CARTELLE.principale);
  var form = FormApp.create('Montaggio videoclip');
  form.setDescription('Carica il video, scrivi allievo, maglia, colpo e secondi, scegli durata e modello.');
  form.addParagraphTextItem().setTitle('Descrizione')
    .setHelpText('Esempio: Lamberto Grutter, maglia rossa, diritto a rimbalzo, 0:12-0:18, 0:45-0:52')
    .setRequired(true);
  form.addListItem().setTitle('Durata clip')
    .setChoiceValues(['15 secondi', '30 secondi', '45 secondi', '1 minuto']).setRequired(true);
  form.addListItem().setTitle('Modello')
    .setChoiceValues(['Spot', 'Cinema', 'Glitch', 'Ralenti', 'Schermo diviso', 'Tutti (prova)']).setRequired(true);
  var ss = SpreadsheetApp.create('Montaggio videoclip - Richieste');
  form.setDestination(FormApp.DestinationType.SPREADSHEET, ss.getId());
  var st = ss.insertSheet('Stato');
  st.appendRow(['Data', 'Video', 'Descrizione', 'Durata', 'Modello', 'Stato', 'Clip', 'YouTube', 'Avvisato', 'Sport']);
  st.setFrozenRows(1);
  [form.getId(), ss.getId()].forEach(function (id) { DriveApp.getFileById(id).moveTo(cart); });
  PROP.setProperty('FORM', form.getId());
  PROP.setProperty('FOGLIO', ss.getId());
  ScriptApp.getProjectTriggers().forEach(function (t) { ScriptApp.deleteTrigger(t); });
  ScriptApp.newTrigger('nuovaRichiesta').forForm(form).onFormSubmit().create();
  ScriptApp.newTrigger('giornaliero').timeBased().everyDays(1).atHour(6).create();
  Logger.log('Modulo da modificare: ' + form.getEditUrl());
  Logger.log('Modulo da compilare: ' + form.getPublishedUrl());
  Logger.log('Foglio: ' + ss.getUrl());
}

// ---------------------------------------------------------------- 2. arrivo di una richiesta
function nuovaRichiesta(e) {
  var r = e.response;
  var v = { descr: '', durata: '30 secondi', modello: 'Spot', video: '', musica: '' };
  r.getItemResponses().forEach(function (ir) {
    var t = ir.getItem().getTitle().toLowerCase();
    var a = ir.getResponse();
    if (t.indexOf('descr') >= 0) v.descr = a;
    else if (t.indexOf('durata') >= 0) v.durata = a;
    else if (t.indexOf('modello') >= 0) v.modello = a;
    else if (t.indexOf('musica') >= 0) v.musica = [].concat(a)[0] || '';
    else if (t.indexOf('video') >= 0) v.video = [].concat(a)[0] || '';
  });
  if (!v.video) return;
  var riga = aggiungiRiga(v.video, v.descr, v.durata, v.modello, v.musica);
  avvia(riga);
}

function aggiungiRiga(videoId, descr, durata, modello, musicaId, sport) {
  var st = foglioStato();
  st.appendRow([new Date(), 'https://drive.google.com/file/d/' + videoId + '/view', descr, durata, modello, 'in attesa', '', '', '', sport || 'Padel']);
  var riga = st.getLastRow();
  st.getRange(riga, C.video).setNote(musicaId ? 'musica:' + musicaId : '');
  return riga;
}

// ---------------------------------------------------------------- 3. invio al montatore
function avvia(riga) {
  var st = foglioStato();
  var row = st.getRange(riga, 1, 1, 10).getValues()[0];
  var sport = String(row[C.sport - 1] || 'Padel');
  var videoId = idDa(row[C.video - 1]);
  var nota = st.getRange(riga, C.video).getNote();
  var musicaId = nota.indexOf('musica:') === 0 ? nota.substring(7) : '';
  var descr = String(row[C.descr - 1]);
  var t = titolo(descr, sport);
  var d = {
    video: videoId, musica: musicaId, descrizione: descr, durata: String(row[C.durata - 1]),
    modello: String(row[C.modello - 1]), nome_file: t.file, titolo: t.youtube,
    cartella: CARTELLE.approvare, foglio: PROP.getProperty('FOGLIO'),
    intervallo: 'Stato!F' + riga + ':G' + riga, riga: riga, sport: sport
  };
  var res = UrlFetchApp.fetch('https://api.github.com/repos/' + REPO + '/dispatches', {
    method: 'post', contentType: 'application/json', muteHttpExceptions: true,
    headers: { Authorization: 'Bearer ' + PROP.getProperty('GITHUB_TOKEN'), Accept: 'application/vnd.github+json' },
    payload: JSON.stringify({ event_type: 'monta', client_payload: { tk: ScriptApp.getOAuthToken(), d: d } })
  });
  var ok = res.getResponseCode() === 204;
  st.getRange(riga, C.stato).setValue(ok ? 'in montaggio' : 'errore invio ' + res.getResponseCode());
}

// ---------------------------------------------------------------- 4. ogni giorno alle 6
function giornaliero() {
  var st = foglioStato();
  var dati = st.getDataRange().getValues();
  // richieste rimaste in attesa
  for (var i = 1; i < dati.length; i++) {
    if (dati[i][C.stato - 1] === 'in attesa') avvia(i + 1);
  }
  // clip pronte da approvare
  var pronte = {};
  iteraCartella(CARTELLE.approvare, function (f, meta) {
    if (!meta.riga) return;
    (pronte[meta.riga] = pronte[meta.riga] || []).push(f.getName().replace('.mp4', '') + ': ' + f.getUrl());
  });
  Object.keys(pronte).forEach(function (r) {
    var s = st.getRange(+r, C.stato).getValue();
    if (s === 'in montaggio' || s === 'da approvare') {
      st.getRange(+r, C.stato).setValue('da approvare');
      st.getRange(+r, C.clip).setValue(pronte[r].join('\n'));
    }
  });
  // clip rifiutate
  iteraCartella(CARTELLE.rifare, function (f, meta) {
    if (meta.riga) st.getRange(meta.riga, C.stato).setValue('da rifare');
  });
  // clip approvate -> YouTube
  iteraCartella(CARTELLE.approvati, function (f, meta) {
    if (!meta.youtube) pubblica(f, meta);
  });
  // avviso per le clip da approvare
  dati = st.getDataRange().getValues();
  var nuove = [];
  for (var j = 1; j < dati.length; j++) {
    if (dati[j][C.stato - 1] === 'da approvare' && !dati[j][C.avvisato - 1]) {
      nuove.push('- ' + dati[j][C.descr - 1] + '\n' + dati[j][C.clip - 1]);
      st.getRange(j + 1, C.avvisato).setValue('sì');
    }
  }
  if (nuove.length) {
    MailApp.sendEmail(MAIL, 'Videoclip da approvare (' + nuove.length + ')',
      'Clip pronte nella cartella "2 Da approvare":\n\n' + nuove.join('\n\n') +
      '\n\nSe va bene spostala in "3 Approvati", altrimenti in "4 Da rifare".\n' +
      'https://drive.google.com/drive/folders/' + CARTELLE.approvare);
  }
}

function pubblica(f, meta) {
  var vid = YouTube.Videos.insert({
    snippet: {
      title: (meta.titolo || f.getName().replace('.mp4', '')).substring(0, 100),
      description: (meta.sport || 'Padel') + ' School Sport & Services\nhttps://sportandservicespadel.it',
      categoryId: '17', tags: [(meta.sport || 'Padel').toLowerCase(), 'Sport & Services', (meta.sport || 'Padel').toLowerCase() + ' school']
    },
    status: { privacyStatus: 'public', selfDeclaredMadeForKids: false }
  }, 'snippet,status', f.getBlob());
  meta.youtube = vid.id;
  f.setDescription(JSON.stringify(meta));
  if (meta.riga) {
    var st = foglioStato();
    st.getRange(meta.riga, C.stato).setValue('su YouTube');
    st.getRange(meta.riga, C.youtube).setValue('https://youtu.be/' + vid.id);
  }
  return vid.id;
}

// ---------------------------------------------------------------- pagina "Videoclip" del Planner (App web)
var NOMI_MODELLI = { spot: 'Spot', cinema: 'Cinema', glitch: 'Glitch', ralenti: 'Ralenti', schermo: 'Schermo diviso' };

function doPost(e) {
  var q = {};
  try { q = JSON.parse(e.postData.contents || '{}'); } catch (x) { q = {}; }
  var pw = PROP.getProperty('PLANNER_PASSWORD');
  var out;
  try {
    if (!pw || q.pw !== pw) out = { errore: 'password' };
    else if (q.op === 'approva') out = approva(q.id);
    else if (q.op === 'modifica') out = modifica(q.id, q.testo);
    else if (q.op === 'scarta') out = scarta(q.id);
    else if (q.op === 'carica') out = sessioneCaricamento(q.nome, q.tipo, q.dimensione, q.musica);
    else if (q.op === 'monta') out = nuovoMontaggio(q);
    else out = elenco();
  } catch (err) {
    out = { errore: String(err).substring(0, 200) };
  }
  return ContentService.createTextOutput(JSON.stringify(out)).setMimeType(ContentService.MimeType.JSON);
}

function elenco() {
  var st = foglioStato(), clip = [], corso = [];
  // richieste rimaste in attesa: partono subito
  var att = st.getDataRange().getValues();
  for (var k = 1; k < att.length; k++) if (att[k][C.stato - 1] === 'in attesa') avvia(k + 1);
  iteraCartella(CARTELLE.approvare, function (f, meta) {
    try { f.setSharing(DriveApp.Access.ANYONE_WITH_LINK, DriveApp.Permission.VIEW); } catch (x) {}
    clip.push({
      id: f.getId(), nome: f.getName().replace('.mp4', ''),
      descr: meta.riga ? String(st.getRange(meta.riga, C.descr).getValue()) : '',
      data: Utilities.formatDate(f.getDateCreated(), 'Europe/Rome', 'dd/MM HH:mm'), t: f.getDateCreated().getTime()
    });
  });
  clip.sort(function (a, b) { return b.t - a.t; });
  var dati = st.getDataRange().getValues();
  for (var i = 1; i < dati.length; i++) {
    if (/attesa|montaggio/.test(dati[i][C.stato - 1])) corso.push(String(dati[i][C.descr - 1]).split(',')[0] + ' – ' + dati[i][C.modello - 1]);
  }
  return { clip: clip, corso: corso };
}

function approva(id) {
  var f = DriveApp.getFileById(id);
  var meta = JSON.parse(f.getDescription() || '{}');
  f.moveTo(DriveApp.getFolderById(CARTELLE.approvati));
  var yt = pubblica(f, meta);
  return { ok: true, youtube: 'https://youtu.be/' + yt };
}

function modifica(id, testo) {
  var f = DriveApp.getFileById(id);
  var meta = JSON.parse(f.getDescription() || '{}');
  if (!meta.riga) return { errore: 'clip senza richiesta' };
  var st = foglioStato();
  var d = String(st.getRange(meta.riga, C.descr).getValue());
  st.getRange(meta.riga, C.descr).setValue(d + ', ' + String(testo || '').replace(/\n/g, ', '));
  st.getRange(meta.riga, C.modello).setValue(NOMI_MODELLI[meta.modello] || 'Spot');
  st.getRange(meta.riga, C.avvisato).setValue('');
  f.setTrashed(true);
  avvia(meta.riga);
  return { ok: true };
}

// caricamento diretto da telefono/PC verso Drive (anche file grandi)
function sessioneCaricamento(nome, tipo, dimensione, musica) {
  var meta = { name: nome, parents: [musica ? CARTELLE.musiche : CARTELLE.montare] };
  var res = UrlFetchApp.fetch('https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable', {
    method: 'post', contentType: 'application/json', muteHttpExceptions: true,
    headers: {
      Authorization: 'Bearer ' + ScriptApp.getOAuthToken(),
      'X-Upload-Content-Type': tipo || 'video/mp4',
      'X-Upload-Content-Length': String(dimensione || ''),
      Origin: 'https://sportandservicespadel.it'
    },
    payload: JSON.stringify(meta)
  });
  var url = res.getHeaders()['Location'] || res.getHeaders()['location'];
  return url ? { url: url } : { errore: 'caricamento non avviato (' + res.getResponseCode() + ')' };
}

function nuovoMontaggio(q) {
  if (!q.id) return { errore: 'manca il video' };
  var riga = aggiungiRiga(q.id, q.descr || '', q.durata || '30 secondi', q.modello || 'Spot', q.musica || '', q.sport || 'Padel');
  avvia(riga);
  return { ok: true, stato: foglioStato().getRange(riga, C.stato).getValue() };
}

function scarta(id) {
  var f = DriveApp.getFileById(id);
  f.setTrashed(true);
  return { ok: true };
}

// ---------------------------------------------------------------- prova con il video già in "1 Da montare"
function provaIniziale() {
  var it = DriveApp.getFolderById(CARTELLE.montare).getFiles();
  if (!it.hasNext()) { Logger.log('Nessun video in "1 Da montare"'); return; }
  var f = it.next();
  var st = foglioStato();
  var riga = st.getLastRow() >= 2 && idDa(st.getRange(2, C.video).getValue()) === f.getId() ? 2 :
    aggiungiRiga(f.getId(), 'Gabriele, maglia gialla', '30 secondi', 'Tutti (prova)', '');
  avvia(riga);
  Logger.log('Inviato: ' + f.getName() + ' -> ' + foglioStato().getRange(riga, C.stato).getValue());
}

// ---------------------------------------------------------------- utilità
function foglioStato() {
  return SpreadsheetApp.openById(PROP.getProperty('FOGLIO')).getSheetByName('Stato');
}

function idDa(link) {
  var m = String(link).match(/[-\w]{25,}/);
  return m ? m[0] : '';
}

function titolo(descr, sport) {
  var parti = descr.split(/[,;\n]/).map(function (s) { return s.trim(); }).filter(function (s) {
    return s && !/magli|t-shirt|divisa/i.test(s) && !/\d+\s*[-–]\s*\d/.test(s);
  });
  sport = sport || 'Padel';
  var nome = parti[0] || sport;
  var colpo = parti[1] || '';
  var base = colpo ? colpo.charAt(0).toUpperCase() + colpo.slice(1) + ' - ' + nome : nome;
  return { file: base, youtube: base + ' | Sport & Services ' + sport };
}

function iteraCartella(id, fn) {
  var it = DriveApp.getFolderById(id).getFiles();
  while (it.hasNext()) {
    var f = it.next();
    var meta = {};
    try { meta = JSON.parse(f.getDescription() || '{}'); } catch (e) { meta = {}; }
    fn(f, meta);
  }
}
