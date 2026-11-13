-- =====================================================================
-- CHẠY TRÊN DB MAIN (Supabase CRM FOR 100 PEOPLE / eqrfcbsiwqyplqrdstub)
-- 13/11/2026 – Cài RPC đổi số PO khách đã liên kết (V7, đã test trên staging)
-- Cách chạy: Supabase > SQL Editor > dán TOÀN BỘ file > Run.
--
-- BACKUP: file này KHÔNG sửa dữ liệu nào, chỉ TẠO 2 hàm mới
--   crm_po_fold_key(text), crm_rename_linked_customer_po(...)
-- (DB main hiện chưa có 2 hàm này -> không ghi đè gì).
-- Dữ liệu chỉ đổi khi anh bấm "Lưu số PO final" trong app; mỗi lần đổi là
-- 1 giao dịch (lỗi là hoàn tác hết) + ghi crm_po_change_log (PO cũ -> mới, người, giờ).
-- Bước 0 dưới đây chụp lại danh sách hàm/bảng trước khi cài (bảng backup nhỏ).
--
-- GỠ BỎ (nếu cần):
--   DROP FUNCTION public.crm_rename_linked_customer_po(text,text,text,text,boolean);
--   DROP FUNCTION public.crm_po_fold_key(text);
-- =====================================================================

-- Bước 0: backup mốc trước khi cài (chỉ đọc catalog, ghi vào 1 bảng backup)
CREATE TABLE IF NOT EXISTS public.bk_20261113_po_rename_v7_catalog AS
SELECT now() AS taken_at, p.proname, pg_get_function_identity_arguments(p.oid) AS args,
       md5(pg_get_functiondef(p.oid)) AS def_md5
FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
WHERE n.nspname='public' AND p.proname LIKE 'crm_rename%';
ALTER TABLE public.bk_20261113_po_rename_v7_catalog ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.bk_20261113_po_rename_v7_catalog FROM anon, authenticated;

-- Bước 1: cài V7 (nguyên văn sql/PO_RENAME_LINKED_CUSTOMER_ATOMIC_V7.sql)
-- V7: V6 plus destination-only collision protection and complete preflight.
-- Install this self-contained revision; V6 is retained only as the audited baseline.
-- Immutable quote snapshots stay unchanged; indexed quote_no follows the PO.
BEGIN;
CREATE OR REPLACE FUNCTION public.crm_po_fold_key(p_text text)
 RETURNS text
 LANGUAGE sql SECURITY INVOKER
 IMMUTABLE
 SET search_path TO 'pg_catalog'
AS $function$ SELECT regexp_replace(normalize(replace(lower(coalesce(p_text,'')),'đ','d'), NFD),'[^a-z0-9]','','g') $function$
;
REVOKE ALL ON FUNCTION public.crm_po_fold_key(text) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION public.crm_po_fold_key(text) TO service_role;
CREATE OR REPLACE FUNCTION public.crm_rename_linked_customer_po(p_customer text, p_old text, p_new text, p_actor text, p_dry_run boolean DEFAULT true)
 RETURNS jsonb
 LANGUAGE plpgsql SECURITY INVOKER
 SET search_path TO 'public', 'pg_temp'
AS $function$
DECLARE
 c text := upper(btrim(coalesce(p_customer,'')));
 o text := upper(btrim(coalesce(p_old,'')));
 n text := upper(btrim(coalesce(p_new,'')));
 display_new text := btrim(coalesce(p_new,''));
 k uuid;
 table_name text; customer_col text; po_col text;
 affected int; total_rows int := 0; source_rows int := 0;
 result jsonb := '{}'::jsonb;
 mappings jsonb := '[["db_customer_orders", "customer", "po_number"], ["crm_shared_history", "customer", "quote_no"], ["db_supplier_orders", "customer", "customer_po"], ["crm_purchases", "customer", "po_no"], ["crm_po_follow", "customer", "po_no"], ["crm_payments", "partner", "po_no"], ["crm_tracking", "partner", "po_no"], ["crm_documents", "customer", "po_no"], ["crm_po_files", "customer", "customer_po"], ["crm_supplier_payments", "customer", "customer_po"], ["crm_quote_outcomes", "customer", "po_no"], ["crm_company_expenses", "customer", "customer_po"], ["crm_customs_valuation_lines", "customer", "customer_po"], ["crm_paid_history", "customer", "po_no"], ["crm_payment_tracking", "customer", "po_no"], ["crm_po_tracking", "customer", "po_no"], ["crm_sales_history", "customer", "po_number"], ["crm_delivery_logs", "customer_name", "po_number"], ["crm_order_tracking", "partner", "po_no"], ["crm_orders", "partner_name", "po_number"], ["crm_po_list", "Customer", "PO_no"]]'::jsonb;
 candidates jsonb := '[["crm_bill_inbox", "po_no"], ["crm_customs_valuation_batches", "customer_po"], ["crm_project_costs", "ref_po"]]'::jsonb;
 item jsonb; discovered record;
 matched int; follow_row record; follow_n integer; follow_old_key text; follow_new_key text; matched_key boolean;
BEGIN
 IF p_dry_run IS NULL THEN RAISE EXCEPTION 'Thiếu chế độ xem trước/lưu'; END IF;
 IF c='' OR o='' OR n='' OR btrim(coalesce(p_actor,''))='' THEN
   RAISE EXCEPTION 'Thiếu khách, PO cũ/mới hoặc người thao tác'; END IF;
 IF o=n OR length(n)>100 OR length(c)>200 THEN
   RAISE EXCEPTION 'PO mới trùng PO cũ hoặc mã quá dài'; END IF;
 IF p_new ~ '[[:cntrl:]]' OR p_new<>btrim(p_new) THEN
   RAISE EXCEPTION 'PO mới có khoảng trắng thừa hoặc ký tự điều khiển'; END IF;
 -- A bounded, per-customer serialisation. Table locking prevents concurrent app writes
 -- from racing our before/after snapshot (fail fast rather than hang indefinitely).
 PERFORM set_config('lock_timeout','5000ms',true);
 PERFORM pg_advisory_xact_lock(hashtext('crm-po-rename:'||c));
 -- Unknown PO-like columns must be reviewed before any data change. This guard
 -- ensures newly added tables do not silently leave old references behind.
 FOR discovered IN
   SELECT a.table_name,a.column_name FROM information_schema.columns a
   WHERE a.table_schema='public' AND a.column_name IN
   ('po_no','po_number','customer_po','ref_po','PO_no')
   AND a.table_name NOT IN ('crm_po_aliases','crm_po_change_log','crm_po_registry','crm_progress_events')
   AND NOT EXISTS(SELECT 1 FROM jsonb_array_elements(mappings) z
          WHERE z->>0=a.table_name AND z->>2=a.column_name)
   AND NOT EXISTS(SELECT 1 FROM jsonb_array_elements(candidates) z
          WHERE z->>0=a.table_name AND z->>1=a.column_name)
   -- supplier PO is NOT a customer PO and must not be changed.
   AND NOT (a.table_name IN ('db_supplier_orders') AND a.column_name='po_number')
   AND NOT (a.table_name IN ('crm_purchases') AND a.column_name='po_unit_price_vnd')
 LOOP
    RAISE EXCEPTION 'Chưa phân loại tham chiếu PO: %.%',discovered.table_name,discovered.column_name;
 END LOOP;
 -- Acquire transaction-duration locks for every table that contains a mutable PO.
 -- Acquiring all in stable order prevents deadlocks across RPC calls.
 FOR table_name IN
 SELECT DISTINCT x FROM (
   SELECT z->>0 AS x FROM jsonb_array_elements(mappings) z
   UNION ALL SELECT z->>0 FROM jsonb_array_elements(candidates) z
   UNION ALL SELECT unnest(ARRAY['crm_po_registry','crm_po_aliases','crm_po_change_log',
       'crm_customs_decl','crm_projects','crm_po_archive','crm_quotations_log','crm_progress_events'])
 ) v ORDER BY x
 LOOP
   IF to_regclass(format('public.%I',table_name)) IS NULL THEN
       RAISE EXCEPTION 'Thiếu bảng bắt buộc: %', table_name; END IF;
   EXECUTE format('LOCK TABLE public.%I IN SHARE ROW EXCLUSIVE MODE',table_name);
 END LOOP;
 -- Forbid reusing historical aliases even across multiple generations of renames.
 IF EXISTS(SELECT 1 FROM public.crm_po_aliases WHERE customer_key=c AND alias_po=n)
 OR EXISTS(SELECT 1 FROM public.crm_po_registry WHERE customer_key=c AND current_po=n)
 THEN RAISE EXCEPTION 'PO mới đã tồn tại hoặc từng được sử dụng'; END IF;
 -- Track only customer-owned records; never rename supplier PO tracking accidentally.
 IF EXISTS(SELECT 1 FROM public.crm_tracking
   WHERE upper(btrim(coalesce(partner,'')))=c AND upper(btrim(coalesce(po_no,'')))=o
     AND upper(btrim(coalesce(order_type,''))) <> 'KH')
 OR EXISTS(SELECT 1 FROM public.crm_order_tracking
   WHERE upper(btrim(coalesce(partner,'')))=c AND upper(btrim(coalesce(po_no,'')))=o
     AND upper(btrim(coalesce(order_type,''))) <> 'KH')
 THEN RAISE EXCEPTION 'PO có tracking loại NCC hoặc chưa phân loại: chặn đổi'; END IF;
 -- Preserve the existing served-follow immutability contract. Preview must
 -- refuse the same operation that the delivery guard would reject at commit.
 IF EXISTS(SELECT 1 FROM public.crm_po_follow f
   WHERE upper(btrim(coalesce(f.customer,'')))=c AND upper(btrim(coalesce(f.po_no,'')))=o
    AND (lower(btrim(coalesce(f.status,''))) IN ('delivered','partial','partially_delivered')
      OR nullif(btrim(f.delivered_date),'') IS NOT NULL
      OR coalesce(nullif(to_jsonb(f)->>'delivered_qty','')::numeric,0)>0))
 THEN RAISE EXCEPTION 'PO đã giao/đã giao một phần: cần quy trình đổi mã được phê duyệt, không bỏ khóa bảo vệ'; END IF;
 -- Follow keys derive from PO+customer+date+item+duplicate index. They will
 -- be recomputed atomically below, using the original SHA1 and inferred n.
 -- crm_shared_history.config_data stores immutable quote snapshots (often cross-PO);
 -- keep its original JSON unchanged while updating only the indexed quote_no identity.
 -- Multi-value and embedded string fields cannot be rewritten without proving
 -- token boundaries; fail closed when they appear to mention old PO.
 IF EXISTS(SELECT 1 FROM public.crm_customs_decl
       WHERE position(o in upper(coalesce(customer_pos,'')))>0)
 OR EXISTS(SELECT 1 FROM public.crm_projects
       WHERE position(o in upper(coalesce(po_refs,'')))>0)
 OR EXISTS(SELECT 1 FROM public.crm_po_archive WHERE o=ANY(
       SELECT upper(btrim(v)) FROM unnest(coalesce(po_numbers,ARRAY[]::text[])) v))
 OR EXISTS(SELECT 1 FROM public.crm_quotations_log
       WHERE upper(btrim(coalesce(customer,'')))=c
         AND position(o in upper(coalesce(config_data::text,'')))>0)
 OR EXISTS(SELECT 1 FROM public.crm_progress_events
       WHERE upper(btrim(coalesce(partner,'')))=c
         AND upper(btrim(coalesce(po_no,'')))=o)
 THEN RAISE EXCEPTION 'PO xuất hiện trong chuỗi/tài liệu lịch sử chưa thể xác minh: chặn đổi'; END IF;
 -- Unowned references are ambiguous even if the PO text is identical.
 FOR item IN SELECT value FROM jsonb_array_elements(candidates)
 LOOP
    table_name:=item->>0; po_col:=item->>1;
    EXECUTE format('SELECT count(*) FROM public.%I WHERE upper(btrim(coalesce(%I::text,'''')))= $1',table_name,po_col)
       INTO matched USING o;
    IF matched>0 THEN
      RAISE EXCEPTION 'Có % dòng tham chiếu không rõ khách tại %.%: chặn đổi',matched,table_name,po_col;
    END IF;
 END LOOP;
 -- Exact old/customer matching only. Unowned rows with the old PO are never guessed.
 FOR item IN SELECT value FROM jsonb_array_elements(mappings)
 LOOP
   table_name:=item->>0; customer_col:=item->>1; po_col:=item->>2;
   EXECUTE format('SELECT count(*) FROM public.%I WHERE upper(btrim(coalesce(%I::text,'''')))= $1 AND upper(btrim(coalesce(%I::text,'''')))= $2',table_name,customer_col,po_col)
     INTO matched USING c,o;
   -- Check every destination, including tables with no old-number rows.
   -- New number under same customer already exists in any destination table.
     EXECUTE format('SELECT count(*) FROM public.%I WHERE upper(btrim(coalesce(%I::text,'''')))= $1 AND upper(btrim(coalesce(%I::text,'''')))= $2',table_name,customer_col,po_col)
       INTO affected USING c,n;
   IF affected>0 THEN RAISE EXCEPTION 'PO mới đã có dữ liệu tại %',table_name; END IF;
   -- Prevent silently leaving a customer PO embedded in comma-separated or
   -- free-form PO fields (e.g. a document referencing two customer POs).
   EXECUTE format('SELECT count(*) FROM public.%I WHERE upper(btrim(coalesce(%I::text,'''')))=$1 AND position($2 in upper(coalesce(%I::text,'''')))>0 AND upper(btrim(coalesce(%I::text,'''')))<>$2',
     table_name,customer_col,po_col,po_col) INTO affected USING c,o;
   IF affected>0 THEN
      RAISE EXCEPTION 'PO có tham chiếu nhiều mã/chuỗi tại %: cần đối soát',table_name;
   END IF;
   IF table_name='db_customer_orders' THEN source_rows:=matched; END IF;
   total_rows:=total_rows+matched;
   result:=result||jsonb_build_object(table_name,matched);
   -- Customerless records with matching old number also block; no silent orphan.
   EXECUTE format('SELECT count(*) FROM public.%I WHERE coalesce(btrim(%I::text),'''')='''' AND upper(btrim(coalesce(%I::text,'''')))= $1',table_name,customer_col,po_col)
      INTO affected USING o;
   IF affected>0 THEN RAISE EXCEPTION '% chứa PO cũ thiếu khách (% dòng)',table_name,affected; END IF;
 END LOOP;
 IF source_rows=0 THEN
    RAISE EXCEPTION 'Không có PO khách chính thức tại db_customer_orders'; END IF;
 IF EXISTS (SELECT 1 FROM public.crm_po_registry WHERE customer_key=c AND current_po=o) THEN
    SELECT po_uid INTO k FROM public.crm_po_registry WHERE customer_key=c AND current_po=o FOR UPDATE;
 ELSIF EXISTS (SELECT 1 FROM public.crm_po_aliases WHERE customer_key=c AND alias_po=o) THEN
    SELECT a.po_uid INTO k FROM public.crm_po_aliases a
       JOIN public.crm_po_registry r ON r.po_uid=a.po_uid
       WHERE a.customer_key=c AND a.alias_po=o AND r.current_po=o;
    IF k IS NULL THEN RAISE EXCEPTION 'PO cũ là mã lịch sử, không phải số hiện tại'; END IF;
 ELSE
    -- Prevent dupe/alias collision; create identity only during real commit.
    IF NOT p_dry_run THEN
      INSERT INTO public.crm_po_registry(customer_key,current_po,created_by)
        VALUES(c,o,p_actor) RETURNING po_uid INTO k;
      INSERT INTO public.crm_po_aliases(customer_key,alias_po,po_uid) VALUES(c,o,k);
    END IF;
 END IF;
 -- Recompute crm_po_follow.follow_key inside this same transaction, before changing po_no.
 -- Verify the old key against the exact original hash; never guess n or a row.
 FOR follow_row IN SELECT id,po_no,customer,po_date,item_code,item_name,follow_key
   FROM public.crm_po_follow WHERE upper(btrim(coalesce(customer,'')))=c
       AND upper(btrim(coalesce(po_no,'')))=o FOR UPDATE
 LOOP
   IF coalesce(follow_row.follow_key,'')='' THEN CONTINUE; END IF;
   matched_key:=false;
   FOR follow_n IN 0..1000 LOOP
      follow_old_key:=left(encode(extensions.digest(convert_to(
          public.crm_po_fold_key(follow_row.po_no)||'|'||
          public.crm_po_fold_key(follow_row.customer)||'|'||
          coalesce(follow_row.po_date,'')||'|'||
          public.crm_po_fold_key(follow_row.item_code)||'|'||
          public.crm_po_fold_key(follow_row.item_name)||'|'||follow_n::text,
          'UTF8'),'sha1'),'hex'),20);
      IF follow_old_key=follow_row.follow_key THEN
         follow_new_key:=left(encode(extensions.digest(convert_to(
          public.crm_po_fold_key(display_new)||'|'||
          public.crm_po_fold_key(follow_row.customer)||'|'||
          coalesce(follow_row.po_date,'')||'|'||
          public.crm_po_fold_key(follow_row.item_code)||'|'||
          public.crm_po_fold_key(follow_row.item_name)||'|'||follow_n::text,
          'UTF8'),'sha1'),'hex'),20);
         IF NOT p_dry_run THEN
           UPDATE public.crm_po_follow SET follow_key=follow_new_key WHERE id=follow_row.id;
         END IF;
         matched_key:=true;
         EXIT;
      END IF;
   END LOOP;
   IF NOT matched_key THEN
     RAISE EXCEPTION 'Không tái tạo được follow_key của dòng %: không đổi PO',follow_row.id;
   END IF;
 END LOOP;
 IF p_dry_run THEN
   RETURN jsonb_build_object('dry_run',true,'customer',c,'old',o,'new',display_new,
     'rows',total_rows,'source_lines',source_rows,'tables',result,'po_uid',k);
 END IF;
 -- Database function call is one transaction. Exception from any UPDATE, UNIQUE,
 -- change log, or postcondition aborts all changes (nothing partially persists).
 FOR item IN SELECT value FROM jsonb_array_elements(mappings)
 LOOP
   table_name:=item->>0; customer_col:=item->>1; po_col:=item->>2;
   EXECUTE format('UPDATE public.%I SET %I=$1 WHERE upper(btrim(coalesce(%I::text,'''')))= $2 AND upper(btrim(coalesce(%I::text,'''')))= $3',table_name,po_col,customer_col,po_col)
       USING display_new,c,o;
   GET DIAGNOSTICS affected=ROW_COUNT;
   IF affected<>(result->>table_name)::int THEN
     RAISE EXCEPTION 'Số dòng thay đổi trong lúc cập nhật %',table_name; END IF;
 END LOOP;
 UPDATE public.crm_po_registry SET current_po=n WHERE po_uid=k;
 IF NOT FOUND THEN RAISE EXCEPTION 'Không thể cập nhật mã PO registry'; END IF;
 INSERT INTO public.crm_po_aliases(customer_key,alias_po,po_uid) VALUES(c,n,k);
 INSERT INTO public.crm_po_change_log(po_uid,customer_key,old_po,new_po,stock_items_count,actor)
 VALUES(k,c,p_old,display_new,coalesce((result->>'crm_purchases')::int,0),p_actor);
 -- Recheck old refs and new refs inside same transaction.
 FOR item IN SELECT value FROM jsonb_array_elements(mappings)
 LOOP
  table_name:=item->>0; customer_col:=item->>1; po_col:=item->>2;
  EXECUTE format('SELECT count(*) FROM public.%I WHERE upper(btrim(coalesce(%I::text,'''')))= $1 AND upper(btrim(coalesce(%I::text,'''')))= $2',table_name,customer_col,po_col)
   INTO matched USING c,o;
  IF matched<>0 THEN RAISE EXCEPTION 'Còn tham chiếu cũ tại %',table_name; END IF;
 END LOOP;
 RETURN jsonb_build_object('dry_run',false,'customer',c,'old',o,'new',display_new,
       'rows',total_rows,'source_lines',source_rows,'tables',result,'po_uid',k);
END;
$function$
;
REVOKE ALL ON FUNCTION public.crm_rename_linked_customer_po(text,text,text,text,boolean) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION public.crm_rename_linked_customer_po(text,text,text,text,boolean) TO service_role;
NOTIFY pgrst, 'reload schema';
COMMIT;

-- Bước 2: kiểm tra sau khi cài (CHỈ XEM TRƯỚC, p_dry_run = true, không đổi dữ liệu)
-- Kỳ vọng: 2 hàm có, anon/authenticated = false, service_role = true.
SELECT p.proname,
       has_function_privilege('anon', p.oid, 'EXECUTE') AS anon,
       has_function_privilege('authenticated', p.oid, 'EXECUTE') AS authenticated,
       has_function_privilege('service_role', p.oid, 'EXECUTE') AS service_role
FROM pg_proc p WHERE p.proname IN ('crm_rename_linked_customer_po','crm_po_fold_key');
-- Xem trước ca thật anh báo lỗi (KHÔNG đổi gì; trả về số dòng sẽ đổi ở từng bảng):
SELECT public.crm_rename_linked_customer_po('4P HP','PO 2611-59 Apollo','PO 2611-59 Apollo XEMTRUOC','kiem_tra', true);
