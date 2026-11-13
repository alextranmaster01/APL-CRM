-- Chạy STAGING trước theo CHAY_TREN_STAGING.md; kiểm rồi mới MAIN theo CHAY_TREN_MAIN.md.
-- Chỉ thêm index. App không phụ thuộc file này, không đổi dữ liệu hoặc quyền.
-- ID đã có khóa chính/index phù hợp thì giữ nguyên, tránh thêm index trùng.
do $$
declare
    t text;
    rel regclass;
    att smallint;
begin
    foreach t in array array['crm_payments', 'crm_tracking', 'crm_supplier_payments'] loop
        rel := to_regclass(format('public.%I', t));
        if rel is null then continue; end if;
        select attnum into att from pg_attribute
          where attrelid = rel and attname = 'id' and not attisdropped;
        if att is null then continue; end if;
        if not exists (
            select 1 from pg_index i
            join pg_class c on c.oid = i.indexrelid
            join pg_am a on a.oid = c.relam
            where i.indrelid = rel and i.indisvalid and i.indisready
              and i.indpred is null and i.indexprs is null
              and i.indkey[0] = att and a.amname = 'btree'
        ) then
            execute format('create index if not exists %I on public.%I (id)', 'ix_perf_' || t || '_id', t);
        end if;
    end loop;
end $$;

-- Không thêm index PO/tên/trạng thái: các điều kiện này vẫn lọc ở client.
-- Kiểm staging: EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM public.crm_payments WHERE id = <id có thật>;
-- Bảng nhỏ có thể dùng Seq Scan; kiểm số dòng/JSON và thời gian, không ép planner.
