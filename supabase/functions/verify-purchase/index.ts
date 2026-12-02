// Receipt checker for war bonds. Deployed to the operation-windfall project on 2026-12-02; version 2, which knows a pilot that moved to an account, on 2026-12-03.
// The app sends what the store handed it after a purchase; this asks the store itself whether that purchase is real,
// and only then pays the bonds in through shop_grant, which nothing but the service key may call.
// The store's own receipt id is the ledger ref, so one purchase pays once however often it is reported.
//
// Secrets it needs (supabase secrets set ...):
//   GOOGLE_SERVICE_ACCOUNT_JSON   the service account key file, as one JSON string (Play Console > API access, "View financial data")
//   APPLE_ISSUER_ID, APPLE_KEY_ID, APPLE_PRIVATE_KEY   an In-App Purchase key from App Store Connect (the .p8 text)
// SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are there already.
import { createClient } from 'jsr:@supabase/supabase-js@2';

const PKG = 'com.operationwindfall.app';
const PACKS: Record<string, number> = { bonds_100: 100, bonds_550: 550, bonds_1200: 1200 }; // the same three as SHOP.packs in index.html
const CORS = { 'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type' };
const out = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { ...CORS, 'Content-Type': 'application/json' } });

const b64u = (b: ArrayBuffer | Uint8Array | string) => {
  const u = typeof b === 'string' ? new TextEncoder().encode(b) : b instanceof Uint8Array ? b : new Uint8Array(b);
  let s = ''; for (const c of u) s += String.fromCharCode(c);
  return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
};
const pem = (p: string) => Uint8Array.from(atob(p.replace(/\\n/g, '\n').replace(/-----[^-]+-----/g, '').replace(/\s+/g, '')), c => c.charCodeAt(0));
const part = (jws: string) => JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(jws.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0))));

async function jwt(header: Record<string, unknown>, claims: Record<string, unknown>, key: string, alg: 'RS256' | 'ES256') {
  const head = b64u(JSON.stringify(header)) + '.' + b64u(JSON.stringify(claims));
  const k = await crypto.subtle.importKey('pkcs8', pem(key), alg === 'RS256' ? { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' } : { name: 'ECDSA', namedCurve: 'P-256' }, false, ['sign']);
  const sig = await crypto.subtle.sign(alg === 'RS256' ? 'RSASSA-PKCS1-v1_5' : { name: 'ECDSA', hash: 'SHA-256' }, k, new TextEncoder().encode(head));
  return head + '.' + b64u(sig);
}

// Google Play: the purchase token is looked up with the Android Publisher API.
async function google(product: string, token: string) {
  const sa = JSON.parse(Deno.env.get('GOOGLE_SERVICE_ACCOUNT_JSON') || '{}');
  if (!sa.client_email || !sa.private_key) throw new Error('store_not_set_up');
  const now = Math.floor(Date.now() / 1000);
  const a = await jwt({ alg: 'RS256', typ: 'JWT' }, { iss: sa.client_email, scope: 'https://www.googleapis.com/auth/androidpublisher', aud: 'https://oauth2.googleapis.com/token', iat: now, exp: now + 600 }, sa.private_key, 'RS256');
  const t = await (await fetch('https://oauth2.googleapis.com/token', { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, body: 'grant_type=' + encodeURIComponent('urn:ietf:params:oauth:grant-type:jwt-bearer') + '&assertion=' + a })).json();
  if (!t.access_token) throw new Error('store_unreachable');
  const r = await fetch('https://androidpublisher.googleapis.com/androidpublisher/v3/applications/' + PKG + '/purchases/products/' + encodeURIComponent(product) + '/tokens/' + encodeURIComponent(token), { headers: { Authorization: 'Bearer ' + t.access_token } });
  if (r.status === 400 || r.status === 404 || r.status === 410) return null;
  if (!r.ok) throw new Error('store_unreachable');
  const p = await r.json();
  if (p.purchaseState !== 0 || !p.orderId) return null; // 0 bought, 1 cancelled, 2 still pending
  return { ref: 'gp:' + p.orderId, qty: Math.max(1, p.quantity | 0), account: p.obfuscatedExternalAccountId || '' };
}

// App Store: the transaction is fetched from the App Store Server API, so what comes back is Apple's own word, not the device's.
async function apple(product: string, id: string) {
  const iss = Deno.env.get('APPLE_ISSUER_ID'), kid = Deno.env.get('APPLE_KEY_ID'), key = Deno.env.get('APPLE_PRIVATE_KEY');
  if (!iss || !kid || !key) throw new Error('store_not_set_up');
  if (!/^\d{6,30}$/.test(id)) return null;
  const now = Math.floor(Date.now() / 1000);
  const a = await jwt({ alg: 'ES256', kid, typ: 'JWT' }, { iss, iat: now, exp: now + 600, aud: 'appstoreconnect-v1', bid: PKG }, key, 'ES256');
  for (const host of ['api.storekit.itunes.apple.com', 'api.storekit-sandbox.itunes.apple.com']) { // review and TestFlight buy in the sandbox
    const r = await fetch('https://' + host + '/inApps/v1/transactions/' + id, { headers: { Authorization: 'Bearer ' + a } });
    if (r.status === 404) continue;
    if (!r.ok) throw new Error('store_unreachable');
    const tx = part((await r.json()).signedTransactionInfo);
    if (tx.bundleId !== PKG || tx.productId !== product || tx.revocationDate || String(tx.transactionId) !== id) return null;
    return { ref: 'as:' + tx.transactionId, qty: Math.max(1, tx.quantity | 0), account: (tx.appAccountToken || '').toLowerCase() };
  }
  return null;
}

Deno.serve(async req => {
  if (req.method === 'OPTIONS') return new Response('ok', { headers: CORS });
  if (req.method !== 'POST') return out({ error: 'bad_request' }, 405);
  try {
    const sb = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!, { auth: { persistSession: false } });
    const { data: who } = await sb.auth.getUser((req.headers.get('Authorization') || '').replace(/^Bearer\s+/i, ''));
    const uid = who && who.user ? who.user.id : '';
    if (!uid) return out({ error: 'not_signed_in' }, 401);
    const b = await req.json().catch(() => ({}));
    const product = String(b.product || ''), proof = String(b.proof || '').slice(0, 4000), tokens = PACKS[product];
    if (!tokens || proof.length < 6 || (b.store !== 'google' && b.store !== 'apple')) return out({ error: 'bad_item' }, 400);
    const got = b.store === 'google' ? await google(product, proof) : await apple(product, proof);
    if (!got) return out({ error: 'not_paid' }, 402);
    if (got.account && got.account !== uid.toLowerCase()) { // bought while another pilot was signed in, unless that was this pilot before it moved to a Google or Apple account (link_pilot notes the old id)
      const { data: moved } = await sb.from('ledger').select('id').eq('pilot', uid).eq('kind', 'link').eq('ref', 'was ' + got.account).limit(1);
      if (!moved || !moved.length) return out({ error: 'not_yours' }, 403);
    }
    const { error } = await sb.rpc('shop_grant', { p_pilot: uid, p_tokens: tokens * got.qty, p_ref: got.ref });
    if (error) return out({ error: /no_pilot/.test(error.message) ? 'no_pilot' : 'server' }, 500);
    const { data: pilot } = await sb.from('pilots').select('*').eq('id', uid).single();
    return out({ ok: true, pilot });
  } catch (e) {
    const m = e instanceof Error ? e.message : '';
    return out({ error: m === 'store_not_set_up' || m === 'store_unreachable' ? m : 'server' }, 503);
  }
});
