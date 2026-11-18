create table if not exists public.crm_repair_projects (
 project_key text primary key, project_name text not null check (length(trim(project_name))>0), customer text not null, documents jsonb not null default '[]'::jsonb, created_at timestamptz not null default now(), updated_at timestamptz not null default now(), created_by text
);
alter table public.crm_repair_projects enable row level security;
revoke all on public.crm_repair_projects from public,anon,authenticated;
grant select,insert,update on public.crm_repair_projects to service_role;
alter table public.crm_repair_jobs add column if not exists project_key text references public.crm_repair_projects(project_key);
create index if not exists crm_repair_jobs_project_key_idx on public.crm_repair_jobs(project_key);
with legacy as (
 select job_key, coalesce(customer,'') as customer, case when job_key ~ '^SC-[0-9]{8}-[A-F0-9]{6}-[0-9]{3}$' then regexp_replace(job_key,'-[0-9]{3}$','') else job_key end as batch from public.crm_repair_jobs where project_key is null
)
insert into public.crm_repair_projects(project_key,project_name,customer)
select distinct 'LEGACY-'||md5(customer||':'||batch),case when customer='' then batch else customer||' · '||batch end,customer from legacy on conflict(project_key) do nothing;
update public.crm_repair_jobs set project_key='LEGACY-'||md5(coalesce(customer,'')||':'||case when job_key ~ '^SC-[0-9]{8}-[A-F0-9]{6}-[0-9]{3}$' then regexp_replace(job_key,'-[0-9]{3}$','') else job_key end) where project_key is null;