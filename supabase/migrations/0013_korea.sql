-- The 1950 campaign: four more sorties on the board, numbered 7 to 10. The first (Pusan) ships now;
-- the bound is raised once for all four so the later ones need no further change here.

alter table public.scores drop constraint if exists scores_mission_check;
alter table public.scores add constraint scores_mission_check check (mission between 0 and 10);
alter table public.sorties drop constraint if exists sorties_mission_check;
alter table public.sorties add constraint sorties_mission_check check (mission between 0 and 10);

-- One star slot per sortie. submit_score ors the new stars into the slot, so the slot must hold a zero, not a null.
alter table public.pilots alter column stars set default '{0,0,0,0,0,0,0,0,0,0,0}';
update public.pilots set stars = stars || array_fill(0::smallint, array[11 - cardinality(stars)]) where cardinality(stars) < 11;

-- Taking off. As before, with the wider range of sorties.
create or replace function public.start_sortie(p_mission int, p_diff int, p_build int default null)
returns uuid language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); r public.pilots; sid uuid;
begin
  if uid is null then raise exception 'not_signed_in'; end if;
  if p_mission is null or p_diff is null or p_mission not between 0 and 10 or p_diff not between 0 and 2 then raise exception 'bad_sortie'; end if;
  select * into r from pilots where id = uid for update;
  if not found then raise exception 'no_pilot'; end if;
  if r.banned then raise exception 'banned'; end if;
  if exists (select 1 from sorties where pilot = uid and started_at > now() - interval '3 seconds') then raise exception 'too_soon'; end if;
  delete from sorties where pilot = uid and done_at is null and started_at < now() - interval '1 day';
  insert into sorties (pilot, mission, diff, build) values (uid, p_mission, p_diff, p_build) returning id into sid;
  return sid;
end $$;
