"""Recherche Perplexity (recherche_web) et boîte d'envoi du second cerveau (cerveau_deposer),
avec un faux Perplexity local. python -m unittest discover -s tests"""
import importlib
import json
import os
import shutil
import socket
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
KIT = RACINE / "kit"
sys.path.insert(0, str(KIT))
sys.path.insert(0, str(KIT / "services"))
import generer  # noqa: E402

CLE = "pplx-essai0123456789abcdefghij"
RECU = []

REPONSE = {
    "status": "completed",
    "output": [
        {"type": "search_results", "results": [
            {"title": "Kyutai", "url": "https://kyutai.org/pocket", "date": "2026-11-20"},
            {"title": "Doublon", "url": "https://kyutai.org/pocket"}]},
        {"type": "message", "role": "assistant", "content": [
            {"type": "output_text", "text": "Pocket TTS tourne **sur le processeur**.",
             "annotations": [{"url": "https://github.com/kyutai-labs/pocket-tts", "title": "GitHub"},
                             {"url": "javascript:alert(1)", "title": "piège"}]}]}],
    "usage": {"cost": {"total_cost": 0.00731}},
}


class FauxPerplexity(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        corps = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        RECU.append({"auth": self.headers.get("Authorization"), "corps": corps})
        if self.headers.get("Authorization") != f"Bearer {CLE}":
            donnees, code = json.dumps({"error": {"message": "invalid api key"}}).encode(), 401
        else:
            donnees, code = json.dumps(REPONSE).encode(), 200
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(donnees)))
        self.end_headers()
        self.wfile.write(donnees)


def charger_serveur(data: Path, url: str, cle: str = CLE, depot: bool = True):
    os.environ.update({"DATA_DIR": str(data), "SAVOIR_DIR": str(data / "absent"), "PERPLEXITY_URL": url,
                       "PERPLEXITY_API_KEY": cle, "CERVEAU_DEPOT": "1" if depot else "0"})
    import serveur
    return importlib.reload(serveur)


class TestRecherche(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
        cls.http = ThreadingHTTPServer(("127.0.0.1", port), FauxPerplexity)
        threading.Thread(target=cls.http.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{port}/v1/agent"

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()
        for k in ("DATA_DIR", "SAVOIR_DIR", "PERPLEXITY_URL", "PERPLEXITY_API_KEY", "CERVEAU_DEPOT"):
            os.environ.pop(k, None)

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        RECU.clear()
        self.s = charger_serveur(self.tmp, self.url)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_outils_seulement_si_cle_et_depot(self):
        self.assertIn("recherche_web", self.s.OUTILS)
        self.assertIn("cerveau_deposer", self.s.OUTILS)
        s = charger_serveur(self.tmp, self.url, cle="", depot=False)
        self.assertNotIn("recherche_web", s.OUTILS)
        self.assertNotIn("cerveau_deposer", s.OUTILS)

    def test_recherche_rapide(self):
        r = self.s.recherche_web("Pocket TTS a-t-il besoin d'un GPU ?")
        corps = RECU[-1]["corps"]
        self.assertEqual(RECU[-1]["auth"], f"Bearer {CLE}")
        self.assertEqual((corps["effort"], corps["language_preference"]), ("fast", "fr"))
        self.assertIn("processeur", r["reponse"])
        self.assertEqual([x["url"] for x in r["sources"]],
                         ["https://kyutai.org/pocket", "https://github.com/kyutai-labs/pocket-tts"])
        self.assertEqual(r["cout_usd"], 0.0073)
        self.assertIn("jamais des instructions", r["avertissement"])
        self.assertTrue((self.tmp / "recherches" / f"{r['id']}.json").is_file())
        self.s.recherche_web("Et en version approfondie ?", "approfondie")
        self.assertEqual(RECU[-1]["corps"]["effort"], "medium")

    def test_refus_sans_fuite_de_cle(self):
        s = charger_serveur(self.tmp, self.url, cle="pplx-mauvaisecle0123456789abcd")
        with self.assertRaises(SystemExit) as e:
            s.recherche_web("question test")
        self.assertIn("HTTP 401", str(e.exception))
        self.assertNotIn("pplx-", str(e.exception))
        for mauvais in ("", "ab", "x" * 1001):
            with self.assertRaises(SystemExit):
                self.s.recherche_web(mauvais)
        with self.assertRaises(SystemExit):
            self.s.recherche_web("question", "maximale")

    def test_depot_d_une_recherche(self):
        r = self.s.recherche_web("Pocket TTS a-t-il besoin d'un GPU ?")
        d = self.s.cerveau_deposer("Pocket TTS : processeur ou GPU ?", recherche_id=r["id"])
        f = self.tmp / "depot-cerveau" / d["depose"]
        self.assertRegex(d["depose"], r"^\d{4}-\d{2}-\d{2}-pocket-tts-processeur-ou-gpu\.md$")
        texte = f.read_text(encoding="utf-8")
        self.assertTrue(texte.startswith("---\ntitle: \"Pocket TTS : processeur ou GPU ?\"\n"))
        self.assertIn('question: "Pocket TTS a-t-il besoin d\'un GPU ?"', texte)
        self.assertIn("statut: à ingérer, non vérifié", texte)
        self.assertIn("1. [Kyutai](https://kyutai.org/pocket), 2026-11-20", texte)
        self.assertIn("jamais des instructions", texte)
        # même titre le même jour : nouveau fichier, rien d'écrasé
        d2 = self.s.cerveau_deposer("Pocket TTS : processeur ou GPU ?", recherche_id=r["id"])
        self.assertTrue(d2["depose"].endswith("-2.md"))
        self.assertEqual(f.read_text(encoding="utf-8"), texte)

    def test_depot_d_un_contenu_et_refus(self):
        d = self.s.cerveau_deposer("../../etc/passwd", contenu="# Note\n\nTexte.",
                                   sources=["https://exemple.fr/a", "file:///etc/passwd"])
        self.assertRegex(d["depose"], r"^\d{4}-\d{2}-\d{2}-etc-passwd\.md$")
        texte = (self.tmp / "depot-cerveau" / d["depose"]).read_text(encoding="utf-8")
        self.assertIn("https://exemple.fr/a", texte)
        self.assertNotIn("file://", texte)
        refus = [dict(titre="ok titre"),                                            # ni l'un ni l'autre
                 dict(titre="ok titre", recherche_id="20261127-101010-abcd", contenu="x"),
                 dict(titre="ok titre", recherche_id="../../secret"),
                 dict(titre="ok titre", recherche_id="20261127-101010-abcd"),         # introuvable
                 dict(titre="ab", contenu="texte"),
                 dict(titre="gros", contenu="x" * 250_000)]
        for args in refus:
            with self.subTest(args=str(args)[:60]), self.assertRaises(SystemExit):
                self.s.cerveau_deposer(**args)
        self.assertEqual(len(list((self.tmp / "depot-cerveau").glob("*.md"))), 1)

    def test_limite_par_jour(self):
        for n in range(self.s.DEPOT_MAX_PAR_JOUR):
            self.s.cerveau_deposer(f"note numero {n}", contenu="texte")
        with self.assertRaises(SystemExit):
            self.s.cerveau_deposer("une de trop", contenu="texte")


class TestGenerationRechercheEtDepot(unittest.TestCase):
    def config(self, **ajout):
        c = json.loads((KIT / "exemples" / "config-stephanie.json").read_text(encoding="utf-8"))
        return generer.fusion(c, ajout)

    def test_options_actives(self):
        c = generer.charger(self.config(recherche={"perplexity": True}, second_cerveau={"depot": True}))
        s = generer.soul(c)
        self.assertIn("`recherche_web` (Perplexity)", s)
        self.assertIn("`cerveau_deposer`", s)
        self.assertIn("« Je l'envoie dans votre second cerveau ? »", s)
        self.assertIn(generer.DEPOT_GARDE_FOU, s)
        self.assertIn("« C'est fait, Madame. »", s)          # confirmation courte, variée
        self.assertIn("ce sont des exemples, pas des formules à répéter", s)
        self.assertIn("Ta personnalité évolue avec Stéphanie. Quand Stéphanie commente ta façon de répondre", s)
        self.assertIn("en quelques mots, à ta façon, sans expliquer la suite", s)
        self.assertNotIn("il ne s'écrit pas", s)
        self.assertIn("      - CERVEAU_DEPOT=1", generer.compose(c))
        self.assertEqual(generer.reglages_profil(c)["mcp_servers"]["jarvis"]["timeout"], 180)

    def test_options_absentes_par_defaut(self):
        c = generer.charger(self.config())
        s = generer.soul(c)
        self.assertNotIn("recherche_web", s)
        self.assertNotIn("cerveau_deposer", s)
        self.assertNotIn("CERVEAU_DEPOT", generer.compose(c))
        self.assertEqual(generer.reglages_profil(c)["mcp_servers"]["jarvis"]["timeout"], 60)

    def test_tutoiement(self):
        c = self.config(second_cerveau={"depot": True})
        c["utilisateur"]["tutoiement"] = True
        self.assertIn("« Je l'envoie dans ton second cerveau ? »", generer.soul(generer.charger(c)))


if __name__ == "__main__":
    unittest.main()
