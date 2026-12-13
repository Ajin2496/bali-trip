var SHEET = 'Responses';
var HEAD = ['Time', 'Name', 'Category', 'Place', 'Choice', 'Key'];

function sheet_() {
  var ss = SpreadsheetApp.getActive();
  var sh = ss.getSheetByName(SHEET) || ss.insertSheet(SHEET);
  sh.getRange(1, 1, 1, HEAD.length).setValues([HEAD]);
  return sh;
}

function clean_(s) {
  s = String(s == null ? '' : s).trim().slice(0, 200);
  return /^[=+\-@]/.test(s) ? "'" + s : s;
}

function out_(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}

// Friends send their picks here (replaces earlier picks by the same name)
function doPost(e) {
  var lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    var d = JSON.parse(e.postData.contents);
    var name = clean_(d.name).slice(0, 40);
    if (!name) return out_({ ok: false });
    var sh = sheet_();
    var vals = sh.getDataRange().getValues();
    for (var i = vals.length - 1; i >= 1; i--) {
      if (String(vals[i][1]).toLowerCase() === name.toLowerCase()) sh.deleteRow(i + 1);
    }
    var now = new Date();
    var rows = (d.picks || []).slice(0, 300).filter(function (p) {
      return ['want', 'maybe', 'skip'].indexOf(p.c) >= 0;
    }).map(function (p) {
      return [now, name, clean_(p.tab), clean_(p.t), p.c, clean_(p.k)];
    });
    if (rows.length) sh.getRange(sh.getLastRow() + 1, 1, rows.length, HEAD.length).setValues(rows);
    return out_({ ok: true, n: rows.length });
  } finally {
    lock.releaseLock();
  }
}

// The page reads everyone's picks from here
function doGet() {
  var v = sheet_().getDataRange().getValues();
  var people = {}, items = {};
  for (var i = 1; i < v.length; i++) {
    var name = v[i][1], c = v[i][4], k = v[i][5];
    if (!name || !k) continue;
    people[name] = 1;
    var it = items[k] || (items[k] = { w: [], m: [], s: [] });
    if (c === 'want') it.w.push(name);
    else if (c === 'maybe') it.m.push(name);
    else if (c === 'skip') it.s.push(name);
  }
  return out_({ people: Object.keys(people), items: items });
}
