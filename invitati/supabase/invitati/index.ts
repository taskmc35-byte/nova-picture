// Nova Picture – funzione pubblica per la pagina degli invitati.
// Non salva selfie né codici: riceve il codice del volto, cerca e restituisce link temporanei.
import { createClient } from "npm:@supabase/supabase-js@2";

const sb = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, {
  auth: { persistSession: false },
});
const BUCKET = "foto";
const DURATA = 6 * 3600; // i link alle foto valgono 6 ore
const MAX_RICERCHE = 20; // ricerche per dispositivo, per evento, per ora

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

async function firma(foto: { id: string; path: string; thumb: string }[]) {
  if (!foto.length) return [];
  const percorsi = foto.flatMap((f) => [f.path, f.thumb]);
  const { data, error } = await sb.storage.from(BUCKET).createSignedUrls(percorsi, DURATA);
  if (error) throw error;
  const url = new Map(data.map((d) => [d.path, d.signedUrl]));
  return foto.map((f) => ({ id: f.id, foto: url.get(f.path), mini: url.get(f.thumb) }));
}

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: CORS });
  if (req.method !== "POST") return json({ errore: "metodo" }, 405);
  try {
    const { azione, slug, codice } = await req.json();
    if (typeof slug !== "string" || !/^[a-f0-9]{8,40}$/.test(slug)) return json({ errore: "evento" }, 404);

    if (azione === "evento") {
      const { data, error } = await sb.rpc("evento_pubblico", { p_slug: slug });
      if (error) throw error;
      if (!data) return json({ errore: "evento" }, 404);
      const album = [];
      for (const a of data.album) album.push({ id: a.id, nome: a.nome, foto: await firma(a.foto) });
      return json({
        nome: data.nome, cliente: data.cliente, brand: data.brand,
        ricerca_volto: data.ricerca_volto, giorni_volti: data.giorni_volti, album,
      });
    }

    if (azione === "cerca") {
      if (!Array.isArray(codice) || codice.length !== 512 || !codice.every((x) => typeof x === "number" && isFinite(x)))
        return json({ errore: "codice" }, 400);
      const { data: ok, error: e1 } = await sb.rpc("consuma_limite", {
        p_chiave: await impronta(req, slug), p_max: MAX_RICERCHE, p_secondi: 3600,
      });
      if (e1) throw e1;
      if (!ok) return json({ errore: "limite" }, 429);
      const { data, error } = await sb.rpc("cerca_volto", { p_slug: slug, p_codice: `[${codice.join(",")}]` });
      if (error) throw error;
      const foto = await firma((data ?? []).map((r: any) => ({ id: r.photo_id, path: r.path, thumb: r.thumb })));
      return json({ foto });
    }
    return json({ errore: "azione" }, 400);
  } catch (e) {
    console.error(e);
    return json({ errore: "server" }, 500);
  }
});
