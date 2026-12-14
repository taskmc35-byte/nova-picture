"""Nova Picture — collegamento a Supabase (progetto nova-picture, server UE)."""
import uuid
from supabase import create_client

SUPABASE_URL = "https://wvlwwknvycvbsiynkshv.supabase.co"
SUPABASE_KEY = "sb_publishable_wYbovAuBpPHHkG-oGLfaEg_wPE1RHTE"   # chiave pubblica: i permessi li decide il database
URL_INVITATI = "https://nova-picture.vercel.app/e/"              # pagina invitati
BUCKET = "foto"


class Cloud:
    def __init__(self):
        self.sb = create_client(SUPABASE_URL, SUPABASE_KEY)
        self.utente = None

    # ---------- accesso ----------
    def accedi(self, email, password):
        r = self.sb.auth.sign_in_with_password({"email": email, "password": password})
        self.utente = r.user
        return r.user

    def registrati(self, email, password):
        r = self.sb.auth.sign_up({"email": email, "password": password})
        return r.user

    def esci(self):
        self.sb.auth.sign_out()
        self.utente = None

    # ---------- eventi ----------
    def eventi(self):
        return self.sb.table("events").select("*").order("created_at", desc=True).execute().data

    def crea_evento(self, nome, cliente=""):
        ev = self.sb.table("events").insert({"name": nome, "client_name": cliente or None}).execute().data[0]
        self.sb.table("albums").insert({"event_id": ev["id"], "name": "Per tutti", "is_public": True, "sort": 0}).execute()
        return ev

    def album_per_tutti(self, event_id):
        r = self.sb.table("albums").select("id").eq("event_id", event_id).eq("is_public", True).limit(1).execute().data
        return r[0]["id"] if r else None

    # ---------- album pubblici (una foto sta in un solo album) ----------
    def album(self, event_id):
        return self.sb.table("albums").select("id,name,sort").eq("event_id", event_id).order("sort").order("name").execute().data

    def crea_album(self, event_id, nome):
        es = self.album(event_id)
        sort = (max((a["sort"] or 0) for a in es) + 1) if es else 0
        return self.sb.table("albums").insert({"event_id": event_id, "name": nome, "is_public": True, "sort": sort}).execute().data[0]

    def rinomina_album(self, album_id, nome):
        self.sb.table("albums").update({"name": nome}).eq("id", album_id).execute()

    def elimina_album(self, album_id):
        """Le foto non vengono cancellate: escono dall'album e tornano private."""
        self.sb.table("albums").delete().eq("id", album_id).execute()

    def ordina_album(self, ids):
        for i, a in enumerate(ids):
            self.sb.table("albums").update({"sort": i}).eq("id", a).execute()

    def metti_in_album(self, photo_ids, album_id):
        """album_id None = togli dall'album (la foto torna privata)."""
        for i in range(0, len(photo_ids), 100):
            self.sb.table("photos").update({"album_id": album_id}).in_("id", photo_ids[i:i + 100]).execute()

    def nome_album_tutti(self, event_id):
        r = self.sb.table("albums").select("name").eq("event_id", event_id).eq("is_public", True).limit(1).execute().data
        return r[0]["name"] if r else None

    def rinomina_album_tutti(self, event_id, nome):
        alb = self.album_per_tutti(event_id)
        if alb:
            self.sb.table("albums").update({"name": nome}).eq("id", alb).execute()

    def spazio(self):
        """Spazio delle foto su Supabase: byte usati, limite del piano, numero di foto."""
        return self.sb.rpc("spazio_archiviazione").execute().data or {}

    def statistiche(self, event_id):
        return self.sb.rpc("riepilogo_statistiche", {"p_event": event_id}).execute().data or {}

    def aggiorna_evento(self, event_id, **campi):
        return self.sb.table("events").update(campi).eq("id", event_id).execute().data

    def conteggi(self, event_id):
        foto = self.sb.table("photos").select("id", count="exact").eq("event_id", event_id).limit(1).execute().count or 0
        volti = self.sb.table("faces").select("id", count="exact").eq("event_id", event_id).limit(1).execute().count or 0
        def n(stato):
            return self.sb.table("photos").select("id", count="exact").eq("event_id", event_id).eq("stato", stato).limit(1).execute().count or 0
        return {"foto": foto, "volti": volti, "con_volti": n("volti"), "per_tutti": n("per_tutti"), "da_controllare": n("da_controllare")}

    def imposta_stato(self, event_id, photo_id, stato):
        return self.sb.table("photos").update({"stato": stato}).eq("id", photo_id).execute().data

    def url_invitati(self, slug):
        return URL_INVITATI + slug

    # ---------- foto ----------
    def carica_foto(self, event_id, web_jpg, thumb_jpg, larghezza, altezza, volti, album_id=None, stato="volti"):
        pid = str(uuid.uuid4())
        path, thumb = f"{event_id}/{pid}.jpg", f"{event_id}/mini/{pid}.jpg"
        st = self.sb.storage.from_(BUCKET)
        st.upload(path, web_jpg, {"content-type": "image/jpeg", "upsert": "true"})
        st.upload(thumb, thumb_jpg, {"content-type": "image/jpeg", "upsert": "true"})
        self.sb.table("photos").insert({"id": pid, "event_id": event_id, "album_id": album_id, "storage_path": path,
                                        "thumb_path": thumb, "width": larghezza, "height": altezza, "stato": stato}).execute()
        if volti:
            self.sb.table("faces").insert([{"photo_id": pid, "event_id": event_id, "box": v["box"], "quality": v["qualita"],
                                            "embedding": "[" + ",".join(f"{x:.6f}" for x in v["codice"]) + "]"} for v in volti]).execute()
        return pid

    def _rimuovi_file(self, percorsi):
        st = self.sb.storage.from_(BUCKET)
        percorsi = [x for x in percorsi if x]
        for i in range(0, len(percorsi), 100):
            st.remove(percorsi[i:i + 100])

    def elimina_foto(self, event_id, photo_ids):
        """Toglie le foto (file, volti e righe). Non si può annullare."""
        for i in range(0, len(photo_ids), 100):
            blocco = photo_ids[i:i + 100]
            righe = self.sb.table("photos").select("storage_path,thumb_path").in_("id", blocco).execute().data
            self._rimuovi_file([r["storage_path"] for r in righe] + [r["thumb_path"] for r in righe])
            self.sb.table("photos").delete().in_("id", blocco).execute()   # i volti si cancellano con la foto

    def elimina_evento(self, event_id):
        """Cancella l'evento con tutte le foto, i volti e gli album. Prima i file: dopo non avremmo più il permesso."""
        da = 0
        while True:
            righe = (self.sb.table("photos").select("storage_path,thumb_path").eq("event_id", event_id)
                     .range(da, da + 999).execute().data)
            self._rimuovi_file([r["storage_path"] for r in righe] + [r["thumb_path"] for r in righe])
            if len(righe) < 1000:
                break
            da += 1000
        self.sb.table("events").delete().eq("id", event_id).execute()

    def foto(self, event_id):
        return self.sb.table("photos").select("id,thumb_path,storage_path,album_id,width,height,stato,faces(box,manuale)").eq("event_id", event_id).order("created_at").execute().data

    # ---------- persone dell'evento (per assegnare a mano le foto "da controllare") ----------
    def persone(self, event_id, soglia=0.45):
        """Raggruppa i volti riconosciuti dell'evento: un gruppo per persona.
        Ritorna una lista di dict: codice (media normalizzata), n_foto, volto migliore (photo_id, path, box)."""
        import json
        import numpy as np
        righe, da = [], 0
        while True:
            r = (self.sb.table("faces").select("photo_id,embedding,box,quality,photos(storage_path)")
                 .eq("event_id", event_id).eq("manuale", False).range(da, da + 999).execute().data)
            righe += r
            if len(r) < 1000:
                break
            da += 1000
        if not righe:
            return []
        E = np.array([json.loads(x["embedding"]) if isinstance(x["embedding"], str) else x["embedding"] for x in righe], np.float32)
        E /= np.linalg.norm(E, axis=1, keepdims=True)
        ordine = sorted(range(len(righe)), key=lambda i: -(righe[i].get("quality") or 0))
        gruppi = []          # ognuno: somma dei codici, indici
        for i in ordine:
            if gruppi:
                C = np.array([g["somma"] / np.linalg.norm(g["somma"]) for g in gruppi])
                sim = C @ E[i]
                j = int(sim.argmax())
                if sim[j] >= soglia:
                    gruppi[j]["somma"] += E[i]
                    gruppi[j]["idx"].append(i)
                    continue
            gruppi.append({"somma": E[i].copy(), "idx": [i]})
        out = []
        for g in gruppi:
            migliore = righe[g["idx"][0]]          # il primo inserito è il volto di qualità più alta
            out.append({"codice": (g["somma"] / np.linalg.norm(g["somma"])).tolist(),
                        "n_foto": len({righe[i]["photo_id"] for i in g["idx"]}),
                        "photo_id": migliore["photo_id"], "box": migliore["box"],
                        "path": (migliore.get("photos") or {}).get("storage_path")})
        out.sort(key=lambda d: -d["n_foto"])
        return out

    def assegna_persone(self, event_id, photo_id, codici):
        """La foto viene trovata con il selfie di queste persone. Sostituisce le assegnazioni precedenti."""
        self.sb.table("faces").delete().eq("photo_id", photo_id).eq("manuale", True).execute()
        if codici:
            self.sb.table("faces").insert([{"photo_id": photo_id, "event_id": event_id, "manuale": True,
                                            "embedding": "[" + ",".join(f"{x:.6f}" for x in c) + "]"} for c in codici]).execute()
        stato = "volti" if codici else "da_controllare"
        self.sb.table("photos").update({"stato": stato}).eq("id", photo_id).execute()
        return stato

    def link_temporanei(self, paths, secondi=3600):
        if not paths:
            return {}
        r = self.sb.storage.from_(BUCKET).create_signed_urls(paths, secondi)
        return {x.get("path"): x.get("signedURL") or x.get("signedUrl") for x in r}

    # ---------- prova ricerca (come la farà la pagina invitati) ----------
