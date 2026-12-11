/**
 * The Apps Script puppet: the backend's hands inside Google.
 *
 * It runs on the convention's Google account (state.uhsjcl@gmail.com, managed
 * with clasp and deployed by .github/workflows/apps-script.yml). Modal cannot
 * act as a Google account without domain-wide delegation; this script can.
 *
 * MAIL (`send`): emailed sign-in codes, and the alert
 * to the Registration Chairs when a sponsor changes their sign-in address on
 * first sign-in (backend/lib/mail.py). It sends from the `state@uhsjcl.org`
 * alias, which must be a verified "Send mail as" address of this account.
 *
 * THE DRIVE OPERATIONS (`upload`, `fetch`, `list`, `mkdir`, `trash`,
 * `convert`) file contest entries, photos, site pages and backups under the
 * folder in the setting drive.contests_root.
 *
 * IT HOLDS NO CONFIGURATION. Folder IDs, filenames, and retention rules all
 * travel in the request payload from Modal. The ONE secret in Script Properties
 * is a shared HMAC key, because this web app is deployed as "execute as me /
 * anyone with the link" and otherwise has no way to know the caller is actually
 * our backend.
 *
 * SCANNED FORMS (`share`, `unshare`, `count`). Each chapter has a folder under
 * the forms root (setting drive.forms_root) where its sponsors upload scans of
 * the waivers and medical forms. The site makes the folder (`mkdir`), shares
 * it with the sponsors as editors WITHOUT Google's notification email and
 * without letting them re-share it, and counts what is in each folder so the
 * Registration Chairs can see who has uploaded nothing. Everything in it is
 * trashed at the post-convention deletion.
 *
 * SETUP
 *   1. Script Properties: set SHARED_KEY to a long random string, and set the
 *      same value as APPS_SCRIPT_KEY in Modal Secrets.
 *   2. Deploy > New deployment > Web app, execute as me, anyone with the link.
 *   3. Put the /exec URL in Modal Secrets as APPS_SCRIPT_URL.
 *
 *   Re-deploying can mint a NEW URL. If exports start failing silently, that is
 *   the first thing to check. See docs/RUNBOOK.md.
 */

/** Requests older than this are rejected, so a captured request cannot be
 *  replayed tomorrow. */
var MAX_AGE_SECONDS = 300;

/** Bump when the script changes, so scripts/check_puppet.py can tell which
 *  copy a deployment is really running. */
var VERSION = '2026-12-08-forms';

/** Pictures embedded in a converted page. Keep in step with htmlclean.py. */
var MAX_IMAGE_BYTES = 4 * 1024 * 1024;
var MAX_IMAGES = 40;
var MAX_IMAGE_TOTAL = 16 * 1024 * 1024;

function doPost(e) {
  try {
    var request = JSON.parse(e.postData.contents);

    if (!verify(request)) {
      return json({ ok: false, error: 'signature rejected' });
    }

    switch (request.op) {
      case 'upload': return json(upload(request));
      case 'fetch':  return json(fetch(request));
      case 'list':   return json(list(request));
      case 'mkdir':  return json(mkdir(request));
      case 'trash':  return json(trash(request));
      case 'convert': return json(convert(request));
      case 'send':   return json(send(request));
      case 'share':  return json(share(request));
      case 'unshare': return json(unshare(request));
      case 'count':  return json(count(request));
      case 'ping':   return json({ ok: true, version: VERSION });
      default:       return json({ ok: false, error: 'unknown op: ' + request.op });
    }
  } catch (error) {
    return json({ ok: false, error: String(error) });
  }
}

/**
 * HMAC-SHA256 over the timestamp and the operation, with a freshness window.
 *
 * The timestamp is part of the signed material, so an attacker cannot take a
 * valid request and change its clock. Comparison is constant-time-ish: Apps
 * Script has no timingSafeEqual, and over the public internet against a
 * 256-bit key the difference is not the weak point.
 */
function verify(request) {
  var key = PropertiesService.getScriptProperties().getProperty('SHARED_KEY');
  if (!key) throw new Error('SHARED_KEY is not set in Script Properties');

  var age = Math.abs((Date.now() / 1000) - Number(request.ts || 0));
  if (!request.ts || age > MAX_AGE_SECONDS) return false;

  // fileId is signed too: without it, a captured `fetch` or `trash` could be
  // pointed at a different file inside the freshness window.
  // backend/lib/drive.py builds the same string; change both or neither.
  var material = String(request.ts) + '.' + String(request.op) + '.' +
                 String(request.folderId || '') + '.' + String(request.name || '') + '.' +
                 String(request.fileId || '');
  // UTF-8 explicitly, as Python's str.encode() does. Without the charset the
  // signature of any name with a non-ASCII character (the em dash in "17 —
  // University High School [HS] — Irvine") never matched: "signature rejected".
  var computed = Utilities.computeHmacSha256Signature(material, key,
                                                      Utilities.Charset.UTF_8);

  var hex = computed.map(function (byte) {
    return ('0' + (byte & 0xFF).toString(16)).slice(-2);
  }).join('');

  var given = String(request.sig || '');
  if (given.length !== hex.length) return false;
  var mismatch = 0;
  for (var i = 0; i < hex.length; i++) {
    mismatch |= hex.charCodeAt(i) ^ given.charCodeAt(i);
  }
  return mismatch === 0;
}

/**
 * Send one email. The recipient travels in the signed `name` field and the
 * SHA-256 of subject + text + html in the signed `fileId` field, so a captured
 * request cannot be re-aimed at another address or made to say something
 * else. backend/lib/mail.py builds both; change both or neither.
 */
function send(request) {
  var subject = String(request.subject || '');
  var text = String(request.text || '');
  var html = String(request.html || '');
  var digest = Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,
                                       subject + '\n' + text + '\n' + html,
                                       Utilities.Charset.UTF_8);
  var hex = digest.map(function (byte) {
    return ('0' + (byte & 0xFF).toString(16)).slice(-2);
  }).join('');
  if (hex !== String(request.fileId || '')) {
    return { ok: false, error: 'message does not match its signature' };
  }
  var to = String(request.name || '');
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(to)) {
    return { ok: false, error: 'bad recipient' };
  }
  var options = { name: String(request.fromName || 'CAJCL State Convention') };
  if (html) options.htmlBody = html;
  // GmailApp accepts `from` only if it is one of getAliases(), and the
  // account's own address is not among them. So: an alias goes in `from`; the
  // account's own address needs no `from`; anything else is refused rather
  // than sent from the wrong address.
  var from = String(request.from || '').toLowerCase();
  if (from) {
    var aliases = GmailApp.getAliases().map(function (a) { return a.toLowerCase(); });
    if (aliases.indexOf(from) >= 0) {
      options.from = from;
    } else if (from !== String(Session.getEffectiveUser().getEmail()).toLowerCase()) {
      return { ok: false, error: 'Invalid argument: from (' + from + ' is not a ' +
               'Send mail as address of this account)' };
    }
  }
  GmailApp.sendEmail(to, subject, text, options);
  return { ok: true };
}

/** Write a file. Modal sends the bytes base64-encoded and names the folder. */
function upload(request) {
  var folder = DriveApp.getFolderById(request.folderId);
  var bytes = Utilities.base64Decode(request.contentBase64);
  var blob = Utilities.newBlob(bytes, request.mimeType || 'application/octet-stream',
                               request.name);
  var file = folder.createFile(blob);
  return { ok: true, fileId: file.getId(), name: file.getName(),
           size: file.getSize(), url: file.getUrl() };
}

/** Read a file back, so a judge can see an entry without being given access
 *  to the Drive folder -- whose chapter subfolders would say whose it is. */
function fetch(request) {
  var file = DriveApp.getFileById(request.fileId);
  return { ok: true, mimeType: file.getMimeType(),
           contentBase64: Utilities.base64Encode(file.getBlob().getBytes()) };
}

/**
 * List a folder, so Modal can cache the structure and file IDs in the database
 * and resolve them from there rather than crawling Drive on every request.
 */
function list(request) {
  var folder = DriveApp.getFolderById(request.folderId);
  var out = [];

  var folders = folder.getFolders();
  while (folders.hasNext()) {
    var sub = folders.next();
    out.push({ id: sub.getId(), name: sub.getName(), kind: 'folder' });
  }

  var files = folder.getFiles();
  while (files.hasNext()) {
    var file = files.next();
    out.push({ id: file.getId(), name: file.getName(), kind: 'file',
               size: file.getSize(), mimeType: file.getMimeType(),
               updated: file.getLastUpdated().toISOString() });
  }
  return { ok: true, entries: out };
}

/** Create a subfolder, or return the existing one. Idempotent on purpose:
 *  Modal calls this before every upload and must not accumulate duplicates. */
function mkdir(request) {
  var parent = DriveApp.getFolderById(request.folderId);
  var existing = parent.getFoldersByName(request.name);
  if (existing.hasNext()) {
    var found = existing.next();
    return { ok: true, folderId: found.getId(), created: false };
  }
  var made = parent.createFolder(request.name);
  return { ok: true, folderId: made.getId(), created: true };
}

/** Move a file to the trash. Never a permanent delete -- a mistake here is
 *  somebody's contest entry, and the trash is a thirty-day undo. */
function trash(request) {
  try {
    DriveApp.getFileById(request.fileId).setTrashed(true);
  } catch (notAFile) {
    // A chapter's forms folder, at the deletion or a demo reset.
    DriveApp.getFolderById(request.fileId).setTrashed(true);
  }
  return { ok: true, trashed: request.fileId };
}

/**
 * The Drive REST API as this account, for what DriveApp cannot do: share
 * without the notification email, and stop editors re-sharing. Needs only the
 * Drive scope already granted (no Advanced Service).
 */
function driveApi(method, path, payload) {
  var options = {
    method: method,
    muteHttpExceptions: true,
    headers: { Authorization: 'Bearer ' + ScriptApp.getOAuthToken() }
  };
  if (payload) {
    options.contentType = 'application/json';
    options.payload = JSON.stringify(payload);
  }
  return UrlFetchApp.fetch('https://www.googleapis.com/drive/v3/' + path, options);
}

/**
 * Make request.name (an email address, signed) an editor of request.folderId,
 * quietly. A refusal is an ANSWER, not a failure: { ok: true, shared: false,
 * error } so the site can say why ("no Google account for that address").
 */
function share(request) {
  var id = encodeURIComponent(request.folderId);
  var made = driveApi('post', 'files/' + id + '/permissions?sendNotificationEmail=false',
                      { role: 'writer', type: 'user', emailAddress: request.name });
  if (made.getResponseCode() >= 300) {
    return { ok: true, shared: false,
             error: googleError(made) || ('Drive answered ' + made.getResponseCode()) };
  }
  driveApi('patch', 'files/' + id, { writersCanShare: false });
  return { ok: true, shared: true };
}

/** Take request.name's access to request.folderId away. Not there = done. */
function unshare(request) {
  var id = encodeURIComponent(request.folderId);
  var listed = driveApi('get', 'files/' + id +
                        '/permissions?fields=permissions(id,emailAddress,role)');
  if (listed.getResponseCode() >= 300) {
    return { ok: false, error: googleError(listed) || 'could not read the sharing' };
  }
  var wanted = String(request.name || '').toLowerCase();
  var removed = 0;
  (JSON.parse(listed.getContentText()).permissions || []).forEach(function (p) {
    if (p.role !== 'owner' && String(p.emailAddress || '').toLowerCase() === wanted) {
      driveApi('delete', 'files/' + id + '/permissions/' + encodeURIComponent(p.id));
      removed += 1;
    }
  });
  return { ok: true, removed: removed };
}

/** Every subfolder of request.folderId with how many files are in it (and in
 *  its own subfolders, one level down), trash not counted. */
function count(request) {
  var root = DriveApp.getFolderById(request.folderId);
  var out = [];
  function filesIn(folder, depth) {
    var n = 0;
    var files = folder.searchFiles('trashed = false');
    while (files.hasNext()) { files.next(); n += 1; }
    if (depth > 0) {
      var subs = folder.getFolders();
      while (subs.hasNext()) n += filesIn(subs.next(), depth - 1);
    }
    return n;
  }
  var folders = root.getFolders();
  while (folders.hasNext()) {
    var sub = folders.next();
    if (sub.isTrashed()) continue;
    out.push({ id: sub.getId(), name: sub.getName(), files: filesIn(sub, 1) });
  }
  return { ok: true, folders: out };
}

/**
 * Turn a Google Doc into a cleaned HTML file that anyone with the link can read.
 *
 * request.fileId   the Doc (signed, so a captured request cannot be aimed at
 *                  another Doc)
 * request.folderId where the HTML file lives; request.name what it is called
 *
 * The SAME file is rewritten on every call, found by name, so the link Modal
 * stores stays valid forever. If anything fails the previous copy is untouched.
 * Cleaning is cleanDocHtml below; the site build cleans again regardless.
 */
function convert(request) {
  // Ask the Drive API about the Doc first, so a refusal comes back with
  // Google's own words (the status and message), not a guess. DriveApp throws
  // one vague error for "not shared", "wrong kind of link" and "needs a resource
  // key", which made all three look like the first.
  var token = 'Bearer ' + ScriptApp.getOAuthToken();
  var meta = UrlFetchApp.fetch(
    'https://www.googleapis.com/drive/v3/files/' + encodeURIComponent(request.fileId) +
      '?supportsAllDrives=true&fields=name,mimeType',
    { headers: { Authorization: token }, muteHttpExceptions: true });
  if (meta.getResponseCode() !== 200) {
    var why = googleError(meta);
    throw new Error('Google would not show this script that Doc (' +
                    meta.getResponseCode() + (why ? ': ' + why : '') + '). ' +
                    'It must be shared with ' + ownerAddress() +
                    ' (Viewer is enough), and the link must be to a Google Doc.');
  }
  if (JSON.parse(meta.getContentText()).mimeType !== 'application/vnd.google-apps.document') {
    throw new Error('That link is not a Google Doc (it is a ' +
                    JSON.parse(meta.getContentText()).mimeType + ').');
  }

  // The zipped export: the HTML plus an images/ folder, which is the only
  // reliable way to get a Doc's pictures (the plain export links to Google
  // servers, and those links are not ours to depend on).
  var response = UrlFetchApp.fetch(
    'https://www.googleapis.com/drive/v3/files/' + encodeURIComponent(request.fileId) +
      '/export?mimeType=' + encodeURIComponent('application/zip'),
    { headers: { Authorization: token }, muteHttpExceptions: true });
  if (response.getResponseCode() !== 200) {
    var reason = googleError(response);
    throw new Error('Google could not export the Doc (' + response.getResponseCode() +
                    (reason ? ': ' + reason : '') + ').');
  }
  var files = Utilities.unzip(response.getBlob().setContentType('application/zip'));
  var htmlBlob = null, pictures = {};
  files.forEach(function (blob) {
    var name = blob.getName();
    if (/\.html?$/i.test(name)) { if (!htmlBlob) htmlBlob = blob; }
    else pictures[name.replace(/^.*\//, '')] = blob;
  });
  if (!htmlBlob) throw new Error('Google\'s export of the Doc had no page in it.');

  var budget = { count: 0, bytes: 0 };
  var html = cleanDocHtml(htmlBlob.getDataAsString('UTF-8'), function (src) {
    var blob = pictures[String(src).replace(/^.*\//, '').split(/[?#]/)[0]];
    if (!blob) return '';
    var type = String(blob.getContentType() || '').toLowerCase();
    if (type === 'image/jpg') type = 'image/jpeg';
    if (type !== 'image/png' && type !== 'image/jpeg' && type !== 'image/gif') return '';
    var bytes = blob.getBytes();
    // The same ceilings the site build enforces (backend/lib/htmlclean.py);
    // a picture over them is left out here rather than failing the page.
    if (bytes.length > MAX_IMAGE_BYTES || budget.count >= MAX_IMAGES ||
        budget.bytes + bytes.length > MAX_IMAGE_TOTAL) return '';
    budget.count++;
    budget.bytes += bytes.length;
    return 'data:' + type + ';base64,' + Utilities.base64Encode(bytes);
  });

  var folder = DriveApp.getFolderById(request.folderId);
  var existing = folder.getFilesByName(request.name);
  var file;
  if (existing.hasNext()) {
    file = existing.next();
    file.setContent(html);
  } else {
    file = folder.createFile(request.name, html, MimeType.HTML);
  }
  file.setSharing(DriveApp.Access.ANYONE_WITH_LINK, DriveApp.Permission.VIEW);
  return { ok: true, fileId: file.getId(), name: file.getName(),
           url: 'https://drive.google.com/uc?export=download&id=' + file.getId() };
}

/**
 * Run this ONCE by hand from the editor (pick `authorize` in the function menu
 * and press Run) after adding a permission to appsscript.json, to get the
 * consent screen. Nothing else here is meant to be run from the editor: the
 * other functions need the request that only the web app supplies, and fail
 * with "Cannot read properties of undefined".
 */
function authorize() {
  DriveApp.getRootFolder();
  UrlFetchApp.fetch('https://www.googleapis.com/drive/v3/about?fields=user',
                    { headers: { Authorization: 'Bearer ' + ScriptApp.getOAuthToken() } });
  // Asks for the Gmail permission `send` needs, and lists the "Send mail as"
  // addresses this account may use: state@uhsjcl.org must be among them.
  Logger.log('Account: ' + Session.getEffectiveUser().getEmail() +
             '. Send-as aliases: ' + GmailApp.getAliases().join(', '));
  Logger.log('Authorised. Now redeploy: Deploy > Manage deployments > New version.');
}

/** The message inside a Google API error response, or ''. */
function googleError(response) {
  try {
    var body = JSON.parse(response.getContentText());
    return String((body.error && body.error.message) || '').substring(0, 200);
  } catch (error) {
    return '';
  }
}

/** The address to share a Doc with: the account whose Drive this is.
 *  Session.getEffectiveUser() would need the userinfo.email scope (and another
 *  re-authorisation); the owner of the root folder is the same account and
 *  needs nothing more than the Drive scope already granted. */
function ownerAddress() {
  try {
    var email = DriveApp.getRootFolder().getOwner().getEmail();
    if (email) return email;
  } catch (error) { /* fall through */ }
  return 'the Google account that owns this script';
}

/**
 * Reduce the HTML Google exports for a Doc to plain tags, with no styles.
 *
 * Google writes bold, italic and so on as CLASSES on <span>s, defined in a
 * <style> block, so deleting the styles would delete the emphasis. This reads
 * the style block first, turns those spans into <strong>/<em>/<u>/<sup>/<sub>,
 * and then drops every attribute except a link's href and a cell's
 * colspan/rowspan. Scripts go. Google's link redirects (google.com/url?q=...)
 * are unwrapped. A picture stays only if `resolveImage(src)` returns a
 * `data:image/...;base64,...` address for it (convert() supplies pictures from
 * the Doc's own export); with no resolver, pictures are dropped.
 *
 * It uses no Apps Script services, so it can be tried in any JavaScript
 * runtime. backend/lib/htmlclean.py is the same allowlist in Python; the site
 * build runs that one on every page, so this is the first pass, not the guard.
 */
function cleanDocHtml(source, resolveImage) {
  var KEEP = { p: 1, br: 1, hr: 1, ul: 1, ol: 1, li: 1, strong: 1, em: 1, u: 1,
               sub: 1, sup: 1, a: 1, table: 1, thead: 1, tbody: 1, tr: 1,
               th: 1, td: 1, blockquote: 1, code: 1, pre: 1, h2: 1, h3: 1, h4: 1 };
  var RENAME = { h1: 'h2', h2: 'h3', h3: 'h4', h4: 'h4', h5: 'h4', h6: 'h4',
                 b: 'strong', i: 'em' };

  var css = (source.match(/<style[^>]*>([\s\S]*?)<\/style>/i) || [0, ''])[1];
  var rules = {};
  css.replace(/\.([A-Za-z0-9_-]+)\s*\{([^}]*)\}/g, function (all, name, body) {
    rules[name] = (rules[name] || '') + ';' + body;
    return '';
  });
  function decorations(classAttr, inLink) {
    var open = '', close = '';
    var text = String(classAttr || '').split(/\s+/).map(function (c) { return rules[c] || ''; }).join(';');
    function wrap(tag) { open += '<' + tag + '>'; close = '</' + tag + '>' + close; }
    if (/font-weight\s*:\s*(700|bold)/i.test(text)) wrap('strong');
    if (/font-style\s*:\s*italic/i.test(text)) wrap('em');
    if (!inLink && /text-decoration\s*:[^;]*underline/i.test(text)) wrap('u');
    if (/vertical-align\s*:\s*super/i.test(text)) wrap('sup');
    if (/vertical-align\s*:\s*sub/i.test(text)) wrap('sub');
    return { open: open, close: close };
  }
  function attr(attrs, name) {
    var m = new RegExp('\\b' + name + '\\s*=\\s*(?:"([^"]*)"|\'([^\']*)\')', 'i').exec(attrs);
    return m ? (m[1] !== undefined ? m[1] : m[2]) : '';
  }
  function safeHref(raw) {
    var value = String(raw || '').replace(/&amp;/g, '&').trim();
    var wrapped = /^https?:\/\/(?:www\.)?google\.com\/url\?(.*)$/i.exec(value);
    if (wrapped) {
      var q = /(?:^|&)q=([^&]*)/.exec(wrapped[1]);
      try { value = q ? decodeURIComponent(q[1].replace(/\+/g, ' ')) : ''; } catch (e) { value = ''; }
    }
    if (!/^(https?:\/\/|mailto:|tel:|#.)/i.test(value)) return '';
    return value.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');
  }

  var body = (source.match(/<body[^>]*>([\s\S]*)<\/body>/i) || [0, source])[1];
  body = body.replace(/<!--[\s\S]*?-->/g, '')
             .replace(/<(script|style|head|iframe|object|embed|svg|form|noscript|template|title)\b[\s\S]*?<\/\1\s*>/gi, '');

  var out = [], stack = [], re = /<(\/?)([a-zA-Z][a-zA-Z0-9]*)([^>]*)>/g, last = 0, m;
  var linkDepth = 0;
  function closeTop() {
    var top = stack.pop();
    if (top.tag === 'a') linkDepth--;
    out.push(top.close);
  }
  while ((m = re.exec(body)) !== null) {
    out.push(body.substring(last, m.index));
    last = re.lastIndex;
    var closing = m[1] === '/', tag = m[2].toLowerCase(), attrs = m[3];
    tag = RENAME[tag] || tag;

    if (closing) {
      var at = -1;
      for (var i = stack.length - 1; i >= 0; i--) {
        if (stack[i].tag === tag || (tag === 'a' && stack[i].tag === 'a-dead')) { at = i; break; }
      }
      if (at >= 0) { while (stack.length > at) closeTop(); }
      continue;
    }
    if (tag === 'br' || tag === 'hr') { out.push('<' + tag + '>'); continue; }
    if (tag === 'img') {
      var uri = resolveImage ? String(resolveImage(attr(attrs, 'src')) || '') : '';
      if (/^data:image\/(png|jpeg|gif);base64,[A-Za-z0-9+\/]+=*$/.test(uri)) {
        var alt = attr(attrs, 'alt').replace(/\s+/g, ' ').trim().substring(0, 300);
        out.push('<img src="' + uri + '" alt="' + alt.replace(/"/g, '&quot;') + '">');
      }
      continue;
    }
    if (tag === 'span') {
      var d = decorations(attr(attrs, 'class'), linkDepth > 0);
      out.push(d.open);
      stack.push({ tag: 'span', close: d.close });
      continue;
    }
    if (tag === 'a') {
      var href = safeHref(attr(attrs, 'href'));
      if (!href) { stack.push({ tag: 'a-dead', close: '' }); continue; }
      out.push('<a href="' + href + '">');
      stack.push({ tag: 'a', close: '</a>' });
      linkDepth++;
      continue;
    }
    if (!KEEP[tag]) { stack.push({ tag: tag, close: '' }); continue; }
    var extra = '';
    if (tag === 'td' || tag === 'th') {
      ['colspan', 'rowspan'].forEach(function (name) {
        var v = parseInt(attr(attrs, name), 10);
        if (v > 1 && v <= 50) extra += ' ' + name + '="' + v + '"';
      });
    }
    out.push('<' + tag + extra + '>');
    stack.push({ tag: tag, close: '</' + tag + '>' });
  }
  out.push(body.substring(last));
  while (stack.length) closeTop();

  var html = out.join('');
  for (var pass = 0; pass < 3; pass++) {
    html = html.replace(/<(p|li|strong|em|u|sub|sup|a|blockquote|h[2-4])>(?:\s|<br>|&nbsp;)*<\/\1>/g, '');
  }
  return html.trim();
}

function json(payload) {
  return ContentService
    .createTextOutput(JSON.stringify(payload))
    .setMimeType(ContentService.MimeType.JSON);
}
