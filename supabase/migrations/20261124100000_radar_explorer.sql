begin;

alter table public.homes_radar_items
  add column next_step text not null default '' check (length(next_step) <= 500),
  add column due_date date;

create table public.homes_radar_named_searches (
  user_id uuid not null references auth.users(id) on delete cascade default auth.uid(),
  id text not null check (length(id) between 1 and 100),
  name text not null check (length(trim(name)) between 1 and 80),
  filters jsonb not null check (jsonb_typeof(filters) = 'object' and octet_length(filters::text) <= 5000),
  primary key (user_id, id)
);
alter table public.homes_radar_named_searches enable row level security;
revoke all on public.homes_radar_named_searches from anon;
grant select, insert, update, delete on public.homes_radar_named_searches to authenticated;
create policy radar_named_search_owner on public.homes_radar_named_searches
  for all to authenticated
  using ((select auth.uid()) = user_id and exists (select 1 from public.homes_radar_members m where m.user_id = (select auth.uid()) and m.enabled))
  with check ((select auth.uid()) = user_id and exists (select 1 from public.homes_radar_members m where m.user_id = (select auth.uid()) and m.enabled));

insert into public.homes_radar_named_searches (user_id, id, name, filters)
select user_id, 'legacy', 'Búsqueda anterior', filters
from public.homes_radar_searches;

commit;
