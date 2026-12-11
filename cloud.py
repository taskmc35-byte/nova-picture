"""Nova Picture — collegamento a Supabase (progetto nova-picture, server UE)."""
import uuid
from supabase import create_client

SUPABASE_URL = "https://wvlwwknvycvbsiynkshv.supabase.co"
SUPABASE_KEY = "sb_publishable_wYbovAuBpPHHkG-oGLfaEg_wPE1RHTE"   # chiave pubblica: i permessi li decide il database
URL_INVITATI = "https://nova-picture.vercel.app/e/"              # pagina invitati (da pubblicare)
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

    def aggiorna_evento(self, event_id, **campi):
        return self.sb.table("events").update(campi).eq("id", event_id).execute().data

    def conteggi(self, event_id):
        foto = self.sb.table("photos").select("id", count="exact").eq("event_id", event_id).limit(1).execute().count or 0
        volti = self.sb.table("faces").select("id", count="exact").eq("event_id", event_id).limit(1).execute().count or 0
        def n(stato):
            return self.sb.table("photos").select("id", count="exact").eq("event_id", event_id).eq("stato", stato).limit(1).execute().count or 0
        return {"foto": foto, "volti": volti, "con_volti": n("volti"), "per_tutti": n("per_tutti"), "da_controllare": n("da_controllare")}

    def imposta_stato(self, event_id, photo_id, stato):
        alb = self.album_per_tutti(event_id) if stato == "per_tutti" else None
        return self.sb.table("photos").update({"stato": stato, "album_id": alb}).eq("id", photo_id).execute().data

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

    def foto(self, event_id):
        return self.sb.table("photos").select("id,thumb_path,album_id,width,height,stato,faces(count)").eq("event_id", event_id).order("created_at").execute().data

    def link_temporanei(self, paths, secondi=3600):
        if not paths:
            return {}
        r = self.sb.storage.from_(BUCKET).create_signed_urls(paths, secondi)
        return {x.get("path"): x.get("signedURL") or x.get("signedUrl") for x in r}

    # ---------- prova ricerca (come la farà la pagina invitati) ----------
    def cerca_volto(self, slug, codice, soglia=0.40):
        vec = "[" + ",".join(f"{x:.6f}" for x in codice) + "]"
        return self.sb.rpc("cerca_volto", {"p_slug": slug, "p_codice": vec, "p_soglia": soglia}).execute().data
