-- 23/12/2026 anh Alex: đơn tạm phải đổi được cả số PO khách lẫn số PO NCC.
-- 1) Sửa hàm đổi số PO khách (V8): từ khi có bảng trả hàng / phiếu thu / chốt chi phí, mọi lần đổi đều bị chặn
--    ("Chưa phân loại tham chiếu PO: crm_returns…"). Nay phân loại đủ, và đổi được ô ghi nhiều PO.
-- 2) Thêm hàm đổi số PO NCC trong 1 giao dịch: đúng hết hoặc không ghi gì; số cũ lưu ở crm_supplier_po_change_log.
-- Chạy lại nhiều lần được. Không xoá, không sửa dữ liệu đang có.
BEGIN;
-- Ô nhiều PO, ngăn bằng ; hoặc ,
CREATE OR REPLACE FUNCTION public.crm_po_in_list(p_text text, p_po text) RETURNS boolean
 LANGUAGE sql IMMUTABLE SECURITY INVOKER SET search_path TO 'pg_catalog'
AS $function$ SELECT EXISTS(SELECT 1 FROM regexp_split_to_table(coalesce(p_text,''),'[;,]') x WHERE upper(btrim(x))=upper(btrim(p_po))) $function$;
CREATE OR REPLACE FUNCTION public.crm_po_replace_in_list(p_text text, p_old text, p_new text) RETURNS text
 LANGUAGE sql IMMUTABLE SECURITY INVOKER SET search_path TO 'pg_catalog'
AS $function$
 SELECT string_agg(CASE WHEN upper(btrim(m[1]))=upper(btrim(p_old)) THEN substring(m[1] from '^\s*')||p_new||substring(m[1] from '\s*$') ELSE m[1] END||m[2],'' ORDER BY i)
 FROM regexp_matches(coalesce(p_text,''),'([^;,]*)([;,]|$)','g') WITH ORDINALITY t(m,i) $function$;

-- Sổ chi phí công ty không cho sửa chi tiết; ngoại lệ hẹp: đúng giao dịch đổi số PO, chỉ cột customer_po. Vẫn ghi nhật ký trước/sau.
CREATE OR REPLACE FUNCTION public.crm_log_company_expense()
 RETURNS trigger LANGUAGE plpgsql SET search_path TO ''
AS $function$
declare skip text[] := array['scope','amount','category'];
begin
 if current_setting('crm.po_rename',true)='on' then skip := skip||array['customer_po']; end if;
 if TG_OP = 'UPDATE' and (to_jsonb(new) - skip) is distinct from (to_jsonb(old) - skip) then
   raise exception 'Expense details are immutable';
 end if;
 insert into public.crm_company_expense_audit(expense_id,actor,before_data,after_data)
 values(new.id,coalesce(nullif(current_setting('app.expense_actor',true),''),new.created_by),
 case when TG_OP='UPDATE' then to_jsonb(old)-'bill_image' else null end,to_jsonb(new)-'bill_image');
 return new;
end $function$;

CREATE OR REPLACE FUNCTION public.crm_rename_linked_customer_po_v8(p_customer text, p_old text, p_new text, p_actor text, p_dry_run boolean, p_approved_reason text)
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
 mappings jsonb := '[["crm_company_expenses", "customer", "customer_po"], ["db_customer_orders", "customer", "po_number"], ["crm_shared_history", "customer", "quote_no"], ["db_supplier_orders", "customer", "customer_po"], ["crm_purchases", "customer", "po_no"], ["crm_po_follow", "customer", "po_no"], ["crm_payments", "partner", "po_no"], ["crm_tracking", "partner", "po_no"], ["crm_po_files", "customer", "customer_po"], ["crm_supplier_payments", "customer", "customer_po"], ["crm_returns", "customer", "customer_po"], ["crm_receipts", "partner", "po_no"], ["crm_customs_valuation_lines", "customer", "customer_po"], ["crm_paid_history", "customer", "po_no"], ["crm_payment_tracking", "customer", "po_no"], ["crm_po_tracking", "customer", "po_no"], ["crm_sales_history", "customer", "po_number"], ["crm_delivery_logs", "customer_name", "po_number"], ["crm_order_tracking", "partner", "po_no"], ["crm_orders", "partner_name", "po_number"], ["crm_po_list", "Customer", "PO_no"]]'::jsonb;
 candidates jsonb := '[["crm_bill_inbox", "po_no"], ["crm_customs_valuation_batches", "customer_po"], ["crm_project_costs", "ref_po"]]'::jsonb;
 -- Ô ghi được nhiều PO ("PO-1; PO-2"): chỉ thay đúng số PO đó, số khác trong ô giữ nguyên. '' = bảng không có cột khách.
 lists jsonb := '[["crm_quote_outcomes", "customer", "po_no"], ["crm_documents", "customer", "po_no"], ["crm_customs_decl", "", "customer_pos"], ["crm_projects", "", "po_refs"]]'::jsonb;
 item jsonb; discovered record; who text;
 served boolean := false; reason text := btrim(coalesce(p_approved_reason,''));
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
   AND NOT EXISTS(SELECT 1 FROM jsonb_array_elements(lists) z
          WHERE z->>0=a.table_name AND z->>2=a.column_name)
   -- Trả hàng: po_no xử lý riêng theo loại; chi phí đã chốt tháng: kiểm riêng, không sửa số đã chốt.
   AND NOT (a.table_name='crm_returns' AND a.column_name='po_no')
   AND a.table_name NOT IN ('crm_cost_recognition','crm_cost_adjustments','crm_supplier_po_change_log')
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
   UNION ALL SELECT z->>0 FROM jsonb_array_elements(lists) z
   UNION ALL SELECT unnest(ARRAY['crm_po_registry','crm_po_aliases','crm_po_change_log',
       'crm_po_archive','crm_quotations_log','crm_cost_recognition','crm_cost_adjustments'])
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
 THEN
   served := true;
   IF reason = '' THEN
     IF NOT p_dry_run THEN
       RAISE EXCEPTION 'PO đã giao/đã giao một phần: cần Giám đốc nhập lý do duyệt để đổi số PO'; END IF;
   ELSE
     IF length(reason) < 10 THEN RAISE EXCEPTION 'Lý do duyệt quá ngắn (tối thiểu 10 ký tự)'; END IF;
     IF NOT EXISTS(SELECT 1 FROM public.crm_users u WHERE u.username=btrim(p_actor)
          AND u.role='Giám đốc' AND upper(coalesce(u.active,'Y'))<>'N') THEN
       RAISE EXCEPTION 'Chỉ Giám đốc được duyệt đổi số PO đã giao'; END IF;
   END IF;
 END IF;
 IF NOT served AND reason <> '' THEN RAISE EXCEPTION 'PO chưa giao: không dùng lý do duyệt PO đã giao'; END IF;
 -- Cho trigger bảo vệ dòng đã giao (nếu có) chỉ chấp nhận đổi po_no/follow_key trong giao dịch này.
 IF served AND NOT p_dry_run THEN PERFORM set_config('crm.po_rename_override','served',true); END IF;
 -- Follow keys derive from PO+customer+date+item+duplicate index. They will
 -- be recomputed atomically below, using the original SHA1 and inferred n.
 -- crm_shared_history.config_data stores immutable quote snapshots (often cross-PO);
 -- keep its original JSON unchanged while updating only the indexed quote_no identity.
 -- Multi-value and embedded string fields cannot be rewritten without proving
 -- token boundaries; fail closed when they appear to mention old PO.
 -- crm_progress_events là nhật ký thao tác, nối theo id đơn: giữ nguyên số cũ, không chặn.
 IF EXISTS(SELECT 1 FROM public.crm_po_archive WHERE o=ANY(
       SELECT upper(btrim(v)) FROM unnest(coalesce(po_numbers,ARRAY[]::text[])) v))
 OR EXISTS(SELECT 1 FROM public.crm_quotations_log
       WHERE upper(btrim(coalesce(customer,'')))=c
         AND position(o in upper(coalesce(config_data::text,'')))>0)
 THEN RAISE EXCEPTION 'PO xuất hiện trong chuỗi/tài liệu lịch sử chưa thể xác minh: chặn đổi'; END IF;
 IF EXISTS(SELECT 1 FROM public.crm_cost_recognition WHERE NOT voided AND upper(btrim(customer))=c AND upper(btrim(customer_po))=o)
 OR EXISTS(SELECT 1 FROM public.crm_cost_adjustments WHERE NOT voided AND upper(btrim(customer))=c AND upper(btrim(customer_po))=o)
 THEN RAISE EXCEPTION 'PO đã chốt chi phí tháng: Giám đốc mở khoá chi phí của PO này trước khi đổi số'; END IF;
 FOR item IN SELECT value FROM jsonb_array_elements(lists)
 LOOP
   table_name:=item->>0; customer_col:=item->>1; po_col:=item->>2;
   who := CASE WHEN customer_col='' THEN 'true' ELSE format('upper(btrim(coalesce(%I::text,'''')))=%L',customer_col,c) END;
   EXECUTE format('SELECT count(*) FROM public.%I WHERE %s AND public.crm_po_in_list(%I::text,$1)',table_name,who,po_col) INTO matched USING o;
   IF matched>0 AND customer_col='' AND EXISTS(SELECT 1 FROM public.db_customer_orders
        WHERE upper(btrim(coalesce(po_number,'')))=o AND upper(btrim(coalesce(customer,'')))<>c) THEN
     RAISE EXCEPTION '% ghi số PO này nhưng nhiều khách cùng dùng số đó: cần đối soát',table_name; END IF;
   EXECUTE format('SELECT count(*) FROM public.%I WHERE %s AND public.crm_po_in_list(%I::text,$1)',table_name,who,po_col) INTO affected USING n;
   IF affected>0 AND customer_col<>'' THEN RAISE EXCEPTION 'PO mới đã có dữ liệu tại %',table_name; END IF;
   -- Số cũ nằm lẫn trong chữ khác thì dừng; riêng số PO NCC (có thể chứa số PO khách) là số của NCC, giữ nguyên.
   EXECUTE format('SELECT count(*) FROM public.%I r, regexp_split_to_table(coalesce(r.%I::text,''''),''[;,]'') x WHERE %s AND position($1 in upper(x))>0 AND upper(btrim(x))<>$1
       AND NOT EXISTS(SELECT 1 FROM public.db_supplier_orders s WHERE upper(btrim(s.po_number))=upper(btrim(x)))',table_name,po_col,who)
     INTO affected USING o;
   IF affected>0 THEN RAISE EXCEPTION 'PO xuất hiện trong chuỗi chưa thể xác minh tại %: cần đối soát',table_name; END IF;
   IF customer_col<>'' THEN
     EXECUTE format('SELECT count(*) FROM public.%I WHERE coalesce(btrim(%I::text),'''')='''' AND public.crm_po_in_list(%I::text,$1)',table_name,customer_col,po_col)
       INTO affected USING o;
     IF affected>0 THEN RAISE EXCEPTION '% chứa PO cũ thiếu khách (% dòng)',table_name,affected; END IF;
   END IF;
   total_rows:=total_rows+matched;
   result:=result||jsonb_build_object(table_name,matched);
 END LOOP;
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
     'rows',total_rows,'source_lines',source_rows,'tables',result,'po_uid',k,'served',served);
 END IF;
 PERFORM set_config('crm.po_rename','on',true);   -- sổ chi phí: chỉ cho đổi số PO trong giao dịch này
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
 FOR item IN SELECT value FROM jsonb_array_elements(lists)
 LOOP
   table_name:=item->>0; customer_col:=item->>1; po_col:=item->>2;
   who := CASE WHEN customer_col='' THEN 'true' ELSE format('upper(btrim(coalesce(%I::text,'''')))=%L',customer_col,c) END;
   EXECUTE format('UPDATE public.%I SET %I=public.crm_po_replace_in_list(%I::text,$1,$2) WHERE %s AND public.crm_po_in_list(%I::text,$1)',table_name,po_col,po_col,who,po_col)
     USING o,display_new;
   GET DIAGNOSTICS affected=ROW_COUNT;
   IF affected<>(result->>table_name)::int THEN
     RAISE EXCEPTION 'Số dòng thay đổi trong lúc cập nhật %',table_name; END IF;
 END LOOP;
 UPDATE public.crm_returns SET po_no=display_new
   WHERE kind='sale' AND upper(btrim(coalesce(customer,'')))=c AND upper(btrim(coalesce(po_no,'')))=o;
 PERFORM set_config('crm.po_rename','',true);
 UPDATE public.crm_po_registry SET current_po=n WHERE po_uid=k;
 IF NOT FOUND THEN RAISE EXCEPTION 'Không thể cập nhật mã PO registry'; END IF;
 INSERT INTO public.crm_po_aliases(customer_key,alias_po,po_uid) VALUES(c,n,k);
 INSERT INTO public.crm_po_change_log(po_uid,customer_key,old_po,new_po,stock_items_count,actor,reason,served)
 VALUES(k,c,p_old,display_new,coalesce((result->>'crm_purchases')::int,0),p_actor,nullif(reason,''),served);
 -- Recheck old refs and new refs inside same transaction.
 FOR item IN SELECT value FROM jsonb_array_elements(mappings)
 LOOP
  table_name:=item->>0; customer_col:=item->>1; po_col:=item->>2;
  EXECUTE format('SELECT count(*) FROM public.%I WHERE upper(btrim(coalesce(%I::text,'''')))= $1 AND upper(btrim(coalesce(%I::text,'''')))= $2',table_name,customer_col,po_col)
   INTO matched USING c,o;
  IF matched<>0 THEN RAISE EXCEPTION 'Còn tham chiếu cũ tại %',table_name; END IF;
 END LOOP;
 RETURN jsonb_build_object('dry_run',false,'customer',c,'old',o,'new',display_new,
       'rows',total_rows,'source_lines',source_rows,'tables',result,'po_uid',k,'served',served);
END;
$function$;

CREATE TABLE IF NOT EXISTS public.crm_supplier_po_change_log(
 id bigint GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
 supplier text NOT NULL, customer text NOT NULL DEFAULT '', customer_po text NOT NULL DEFAULT '',
 old_po text NOT NULL, new_po text NOT NULL, rows jsonb NOT NULL DEFAULT '{}'::jsonb,
 actor text NOT NULL, reason text, changed_at timestamptz NOT NULL DEFAULT now());
CREATE INDEX IF NOT EXISTS crm_supplier_po_change_log_old_idx ON public.crm_supplier_po_change_log (upper(old_po));
ALTER TABLE public.crm_supplier_po_change_log ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.crm_supplier_po_change_log FROM PUBLIC,anon,authenticated;
GRANT SELECT,INSERT ON public.crm_supplier_po_change_log TO service_role;

CREATE OR REPLACE FUNCTION public.crm_rename_supplier_po_v1(p_old text, p_new text, p_actor text, p_dry_run boolean, p_approved_reason text DEFAULT NULL)
 RETURNS jsonb LANGUAGE plpgsql SECURITY INVOKER SET search_path TO 'public', 'pg_temp'
AS $function$
DECLARE
 o text := upper(btrim(coalesce(p_old,''))); n text := upper(btrim(coalesce(p_new,''))); display_new text := btrim(coalesce(p_new,''));
 reason text := btrim(coalesce(p_approved_reason,'')); sup text; cus text; cpo text;
 -- (bảng, cột số PO, điều kiện). $1 = nhà cung cấp
 maps jsonb := '[["db_supplier_orders","po_number","true"],["crm_tracking","po_no","order_type=''NCC''"],["crm_order_tracking","po_no","upper(btrim(coalesce(order_type,'''')))=''NCC''"],
   ["crm_supplier_payments","supplier_po","true"],["crm_po_files","supplier_po","true"],["crm_customs_lines","supplier_po","true"],
   ["crm_customs_valuation_batches","supplier_po","true"],["crm_customs_valuation_lines","supplier_po","true"],
   ["crm_returns","po_no","kind=''purchase''"],["crm_payments","po_no","upper(btrim(coalesce(partner,'''')))=$1"]]';
 lists jsonb := '[["crm_customs_decl","supplier_pos"],["crm_documents","po_no"],["crm_bill_inbox","po_no"]]';
 item jsonb; t text; col text; cond text; cnt int; total int := 0; result jsonb := '{}'; served boolean;
BEGIN
 IF p_dry_run IS NULL OR o='' OR n='' OR btrim(coalesce(p_actor,''))='' THEN RAISE EXCEPTION 'Thiếu số PO NCC cũ/mới hoặc người thao tác'; END IF;
 IF o=n OR length(n)>100 THEN RAISE EXCEPTION 'Số PO NCC mới trùng số cũ hoặc quá dài'; END IF;
 IF p_new ~ '[[:cntrl:];,]' OR p_new<>btrim(p_new) THEN RAISE EXCEPTION 'Số PO NCC mới có khoảng trắng thừa, dấu phẩy, chấm phẩy hoặc ký tự điều khiển'; END IF;
 PERFORM set_config('lock_timeout','5000ms',true);
 PERFORM pg_advisory_xact_lock(hashtext('crm-supplier-po-rename'));
 -- Bảng mới có cột số PO NCC mà chưa khai báo ở đây thì dừng, không để sót liên kết.
 SELECT string_agg(a.table_name||'.'||a.column_name,', ') INTO t FROM information_schema.columns a JOIN information_schema.tables b USING(table_schema,table_name)
  WHERE a.table_schema='public' AND b.table_type='BASE TABLE' AND a.column_name IN ('supplier_po','supplier_pos')
  AND NOT EXISTS(SELECT 1 FROM jsonb_array_elements(maps||lists) z WHERE z->>0=a.table_name AND z->>1=a.column_name);
 IF t IS NOT NULL THEN RAISE EXCEPTION 'Chưa phân loại tham chiếu PO NCC: %',t; END IF;
 FOR t IN SELECT DISTINCT z->>0 FROM jsonb_array_elements(maps||lists) z ORDER BY 1 LOOP
   EXECUTE format('LOCK TABLE public.%I IN SHARE ROW EXCLUSIVE MODE',t); END LOOP;
 SELECT count(DISTINCT upper(btrim(coalesce(supplier,'')))), max(upper(btrim(coalesce(supplier,'')))),
        string_agg(DISTINCT btrim(coalesce(customer,'')),', '), string_agg(DISTINCT btrim(coalesce(customer_po,'')),', ')
   INTO cnt,sup,cus,cpo FROM public.db_supplier_orders WHERE upper(btrim(coalesce(po_number,'')))=o;
 IF cnt=0 THEN RAISE EXCEPTION 'Không có PO NCC số %',p_old; END IF;
 IF cnt>1 OR sup='' THEN RAISE EXCEPTION 'Số PO này thuộc nhiều nhà cung cấp hoặc thiếu nhà cung cấp: cần đối soát'; END IF;
 IF EXISTS(SELECT 1 FROM public.db_customer_orders WHERE upper(btrim(coalesce(po_number,''))) IN (o,n)) THEN
   RAISE EXCEPTION 'Số PO NCC trùng số PO khách: cần đối soát, chưa đổi'; END IF;
 IF EXISTS(SELECT 1 FROM public.crm_tracking WHERE order_type='NCC' AND upper(btrim(coalesce(po_no,'')))=o AND upper(btrim(coalesce(partner,'')))<>sup)
 OR EXISTS(SELECT 1 FROM public.crm_supplier_payments WHERE upper(btrim(coalesce(supplier_po,'')))=o AND upper(btrim(coalesce(supplier,'')))<>sup) THEN
   RAISE EXCEPTION 'Tracking hoặc lịch trả của số PO này ghi nhà cung cấp khác: cần đối soát'; END IF;
 IF EXISTS(SELECT 1 FROM public.crm_supplier_po_change_log WHERE upper(old_po)=n OR upper(new_po)=n) THEN
   RAISE EXCEPTION 'Số PO NCC mới đã tồn tại hoặc từng được sử dụng'; END IF;
 served := EXISTS(SELECT 1 FROM public.db_supplier_orders WHERE upper(btrim(coalesce(po_number,'')))=o AND coalesce(qty_received,0)>0)
  OR EXISTS(SELECT 1 FROM public.crm_tracking WHERE order_type='NCC' AND upper(btrim(coalesce(po_no,'')))=o AND (received_on IS NOT NULL OR status IN ('Arrived','Delivered')))
  OR EXISTS(SELECT 1 FROM public.crm_supplier_payments WHERE upper(btrim(coalesce(supplier_po,'')))=o AND (coalesce(amount_vnd_paid,0)>0 OR nullif(btrim(paid_date),'') IS NOT NULL));
 IF served AND (reason<>'' OR NOT p_dry_run) THEN
   IF length(reason)<10 THEN RAISE EXCEPTION 'PO NCC đã nhận hàng hoặc đã trả tiền: cần Giám đốc nhập lý do duyệt (tối thiểu 10 ký tự)'; END IF;
   IF NOT EXISTS(SELECT 1 FROM public.crm_users u WHERE u.username=btrim(p_actor) AND u.role='Giám đốc' AND upper(coalesce(u.active,'Y'))<>'N') THEN
     RAISE EXCEPTION 'Chỉ Giám đốc được đổi số PO NCC đã nhận hàng hoặc đã trả tiền'; END IF;
 END IF;
 FOR item IN SELECT value FROM jsonb_array_elements(maps) LOOP
   t:=item->>0; col:=item->>1; cond:=item->>2;
   EXECUTE format('SELECT count(*) FROM public.%I WHERE $1::text IS NOT NULL AND upper(btrim(coalesce(%I,'''')))=$2',t,col) INTO cnt USING sup,n;
   IF cnt>0 THEN RAISE EXCEPTION 'Số PO NCC mới đã có dữ liệu tại %',t; END IF;
   EXECUTE format('SELECT count(*) FROM public.%I WHERE $1::text IS NOT NULL AND (%s) AND upper(btrim(coalesce(%I,'''')))=$2',t,cond,col) INTO cnt USING sup,o;
   total:=total+cnt; result:=result||jsonb_build_object(t,cnt);
 END LOOP;
 FOR item IN SELECT value FROM jsonb_array_elements(lists) LOOP
   t:=item->>0; col:=item->>1;
   EXECUTE format('SELECT count(*) FROM public.%I WHERE public.crm_po_in_list(%I,$1)',t,col) INTO cnt USING n;
   IF cnt>0 THEN RAISE EXCEPTION 'Số PO NCC mới đã có dữ liệu tại %',t; END IF;
   EXECUTE format('SELECT count(*) FROM public.%I WHERE public.crm_po_in_list(%I,$1)',t,col) INTO cnt USING o;
   total:=total+cnt; result:=result||jsonb_build_object(t,cnt);
 END LOOP;
 IF p_dry_run THEN RETURN jsonb_build_object('dry_run',true,'supplier',sup,'old',p_old,'new',display_new,'rows',total,'tables',result,'served',served); END IF;
 FOR item IN SELECT value FROM jsonb_array_elements(maps) LOOP
   t:=item->>0; col:=item->>1; cond:=item->>2;
   EXECUTE format('UPDATE public.%I SET %I=$3 WHERE $1::text IS NOT NULL AND (%s) AND upper(btrim(coalesce(%I,'''')))=$2',t,col,cond,col) USING sup,o,display_new;
   GET DIAGNOSTICS cnt=ROW_COUNT;
   IF cnt<>(result->>t)::int THEN RAISE EXCEPTION 'Số dòng thay đổi trong lúc cập nhật %',t; END IF;
 END LOOP;
 UPDATE public.crm_customs_valuation_batches SET batch_code='HQ-'||display_new WHERE upper(btrim(supplier_po))=n AND upper(btrim(batch_code))='HQ-'||o;
 FOR item IN SELECT value FROM jsonb_array_elements(lists) LOOP
   t:=item->>0; col:=item->>1;
   EXECUTE format('UPDATE public.%I SET %I=public.crm_po_replace_in_list(%I,$1,$2) WHERE public.crm_po_in_list(%I,$1)',t,col,col,col) USING o,display_new;
   GET DIAGNOSTICS cnt=ROW_COUNT;
   IF cnt<>(result->>t)::int THEN RAISE EXCEPTION 'Số dòng thay đổi trong lúc cập nhật %',t; END IF;
 END LOOP;
 INSERT INTO public.crm_supplier_po_change_log(supplier,customer,customer_po,old_po,new_po,rows,actor,reason)
  VALUES(sup,coalesce(cus,''),coalesce(cpo,''),btrim(p_old),display_new,result,btrim(p_actor),nullif(reason,''));
 RETURN jsonb_build_object('dry_run',false,'supplier',sup,'old',p_old,'new',display_new,'rows',total,'tables',result,'served',served);
END;
$function$;
REVOKE ALL ON FUNCTION public.crm_rename_supplier_po_v1(text,text,text,boolean,text), public.crm_po_in_list(text,text), public.crm_po_replace_in_list(text,text,text),
 public.crm_rename_linked_customer_po_v8(text,text,text,text,boolean,text) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION public.crm_rename_supplier_po_v1(text,text,text,boolean,text), public.crm_po_in_list(text,text), public.crm_po_replace_in_list(text,text,text),
 public.crm_rename_linked_customer_po_v8(text,text,text,text,boolean,text) TO service_role;
NOTIFY pgrst, 'reload schema';
COMMIT;
