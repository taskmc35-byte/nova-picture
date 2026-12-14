// Nova Picture – funzione pubblica per la pagina degli invitati.
// Non salva selfie né codici: riceve il codice del volto, cerca e restituisce link temporanei.
// Statistiche anonime: solo un'impronta non reversibile del dispositivo, mai IP o dati personali.
import { createClient } from "npm:@supabase/supabase-js@2";

const sb = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, {
  auth: { persistSession: false },
});
const BUCKET = "foto";
const DURATA = 6 * 3600; // i link alle foto valgono 6 ore
const MAX_RICERCHE = 20; // ricerche per dispositivo, per evento, per ora
const MAX_TENTATIVI = 10; // password sbagliate per dispositivo ogni 15 minuti

const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, apikey, content-type, x-client-info",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const json = (d: unknown, s = 200) =>
  new Response(JSON.stringify(d), { status: s, headers: { ...CORS, "Content-Type": "application/json" } });

async function impronta(req: Request, slug: string) {
  const ip = (req.headers.get("x-forwarded-for") ?? "").split(",")[0].trim() || "sconosciuto";
  const ua = req.headers.get("user-agent") ?? "";
  const h = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(`${slug}|${ip}|${ua}`));
  return Array.from(new Uint8Array(h)).map((b) => b.toString(16).padStart(2, "0")).join("");
}

function uguali(a: string, b: string) {
  const x = new TextEncoder().encode(a), y = new TextEncoder().encode(b);
  let d = x.length ^ y.length;
  for (let i = 0; i < Math.max(x.length, y.length); i++) d |= (x[i] ?? 0) ^ (y[i] ?? 0);
  return d === 0;
}

async function firma(foto: { id: string; path: string; thumb: string }[]) {
  if (!foto.length) return [];
  const percorsi = foto.flatMap((f) => [f.path, f.thumb]);
  const { data, error } = await sb.storage.from(BUCKET).createSignedUrls(percorsi, DURATA);
  if (error) throw error;
  const url = new Map(data.map((d) => [d.path, d.signedUrl]));
  return foto.map((f) => ({ id: f.id, foto: url.get(f.path), mini: url.get(f.thumb) }));
}

async function limite(chiave: string, max: number, secondi: number) {
  const { data, error } = await sb.rpc("consuma_limite", { p_chiave: chiave, p_max: max, p_secondi: secondi });
  if (error) throw error;
  return !!data;
}

async function registra(event_id: string, tipo: string, dispositivo: string, quante = 1) {
  const { error } = await sb.from("statistiche").insert({ event_id, tipo, dispositivo, quante });
  if (error) console.error("statistiche:", error.message);
}

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: CORS });
  if (req.method !== "POST") return json({ errore: "metodo" }, 405);
  try {
    const { azione, slug, codice, password, quante } = await req.json();
    if (typeof slug !== "string" || !/^[a-f0-9]{8,40}$/.test(slug)) return json({ errore: "evento" }, 404);

    const { data: ev, error: e0 } = await sb.rpc("evento_pubblico", { p_slug: slug });
    if (e0) throw e0;
    if (!ev) return json({ errore: "evento" }, 404);
    const disp = await impronta(req, slug);

    // evento protetto da password
    if (ev.password) {
      if (typeof password !== "string" || !password) return json({ errore: "password", nome: ev.nome }, 401);
      if (!uguali(password.trim(), String(ev.password).trim())) {
        if (!(await limite("pw|" + disp, MAX_TENTATIVI, 900))) return json({ errore: "limite", nome: ev.nome }, 429);
        return json({ errore: "password_errata", nome: ev.nome }, 401);
      }
    }

    if (azione === "evento") {
      const album = [];
      for (const a of ev.album) album.push({ id: a.id, nome: a.nome, foto: await firma(a.foto) });
      await registra(ev.id, "accesso", disp);
      return json({
        nome: ev.nome, cliente: ev.cliente, brand: ev.brand,
        ricerca_volto: ev.ricerca_volto, giorni_volti: ev.giorni_volti, album,
      });
    }

    if (azione === "cerca") {
      if (!Array.isArray(codice) || codice.length !== 512 || !codice.every((x) => typeof x === "number" && isFinite(x)))
        return json({ errore: "codice" }, 400);
      if (!(await limite(disp, MAX_RICERCHE, 3600))) return json({ errore: "limite" }, 429);
      const { data, error } = await sb.rpc("cerca_volto", { p_slug: slug, p_codice: `[${codice.join(",")}]` });
      if (error) throw error;
      const foto = await firma((data ?? []).map((r: any) => ({ id: r.photo_id, path: r.path, thumb: r.thumb })));
      await registra(ev.id, "selfie", disp);
      return json({ foto });
    }

    if (azione === "scaricato") {
      const n = Math.max(1, Math.min(1000, Math.floor(Number(quante) || 1)));
      if (!(await limite("dl|" + disp, 200, 3600))) return json({ ok: true });
      await registra(ev.id, "download", disp, n);
      return json({ ok: true });
    }
    return json({ errore: "azione" }, 400);
  } catch (e) {
    console.error(e);
    return json({ errore: "server" }, 500);
  }
});
