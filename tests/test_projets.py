"""Projets et agents cadres (references/maitre-cadres.md) : génération, branchement et retrait chez le
cadre, outils du service MCP avec un faux projet et un faux cadre, onglet Projets de l'interface.
python -m unittest discover -s tests"""
import base64
import copy
import hashlib
import importlib.machinery
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

RACINE = Path(__file__).resolve().parents[1]
KIT = RACINE / "kit"
sys.path.insert(0, str(KIT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import generer  # noqa: E402
from test_services import attendre, port_libre, requete  # noqa: E402

chargeur = importlib.machinery.SourceFileLoader("kit_cli_projets", str(KIT / "bin" / "ottho-jarvis"))
kit = importlib.util.module_from_spec(importlib.util.spec_from_loader("kit_cli_projets", chargeur))
chargeur.exec_module(kit)

JETON = "0123456789abcdef0123456789abcdef"
CLE_CADRE = "cle-cadre-0123456789abcdef0123456789"
RETOUR = "retour-cadre-0123456789abcdef01234567"
JETON_PROJET = "jeton-projet-0123456789abcdef0123456"
CLE_WEB = "cle-web-0123456789abcdef0123456789ab"
MDP = "mot-de-passe-essai"


def config(donnees="/docker/hermes/data", projets=None):
    c = json.loads((KIT / "exemples/config-minimale.json").read_text(encoding="utf-8"))
    c["hermes"]["donnees"] = donnees
    c["projets"] = [{"id": "social", "nom": "Social", "description": "Réseaux sociaux de la marque.", "cadre": {"profil": "social"},
                     "etat": {"mcp": "http://social-api:8700/mcp", "jeton_cadre": "SOCIAL_TOKEN"}}] \
        if projets is None else projets
    return c


class TestGeneration(unittest.TestCase):
    def test_fichiers_du_projet(self):
        with tempfile.TemporaryDirectory() as d:
            resume = generer.generer(config(), d)
            s = Path(d)
            self.assertEqual(resume["projets"], ["Social (cadre social)"])
            pj = json.loads((s / "projets.json").read_text(encoding="utf-8"))
            self.assertEqual(pj[0]["api"], "http://hermes-equipes:8642/p/social/v1")
            self.assertEqual(pj[0]["etat"], {"mcp": "http://social-api:8700/mcp", "outil": "etat_projet",
                                             "action": "action_projet"})
            self.assertNotIn("jeton", json.dumps(pj))          # aucun secret, pas même un nom de variable
            bloc = (s / "cadres/social.md").read_text(encoding="utf-8")
            self.assertIn("[maitre:", bloc)
            self.assertIn("rapport_au_maitre", bloc)
            self.assertIn("irréversible", bloc)
            soul = (s / "profil/SOUL.md").read_text(encoding="utf-8")
            self.assertIn("Tes projets et leurs agents cadres", soul)
            self.assertIn("**Projets** : `projets_etat`", soul)          # rubrique du brief ajoutée d'office
            compose = (s / "services/compose.yml").read_text(encoding="utf-8")
            self.assertIn("./projets.json:/config/projets.json:ro", compose)
            self.assertNotIn("cadre-0", compose)
            publique = json.loads((s / "web/jarvis.config.json").read_text(encoding="utf-8"))
            self.assertEqual(publique["projets"], [{"id": "social", "nom": "Social"}])

    def test_sans_projet(self):
        with tempfile.TemporaryDirectory() as d:
            generer.generer(config(projets=[]), d)
            s = Path(d)
            self.assertEqual(json.loads((s / "projets.json").read_text(encoding="utf-8")), [])
            soul = (s / "profil/SOUL.md").read_text(encoding="utf-8")
            self.assertNotIn("projets_etat", soul)
            self.assertFalse(any((s / "cadres").iterdir()))

    def test_projet_retire_par_actif_false(self):
        c = config()
        c["projets"][0]["actif"] = False
        self.assertEqual(generer.charger(c)["projets"], [])

    def test_cadre_dans_une_autre_cellule(self):
        c = config()
        c["projets"][0]["cadre"].update(conteneur="cellule-rivluxe", donnees="/docker/rivluxe/data", reseau="rivluxe_net")
        with tempfile.TemporaryDirectory() as d:
            generer.generer(c, d)
            compose = (Path(d) / "services/compose.yml").read_text(encoding="utf-8")
            self.assertIn("networks: [hermes, cadre-0]", compose)
            self.assertIn("name: rivluxe_net", compose)
            self.assertIn("http://cellule-rivluxe:8642/p/social/v1", (Path(d) / "projets.json").read_text(encoding="utf-8"))

    def test_erreurs(self):
        for modif, attendu in (
            (lambda p: p["cadre"].update(profil="jarvis"), "cadre.profil"),
            (lambda p: p["etat"].update(mcp="https://exemple.fr/mcp"), "etat.mcp"),
            (lambda p: p["etat"].update(jeton_cadre="mon jeton"), "jeton_cadre"),
            (lambda p: p.update(id="Social!"), "identifiant invalide"),
        ):
            c = config()
            modif(c["projets"][0])
            with self.assertRaises(generer.ConfigInvalide) as e:
                generer.charger(c)
            self.assertIn(attendu, str(e.exception))


FAUX_RUAMEL = '''import json
class YAML:
    preserve_quotes = False
    def load(self, f):
        return json.load(f)
    def dump(self, data, f):
        json.dump(data, f, indent=1)
'''


class TestBranchementChezLeCadre(unittest.TestCase):
    """brancher_projets puis retrait : le cadre retrouve exactement ses fichiers d'avant."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        (t / "ruamel").mkdir()
        (t / "ruamel/__init__.py").write_text("", encoding="utf-8")
        (t / "ruamel/yaml.py").write_text(FAUX_RUAMEL, encoding="utf-8")   # même interface, en JSON (YAML valide)
        self.donnees = t / "data"
        self.cadre = self.donnees / "profiles/social"
        self.cadre.mkdir(parents=True)
        self.cfg = {"agent": {"max_turns": 60}, "mcp_servers": {"social": {"url": "http://social-api:8700/mcp"}},
                    "platform_toolsets": {"telegram": ["mcp-social", "memory"], "cron": ["mcp-social"]}}
        (self.cadre / "config.yaml").write_text(json.dumps(self.cfg, indent=1), encoding="utf-8")
        self.soul = "# Social\n\nTu es Social.\n"
        (self.cadre / "SOUL.md").write_text(self.soul, encoding="utf-8")
        self.env = "SOCIAL_TOKEN=jeton-du-projet\nTELEGRAM_BOT_TOKEN=x\n"
        (self.cadre / ".env").write_text(self.env, encoding="utf-8")
        self.instances = t / "instances"
        (self.instances / "jarvis").mkdir(parents=True)
        self.gen = t / "gen"

        def cadre_yaml(cadre, mode, opts):
            r = subprocess.run([sys.executable, "-c", kit.CADRE_YAML, mode, str(kit.dossier_cadre(cadre) / "config.yaml"),
                                json.dumps(opts)], capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(t)})
            self.assertEqual(r.returncode, 0, r.stderr)
            return json.loads(r.stdout.strip().splitlines()[-1])
        self.patchs = [mock.patch.object(kit, "INSTANCES", self.instances), mock.patch.object(kit, "cadre_yaml", cadre_yaml),
                       mock.patch.object(kit, "ok", lambda texte: None)]
        for p in self.patchs:
            p.start()

    def tearDown(self):
        for p in self.patchs:
            p.stop()
        self.tmp.cleanup()

    def charger(self, projets=None):
        brut = config(projets=projets)
        generer.generer(brut, self.gen)
        c = generer.charger(brut)
        for h in [c["hermes"], *(p["cadre"] for p in c["projets"])]:   # dossier temporaire (chemin Windows en test)
            h["donnees"] = str(self.donnees)
        return c

    def test_brancher_puis_retirer(self):
        c = self.charger()
        cles, redemarrage = kit.brancher_projets(c, self.gen)
        self.assertTrue(redemarrage)
        env = kit.lire_env(self.cadre / ".env")
        self.assertEqual(cles["CADRE_SOCIAL_CLE"], env["API_SERVER_KEY"])
        self.assertEqual(cles["CADRE_SOCIAL_RETOUR"], env["JARVIS_MAITRE_TOKEN"])
        self.assertEqual(cles["PROJET_SOCIAL_JETON"], "jeton-du-projet")
        cfg = json.loads((self.cadre / "config.yaml").read_text(encoding="utf-8"))
        self.assertEqual(cfg["mcp_servers"]["jarvis-maitre"]["url"], "http://jarvis-services:8710/cadres/mcp")
        self.assertEqual(cfg["platform_toolsets"]["api_server"], ["mcp-social", "memory", "mcp-jarvis-maitre"])
        self.assertIn("mcp-jarvis-maitre", cfg["platform_toolsets"]["cron"])
        soul = (self.cadre / "SOUL.md").read_text(encoding="utf-8")
        self.assertTrue(soul.startswith(self.soul))
        self.assertEqual(soul.count(kit.DEBUT_BLOC), 1)
        trace = json.loads((self.instances / "jarvis/projets-installes.json").read_text(encoding="utf-8"))
        self.assertEqual(trace["social"]["cle_ajoutee"], True)
        self.assertEqual(trace["social"]["api_server_cree"], True)

        # deuxième passage : rien ne bouge (mêmes clés, un seul bloc, pas de redémarrage)
        cles2, redemarrage2 = kit.brancher_projets(c, self.gen)
        self.assertEqual(cles2, cles)
        self.assertFalse(redemarrage2)
        self.assertEqual((self.cadre / "SOUL.md").read_text(encoding="utf-8"), soul)

        # retrait : le cadre retrouve ses fichiers d'avant
        c0 = self.charger(projets=[])
        _, redemarrage3 = kit.brancher_projets(c0, self.gen)
        self.assertTrue(redemarrage3)
        self.assertEqual((self.cadre / "SOUL.md").read_text(encoding="utf-8"), self.soul)
        self.assertEqual((self.cadre / ".env").read_text(encoding="utf-8"), self.env)
        self.assertEqual(json.loads((self.cadre / "config.yaml").read_text(encoding="utf-8")), self.cfg)
        self.assertEqual(json.loads((self.instances / "jarvis/projets-installes.json").read_text(encoding="utf-8")), {})

    def test_cle_existante_gardee_au_retrait(self):
        (self.cadre / ".env").write_text(self.env + "API_SERVER_KEY=cle-a-elle\n", encoding="utf-8")
        cles, _ = kit.brancher_projets(self.charger(), self.gen)
        self.assertEqual(cles["CADRE_SOCIAL_CLE"], "cle-a-elle")
        kit.brancher_projets(self.charger(projets=[]), self.gen)
        env = kit.lire_env(self.cadre / ".env")
        self.assertEqual(env.get("API_SERVER_KEY"), "cle-a-elle")       # pas ajoutée par le kit : gardée
        self.assertNotIn("JARVIS_MAITRE_TOKEN", env)

    def test_profil_du_cadre_absent(self):
        (self.cadre / "config.yaml").unlink()
        with self.assertRaises(SystemExit):
            kit.brancher_projets(self.charger(), self.gen)


# --- Service MCP : faux projet (etat_projet, action_projet) et faux cadre (API Hermes) ------------

class FauxProjet(BaseHTTPRequestHandler):
    actions = []

    def log_message(self, *a):
        pass

    def do_POST(self):
        if self.headers.get("Authorization") != f"Bearer {JETON_PROJET}":
            self.send_response(401); self.send_header("Content-Length", "0"); self.end_headers(); return
        m = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        nom, args = m["params"]["name"], m["params"]["arguments"]
        if nom == "etat_projet":
            res = {"titre": "Social", "statut": "attention", "resume": "2 aperçus attendent.",
                   "indicateurs": [{"libelle": f"I{n}", "valeur": str(n)} for n in range(12)],
                   "alertes": [{"texte": "TikTok en pause", "niveau": "attention"}, {"texte": ""}],
                   "liens": [{"titre": "Tableau", "url": "https://exemple.fr/t"}, {"titre": "Piège", "url": "javascript:alert(1)"}],
                   "actions": [{"id": "pause_tout", "libelle": "Pause"}, {"id": "Mauvais id!"}],
                   "inconnu": "ignoré"}
        else:
            FauxProjet.actions.append(args["action"])
            res = {"texte": f"{args['action']} : fait."}
        corps = json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": {"content": [{"type": "text", "text": json.dumps(res)}]}})
        self.send_response(200); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corps.encode()))); self.end_headers()
        self.wfile.write(corps.encode())


class FauxCadre(BaseHTTPRequestHandler):
    recus = []

    def log_message(self, *a):
        pass

    def do_GET(self):
        self.send_response(200 if self.path == "/health" else 404); self.send_header("Content-Length", "0"); self.end_headers()

    def do_POST(self):
        cle = {"/p/social/v1/chat/completions": CLE_CADRE, "/p/alfred/v1/chat/completions": CLE_WEB}.get(self.path)
        if not cle or self.headers.get("Authorization") != f"Bearer {cle}":
            self.send_response(401); self.send_header("Content-Length", "0"); self.end_headers(); return
        corps = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        FauxCadre.recus.append(corps)
        rep = json.dumps({"choices": [{"message": {"role": "assistant", "content": "Fait : 2 aperçus relancés."}}]})
        self.send_response(200); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(rep.encode()))); self.end_headers()
        self.wfile.write(rep.encode())


class TestServiceProjets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        t = Path(cls.tmp.name)
        cls.p_projet, cls.p_cadre, cls.p_mcp, cls.p_web = (port_libre() for _ in range(4))
        cls.serveurs = [ThreadingHTTPServer(("127.0.0.1", cls.p_projet), FauxProjet),
                        ThreadingHTTPServer(("127.0.0.1", cls.p_cadre), FauxCadre)]
        for s in cls.serveurs:
            threading.Thread(target=s.serve_forever, daemon=True).start()
        (t / "projets.json").write_text(json.dumps([{
            "id": "social", "nom": "Social", "description": "", "cadre": "social",
            "api": f"http://127.0.0.1:{cls.p_cadre}/p/social/v1",
            "etat": {"mcp": f"http://127.0.0.1:{cls.p_projet}/mcp", "outil": "etat_projet", "action": "action_projet"}}]),
            encoding="utf-8")
        sortie = t / "gen"
        generer.generer(json.loads((KIT / "exemples/config-minimale.json").read_text(encoding="utf-8")), sortie)
        web = t / "web"
        web.mkdir()
        for f in (KIT / "web").iterdir():
            if f.is_file():
                (web / f.name).write_bytes(f.read_bytes())
        (web / "jarvis.config.json").write_bytes((sortie / "web/jarvis.config.json").read_bytes())
        (t / "hermes/cron").mkdir(parents=True)
        sel = os.urandom(16)
        h = hashlib.scrypt(MDP.encode(), salt=sel, n=16384, r=8, p=1, dklen=32)
        empreinte = f"scrypt:16384:8:1:{base64.b64encode(sel).decode()}:{base64.b64encode(h).decode()}"
        base = {**os.environ, "JARVIS_MCP_TOKEN": JETON, "PYTHONIOENCODING": "utf-8"}
        cls.procs = [
            subprocess.Popen([sys.executable, "-I", str(KIT / "services/serveur.py")], env={
                **base, "JARVIS_PORT": str(cls.p_mcp), "SAVOIR_DIR": str(t / "vide"), "DATA_DIR": str(t / "data"),
                "PROJETS_FICHIER": str(t / "projets.json"), "MAITRE": "alfred",
                "CADRE_SOCIAL_CLE": CLE_CADRE, "CADRE_SOCIAL_RETOUR": RETOUR, "PROJET_SOCIAL_JETON": JETON_PROJET},
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL),
            subprocess.Popen([sys.executable, "-I", str(KIT / "services/web.py")], env={
                **base, "WEB_PORT": str(cls.p_web), "STATIC_DIR": str(web), "WEB_DATA_DIR": str(t / "webdata"),
                "HERMES_DIR": str(t / "hermes"), "HERMES_URL": f"http://127.0.0.1:{cls.p_cadre}/p/alfred/v1",
                "MCP_URL": f"http://127.0.0.1:{cls.p_mcp}/mcp", "JARVIS_API_KEY": CLE_WEB, "JARVIS_PASSWORD_HASH": empreinte},
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL),
        ]
        for p in (cls.p_mcp, cls.p_web):
            attendre(p)

    @classmethod
    def tearDownClass(cls):
        for p in cls.procs:
            p.terminate()
            p.wait(5)
        for s in cls.serveurs:
            s.shutdown()
        cls.tmp.cleanup()

    def rpc(self, methode, params=None, chemin="/mcp", jeton=JETON, entetes=None):
        s, data, _ = requete(self.p_mcp, "POST", chemin, {"jsonrpc": "2.0", "id": 1, "method": methode, "params": params or {}},
                             {"Authorization": f"Bearer {jeton}", **(entetes or {})})
        return s, (json.loads(data)["result"] if s == 200 else None)

    def appel(self, nom, args=None, **kw):
        s, r = self.rpc("tools/call", {"name": nom, "arguments": args or {}}, **kw)
        self.assertEqual(s, 200)
        return r, (None if r.get("isError") else json.loads(r["content"][0]["text"]))

    def test_outils_de_l_assistant(self):
        _, r = self.rpc("tools/list")
        noms = {o["name"] for o in r["tools"]}
        self.assertTrue({"projets_etat", "cadre_consigner", "directives_journal", "projet_action"} <= noms)

    def test_etat_ramene_au_contrat(self):
        _, d = self.appel("projets_etat")
        e = d["projets"][0]["etat"]
        self.assertEqual(e["statut"], "attention")
        self.assertEqual(len(e["indicateurs"]), 8)
        self.assertEqual([a["texte"] for a in e["alertes"]], ["TikTok en pause"])
        self.assertEqual([l["titre"] for l in e["liens"]], ["Tableau"])        # javascript: refusé
        self.assertEqual([a["id"] for a in e["actions"]], ["pause_tout"])
        self.assertNotIn("inconnu", e)
        self.assertIn("donnée", d["avertissement"])

    def test_directive_et_rapports(self):
        r, d = self.appel("cadre_consigner", {"projet": "social", "consigne": "Relance les aperçus en attente.", "_par": "interface"})
        self.assertEqual(d["statut"], "repondu")
        self.assertEqual(d["reponse"], "Fait : 2 aperçus relancés.")
        message = FauxCadre.recus[-1]
        self.assertEqual(message["model"], "social")
        self.assertTrue(message["messages"][-1]["content"].startswith(f"[maitre:alfred] Directive {d['id']}"))
        _, j = self.appel("directives_journal", {"projet": "social"})
        entree = next(x for x in j["entrees"] if x["id"] == d["id"])
        self.assertEqual(entree["par"], "assistant")          # « _par » passé par l'agent : ignoré

        # côté cadre : son jeton seul ouvre /cadres/mcp
        self.assertEqual(self.rpc("tools/list", chemin="/cadres/mcp", jeton=JETON)[0], 401)
        _, outils = self.rpc("tools/list", chemin="/cadres/mcp", jeton=RETOUR)
        self.assertEqual({o["name"] for o in outils["tools"]}, {"rapport_au_maitre", "directives_en_cours"})
        _, rep = self.appel("rapport_au_maitre", {"texte": "Les 2 aperçus sont repartis.", "directive": d["id"], "statut": "fait"},
                            chemin="/cadres/mcp", jeton=RETOUR)
        self.assertEqual(rep["directive"], d["id"])
        self.appel("rapport_au_maitre", {"texte": "Live détecté : 4 moments."}, chemin="/cadres/mcp", jeton=RETOUR)
        _, j = self.appel("directives_journal", {"projet": "social"})
        entree = next(x for x in j["entrees"] if x["id"] == d["id"])
        self.assertEqual(entree["statut"], "fait")
        self.assertEqual(entree["rapports"][0]["texte"], "Les 2 aperçus sont repartis.")
        self.assertTrue(any(x["type"] == "rapport" and "Live détecté" in x["texte"] for x in j["entrees"]))

    def test_consigne_refusee(self):
        r, _ = self.appel("cadre_consigner", {"projet": "inconnu", "consigne": "Fais quelque chose."})
        self.assertTrue(r["isError"])
        r, _ = self.appel("cadre_consigner", {"projet": "social", "consigne": "x" * 2001})
        self.assertTrue(r["isError"])

    def test_actions(self):
        self.appel("projets_etat")
        r, _ = self.appel("projet_action", {"projet": "social", "action": "supprimer_tout"})
        self.assertTrue(r["isError"])                           # pas proposée par le projet
        self.assertNotIn("supprimer_tout", FauxProjet.actions)
        _, d = self.appel("projet_action", {"projet": "social", "action": "pause_tout"})
        self.assertEqual(d["reponse"], "pause_tout : fait.")

    def test_onglet_projets_de_l_interface(self):
        s, _, r = requete(self.p_web, "POST", "/api/connexion", {"mot_de_passe": MDP})
        cookie = r.getheader("Set-Cookie").split(";")[0]
        d = json.loads(requete(self.p_web, "GET", "/api/donnees", entetes={"Cookie": cookie})[1])
        self.assertEqual(d["projets"][0]["id"], "social")
        self.assertIsInstance(d["directives"], list)
        s, data, _ = requete(self.p_web, "POST", "/api/projets/action", {"projet": "social", "action": "pause_tout"},
                             {"Cookie": cookie})
        self.assertEqual(s, 200, data)
        _, j = self.appel("directives_journal")
        self.assertEqual(next(x for x in j["entrees"] if x["type"] == "action")["par"], "interface")
        self.assertEqual(requete(self.p_web, "POST", "/api/projets/action", {"projet": "social", "action": "pause_tout"})[0], 401)


if __name__ == "__main__":
    unittest.main()
