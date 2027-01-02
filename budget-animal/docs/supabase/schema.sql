-- Budget Animal optional cloud store.
-- Run this in the Supabase SQL editor after you create or restore a project.
-- Use the publishable/anon key in the app. Never put the service-role key in
-- the app, in git, or in a screenshot.

create table if not exists public.budget_documents (
  user_id uuid primary key references auth.users (id) on delete cascade,
  payload jsonb not null,
  updated_at timestamptz not null default now(),
  constraint budget_documents_payload_object check (jsonb_typeof(payload) = 'object'),
  constraint budget_documents_payload_size check (octet_length(payload::text) <= 2000000)
);

create index if not exists budget_documents_updated_at_idx
  on public.budget_documents (updated_at);

alter table public.budget_documents enable row level security;
alter table public.budget_documents force row level security;

revoke all on table public.budget_documents from anon, authenticated, public;
grant select, insert, update, delete on table public.budget_documents to authenticated;
grant select, insert, update, delete on table public.budget_documents to service_role;

drop policy if exists budget_documents_select_own on public.budget_documents;
drop policy if exists budget_documents_insert_own on public.budget_documents;
drop policy if exists budget_documents_update_own on public.budget_documents;
drop policy if exists budget_documents_delete_own on public.budget_documents;

create policy budget_documents_select_own
  on public.budget_documents
  for select
  to authenticated
  using ((select auth.uid()) = user_id);

create policy budget_documents_insert_own
  on public.budget_documents
  for insert
  to authenticated
  with check ((select auth.uid()) = user_id);

create policy budget_documents_update_own
  on public.budget_documents
  for update
  to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

create policy budget_documents_delete_own
  on public.budget_documents
  for delete
  to authenticated
  using ((select auth.uid()) = user_id);

create or replace function public.budget_documents_touch_updated_at()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

revoke all on function public.budget_documents_touch_updated_at() from public, anon, authenticated;

drop trigger if exists budget_documents_touch_updated_at on public.budget_documents;
create trigger budget_documents_touch_updated_at
  before update on public.budget_documents
  for each row
  execute function public.budget_documents_touch_updated_at();
