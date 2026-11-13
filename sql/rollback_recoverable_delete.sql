-- Emergency rollback: disable NEW guards first, then revert code to c16316e.
-- Keep snapshots, original document protection, and restore RPCs for recovery.
do $rollback$
declare r record;
begin
 for r in select tgrelid::regclass as table_name from pg_trigger where tgname='crm_recovery_write_guard' and not tgisinternal loop
  execute format('drop trigger crm_recovery_write_guard on %s',r.table_name);
 end loop;
end $rollback$;
-- Do not drop crm_data_backups or purge original files.

