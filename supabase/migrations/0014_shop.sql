-- The supply depot. War bonds are the purchased currency: pilots.tokens, reserved since 0001.
-- A pilot spends them here on supplies (requisition points), on nine paints that stars never open, on tracer colours,
-- and on early delivery of the three aircraft that stars open.
-- Bonds only ever arrive through shop_grant, which no device can call: the receipt checker runs it with the service key.
-- The prices are the same ones the game shows (SHOP, PAINTS, TRACERS and EARLY in index.html).

alter table public.pilots add column if not exists paints smallint[] not null default '{}';
alter table public.pilots add column if not exists tracers smallint[] not null default '{}';
alter table public.pilots add column if not exists tracer smallint not null default 0;
alter table public.pilots add column if not exists faces smallint[] not null default '{}';
alter table public.pilots add column if not exists face smallint not null default 0;
alter table public.pilots add column if not exists ammo smallint[] not null default '{}';
alter table public.pilots add column if not exists ammo_on smallint not null default 0;

-- one top-up per store receipt, however often it is reported
create unique index if not exists ledger_topup_ref on public.ledger (ref) where kind = 'topup';

create or replace function public.shop_buy(p_item text) returns public.pilots language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); r public.pilots; cost int; gain int; pi int;
begin
  if uid is null then raise exception 'not_signed_in'; end if;
  select * into r from pilots where id = uid for update;
  if not found then raise exception 'no_pilot'; end if;
  if r.banned then raise exception 'banned'; end if;
  if p_item in ('rp1', 'rp2', 'rp3') then
    cost := case p_item when 'rp1' then 50 when 'rp2' then 130 else 300 end;
    gain := case p_item when 'rp1' then 500 when 'rp2' then 1500 else 4000 end;
    if r.tokens < cost then raise exception 'not_enough_bonds'; end if;
    insert into ledger (pilot, kind, rp, tokens, ref) values (uid, 'shop', gain, -cost, p_item);
    update pilots set tokens = tokens - cost, rp = rp + gain, updated_at = now() where id = uid returning * into r;
  elsif p_item ~ '^paint([7-9]|1[0-5])$' then
    pi := substr(p_item, 6)::int;
    if pi = any (r.paints) then raise exception 'maxed'; end if;
    cost := (array[120, 120, 150, 200, 150, 150, 150, 180, 250])[pi - 6];
    if r.tokens < cost then raise exception 'not_enough_bonds'; end if;
    insert into ledger (pilot, kind, tokens, ref) values (uid, 'shop', -cost, p_item);
    update pilots set tokens = tokens - cost, paints = array_append(paints, pi::smallint), paint = pi, updated_at = now() where id = uid returning * into r;
  elsif p_item ~ '^tracer[1-4]$' then
    pi := substr(p_item, 7)::int;
    if pi = any (r.tracers) then raise exception 'maxed'; end if;
    cost := (array[60, 60, 80, 80])[pi];
    if r.tokens < cost then raise exception 'not_enough_bonds'; end if;
    insert into ledger (pilot, kind, tokens, ref) values (uid, 'shop', -cost, p_item);
    update pilots set tokens = tokens - cost, tracers = array_append(tracers, pi::smallint), tracer = pi, updated_at = now() where id = uid returning * into r;
  elsif p_item ~ '^plane([4-9]|1[0-9]|20)$' then
    -- every type past the four free ones, by tier (TIER in index.html). Tempest, P-47D and Yak-3 (9 to 11) also open for stars; an owned one flies either way.
    pi := substr(p_item, 6)::int;
    if pi = any (r.own) or (pi between 9 and 11 and star_total(uid) >= (array[15, 30, 45])[pi - 8]) then raise exception 'maxed'; end if;
    cost := (array[150, 300, 200, 350, 500, 550, 600, 650, 250, 400, 450, 700, 700, 200, 800, 900, 400])[pi - 3];
    if r.tokens < cost then raise exception 'not_enough_bonds'; end if;
    insert into ledger (pilot, kind, tokens, ref) values (uid, 'shop', -cost, p_item);
    update pilots set tokens = tokens - cost, own = own || pi::smallint, updated_at = now() where id = uid returning * into r;
  elsif p_item ~ '^face[1-6]$' then
    pi := substr(p_item, 5)::int;
    if pi = any (r.faces) then raise exception 'maxed'; end if;
    cost := (array[150, 150, 200, 200, 200, 300])[pi];
    if r.tokens < cost then raise exception 'not_enough_bonds'; end if;
    insert into ledger (pilot, kind, tokens, ref) values (uid, 'shop', -cost, p_item);
    update pilots set tokens = tokens - cost, faces = array_append(faces, pi::smallint), face = pi, updated_at = now() where id = uid returning * into r;
  elsif p_item ~ '^ammo[1-3]$' then
    -- 1 armour-piercing and 2 incendiary rounds are loaded one at a time; 3, the heavy rockets and bombs, is carried whenever owned
    pi := substr(p_item, 5)::int;
    if pi = any (r.ammo) then raise exception 'maxed'; end if;
    cost := (array[150, 250, 350])[pi];
    if r.tokens < cost then raise exception 'not_enough_bonds'; end if;
    insert into ledger (pilot, kind, tokens, ref) values (uid, 'shop', -cost, p_item);
    update pilots set tokens = tokens - cost, ammo = array_append(ammo, pi::smallint), ammo_on = case when pi < 3 then pi else ammo_on end, updated_at = now() where id = uid returning * into r;
  else
    raise exception 'bad_item';
  end if;
  return r;
end $$;

-- your own rounds: 0 is as issued, 1 to 4 must have been bought
create or replace function public.set_tracer(p_i int) returns public.pilots language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); r public.pilots;
begin
  if uid is null then raise exception 'not_signed_in'; end if;
  if p_i is null or p_i not between 0 and 4 then raise exception 'bad_item'; end if;
  select * into r from pilots where id = uid for update;
  if not found then raise exception 'no_pilot'; end if;
  if r.banned then raise exception 'banned'; end if;
  if p_i > 0 and not (p_i = any (r.tracers)) then raise exception 'bad_item'; end if;
  update pilots set tracer = p_i, updated_at = now() where id = uid returning * into r;
  return r;
end $$;

-- the portrait on the pilot card: 0 is the side's own, 1 to 6 must have been bought
create or replace function public.set_face(p_i int) returns public.pilots language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); r public.pilots;
begin
  if uid is null then raise exception 'not_signed_in'; end if;
  if p_i is null or p_i not between 0 and 6 then raise exception 'bad_item'; end if;
  select * into r from pilots where id = uid for update;
  if not found then raise exception 'no_pilot'; end if;
  if p_i > 0 and not (p_i = any (r.faces)) then raise exception 'bad_item'; end if;
  update pilots set face = p_i, updated_at = now() where id = uid returning * into r;
  return r;
end $$;

-- the gun rounds loaded: 0 standard, 1 armour-piercing, 2 incendiary
create or replace function public.set_ammo(p_i int) returns public.pilots language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); r public.pilots;
begin
  if uid is null then raise exception 'not_signed_in'; end if;
  if p_i is null or p_i not between 0 and 2 then raise exception 'bad_item'; end if;
  select * into r from pilots where id = uid for update;
  if not found then raise exception 'no_pilot'; end if;
  if p_i > 0 and not (p_i = any (r.ammo)) then raise exception 'bad_item'; end if;
  update pilots set ammo_on = p_i, updated_at = now() where id = uid returning * into r;
  return r;
end $$;

-- buy_plane rewritten for the tiers: requisition points buy only the first tier (4, 6, 12, 17), stars still open 9 to 11, and a star type that was delivered early (it is in own) flies without the stars
create or replace function public.buy_plane(p_i int) returns public.pilots language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); r public.pilots; cost int;
begin
  if uid is null then raise exception 'not_signed_in'; end if;
  if p_i is null or p_i not between -1 and 20 then raise exception 'bad_item'; end if;
  select * into r from pilots where id = uid for update;
  if not found then raise exception 'no_pilot'; end if;
  if r.banned then raise exception 'banned'; end if;
  if p_i >= 4 and not (p_i = any (r.own)) then
    if p_i between 9 and 11 then
      if star_total(uid) < (array[15, 30, 45])[p_i - 8] then raise exception 'not_enough_stars'; end if;
    elsif p_i in (4, 6, 12, 17) then -- the first tier is still sold for requisition points
      cost := case p_i when 4 then 400 when 6 then 700 when 12 then 1000 else 800 end;
      if r.rp < cost then raise exception 'not_enough'; end if;
      insert into ledger (pilot, kind, rp, ref) values (uid, 'plane', -cost, p_i::text);
      update pilots set rp = rp - cost, own = own || p_i::smallint where id = uid;
    else
      raise exception 'bad_item'; -- the upper tiers come from the depot; whoever bought one before keeps it in own
    end if;
  end if;
  update pilots set plane = p_i, updated_at = now() where id = uid returning * into r;
  return r;
end $$;

-- paints 0 to 6 go by stars as before; 7 to 15 must have been bought
create or replace function public.set_paint(p_i int) returns public.pilots language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); r public.pilots;
begin
  if uid is null then raise exception 'not_signed_in'; end if;
  if p_i is null or p_i not between 0 and 15 then raise exception 'bad_item'; end if;
  select * into r from pilots where id = uid for update;
  if not found then raise exception 'no_pilot'; end if;
  if r.banned then raise exception 'banned'; end if;
  if p_i <= 6 then
    if star_total(uid) < (array[0, 6, 12, 20, 30, 42, 55])[p_i + 1] then raise exception 'not_enough_stars'; end if;
  elsif not (p_i = any (r.paints)) then raise exception 'bad_item';
  end if;
  update pilots set paint = p_i, updated_at = now() where id = uid returning * into r;
  return r;
end $$;

-- the only way bonds come in. p_ref is the store's own receipt id, so the same receipt can never pay twice.
create or replace function public.shop_grant(p_pilot uuid, p_tokens int, p_ref text) returns int language plpgsql security definer set search_path = public as $$
declare bal int;
begin
  if p_tokens is null or p_tokens not between 1 and 100000 or p_ref is null or char_length(p_ref) < 8 then raise exception 'bad_item'; end if;
  begin
    insert into ledger (pilot, kind, tokens, ref) values (p_pilot, 'topup', p_tokens, p_ref);
  exception when unique_violation then
    select tokens into bal from pilots where id = p_pilot; return bal;
  end;
  update pilots set tokens = tokens + p_tokens, updated_at = now() where id = p_pilot returning tokens into bal;
  if bal is null then raise exception 'no_pilot'; end if;
  return bal;
end $$;

revoke all on function public.shop_buy(text), public.set_paint(int), public.set_tracer(int), public.set_face(int), public.set_ammo(int), public.shop_grant(uuid, int, text) from public, anon, authenticated;
grant execute on function public.shop_buy(text), public.set_paint(int), public.set_tracer(int), public.set_face(int), public.set_ammo(int) to authenticated;
grant execute on function public.shop_grant(uuid, int, text) to service_role;
