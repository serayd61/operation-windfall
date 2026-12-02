-- Accounts. A pilot starts on an anonymous account that lives only on one device. Signing in with Google or Apple
-- gives the player an account that opens anywhere, and the pilot is moved onto it, with its bonds, aircraft, stars and scores.
-- The device cannot be signed in to both at once, so it first asks for a ticket as the anonymous pilot (link_ticket),
-- signs in, and hands the ticket back from the new account (link_pilot). A ticket works once, for fifteen minutes.

-- duel_results was the one table that did not follow a pilot to a new id; moving a pilot who had fought a duel failed.
alter table public.duel_results drop constraint if exists duel_results_pilot_fkey;
alter table public.duel_results add constraint duel_results_pilot_fkey foreign key (pilot) references public.pilots (id) on delete cascade on update cascade;

-- Never readable from a device: only the functions below touch it.
create table if not exists public.link_tickets (
  pilot uuid primary key references public.pilots (id) on delete cascade on update cascade,
  hash text not null,
  created_at timestamptz not null default now()
);
alter table public.link_tickets enable row level security;
revoke all on public.link_tickets from anon, authenticated;

-- A ticket for the caller's pilot. Only its hash is kept. Making a new one cancels the old one.
create or replace function public.link_ticket() returns text language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); raw text;
begin
  if uid is null then raise exception 'not_signed_in'; end if;
  if not exists (select 1 from pilots where id = uid) then raise exception 'no_pilot'; end if;
  delete from link_tickets where created_at < now() - interval '1 day';
  raw := replace(gen_random_uuid()::text, '-', '') || replace(gen_random_uuid()::text, '-', '');
  insert into link_tickets (pilot, hash) values (uid, encode(sha256(convert_to(raw, 'UTF8')), 'hex'))
  on conflict (pilot) do update set hash = excluded.hash, created_at = now();
  return raw;
end $$;

-- Has this pilot anything worth keeping? One that never flew and never paid has not.
create or replace function public.pilot_blank(p public.pilots) returns boolean language sql security definer set search_path = public stable as $$
  select p.sorties = 0 and p.tokens = 0 and not exists (select 1 from ledger l where l.pilot = p.id and l.kind = 'topup');
$$;

-- Called from a Google or Apple account, with the ticket the device took as its anonymous pilot (or with none).
-- Returns { pilot, other }:
--   the account had no pilot, or a blank one: the device's pilot moves onto the account and is returned;
--   the account has a pilot and the device's is blank or there is no ticket: the account's pilot is returned;
--   both are real: nothing moves. The account's pilot is returned, and "other" names the device's one, which stays
--   on its anonymous account so the device can go back to it by signing out.
create or replace function public.link_pilot(p_ticket text default null) returns jsonb language plpgsql security definer set search_path = public as $$
declare v_uid uuid := auth.uid(); mine public.pilots; dev public.pilots; has_mine boolean; has_dev boolean := false; was uuid;
  raw text := lower(regexp_replace(coalesce(p_ticket, ''), '[^A-Za-z0-9]', '', 'g'));
begin
  if v_uid is null then raise exception 'not_signed_in'; end if;
  if coalesce((auth.jwt() ->> 'is_anonymous')::boolean, false) then raise exception 'need_account'; end if;
  if raw <> '' then
    delete from claim_tries t where t.at < now() - interval '1 day';
    if (select count(*) from claim_tries t where t.uid = v_uid and t.at > now() - interval '1 hour') >= 5 then raise exception 'too_many'; end if;
    select p.* into dev from pilots p join link_tickets k on k.pilot = p.id
    where k.hash = encode(sha256(convert_to(raw, 'UTF8')), 'hex') and k.created_at > now() - interval '15 minutes' for update of p;
    has_dev := found;
    if not has_dev then insert into claim_tries (uid) values (v_uid); end if;
  end if;
  select * into mine from pilots p where p.id = v_uid for update;
  has_mine := found;
  if has_mine and mine.banned then raise exception 'banned'; end if;
  if has_dev and dev.banned then raise exception 'banned'; end if;
  if not has_dev or dev.id = v_uid then
    if has_dev then delete from link_tickets k where k.pilot = dev.id; end if;
    return jsonb_build_object('pilot', case when has_mine then to_jsonb(mine) end);
  end if;
  if has_mine and not pilot_blank(mine) then
    delete from link_tickets k where k.pilot = dev.id;
    if pilot_blank(dev) then return jsonb_build_object('pilot', to_jsonb(mine)); end if;
    return jsonb_build_object('pilot', to_jsonb(mine), 'other', jsonb_build_object('name', dev.name, 'sorties', dev.sorties, 'tokens', dev.tokens, 'stars', star_total(dev.id)));
  end if;
  if has_mine then delete from pilots p where p.id = v_uid; end if;
  was := dev.id;
  delete from link_tickets k where k.pilot = was;
  delete from pilot_secrets s where s.pilot = was;         -- a recovery code handed out earlier no longer opens this pilot
  update pilots p set id = v_uid, updated_at = now() where p.id = was returning * into dev;
  insert into ledger (pilot, kind, ref) values (v_uid, 'link', 'was ' || was::text); -- the receipt checker reads this: a pack bought just before signing in still belongs to this pilot
  delete from claim_tries t where t.uid = v_uid;
  return jsonb_build_object('pilot', to_jsonb(dev));
end $$;

revoke all on function public.link_ticket(), public.link_pilot(text), public.pilot_blank(public.pilots) from public, anon, authenticated;
grant execute on function public.link_ticket(), public.link_pilot(text) to authenticated;
