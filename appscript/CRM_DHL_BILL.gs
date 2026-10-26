// APL CRM – tự đọc email DHL "THONG BAO HANG VE" -> bảng crm_bill_inbox (Supabase). App tự khớp số PO NCC + AWB.
// Cài: script.google.com (đăng nhập Gmail nhận email DHL) > dán file này > Project Settings > Script properties:
//   SUPABASE_URL = https://xxxx.supabase.co     SUPABASE_KEY = (key giống secrets [supabase] key của app)
// Chạy quetDHL 1 lần để cấp quyền, rồi chạy caiLich 1 lần (quét mỗi 15 phút).
// Email đang về Outlook? Tạo rule: người gửi chứa "dhl.com" -> Forward sang Gmail này.
const QUERY = 'subject:"HANG VE" AWB -label:CRM_BILL newer_than:30d';

function quetDHL() {
  const p = PropertiesService.getScriptProperties(), url = p.getProperty('SUPABASE_URL'), key = p.getProperty('SUPABASE_KEY');
  const label = GmailApp.getUserLabelByName('CRM_BILL') || GmailApp.createLabel('CRM_BILL');
  GmailApp.search(QUERY, 0, 30).forEach(function (th) {
    let ok = true;
    th.getMessages().forEach(function (m) {
      const subj = m.getSubject(), awb = (subj.match(/AWB#?\s*:?\s*(\d{10})/i) || [])[1] || '';
      if (!awb) return;
      const files = m.getAttachments().filter(function (a) {       // chỉ lấy invoice (bỏ file AWB / thông báo .doc), mỗi file ≤ 3MB
        const n = a.getName().toUpperCase();
        return /INV|INVOICE|PL|PACK/.test(n) && !/AWB/.test(n) && /\.(PDF|JPG|JPEG|PNG)$/.test(n) && a.getSize() < 3e6;
      }).map(function (a) { return { name: a.getName(), b64: Utilities.base64Encode(a.getBytes()) }; });
      const row = { msg_id: m.getId(), received_at: m.getDate().toISOString(), subject: subj, sender: (subj.match(/Ng\S*i g\S*i\s*:\s*(.+)$/i) || [])[1] || '',
                    body: m.getPlainBody().slice(0, 4000), files: JSON.stringify(files), awb: awb, carrier: 'DHL', status: 'new' };
      const r = UrlFetchApp.fetch(url + '/rest/v1/crm_bill_inbox?on_conflict=msg_id', {
        method: 'post', contentType: 'application/json', muteHttpExceptions: true, payload: JSON.stringify(row),
        headers: { apikey: key, Authorization: 'Bearer ' + key, Prefer: 'resolution=ignore-duplicates' } });
      if (r.getResponseCode() >= 300) { ok = false; console.log(r.getContentText()); }
    });
    if (ok) th.addLabel(label);   // lỗi -> không gắn nhãn, lần sau quét lại
  });
}

function caiLich() {
  ScriptApp.getProjectTriggers().forEach(function (t) { if (t.getHandlerFunction() === 'quetDHL') ScriptApp.deleteTrigger(t); });
  ScriptApp.newTrigger('quetDHL').timeBased().everyMinutes(15).create();
}
