"""Boutons Retenir / Oublier des souvenirs en attente : l'interface dépose une demande, l'hôte
(decisions-memoire) l'applique avec le code d'Hermes, simulé ici. Sans Docker.
python -m unittest discover -s tests"""
import importlib.machinery
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "kit" / "services"))
os.environ.setdefault("WEB_DATA_DIR", tempfile.gettempdir())
import web  # noqa: E402

chargeur = importlib.machinery.SourceFileLoader("kit_cli_memoire", str(RACINE / "kit" / "bin" / "ottho-jarvis"))
spec = importlib.util.spec_from_loader("kit_cli_memoire", chargeur)
kit = importlib.util.module_from_spec(spec)
chargeur.exec_module(kit)

ID = "1e20caa7"
EN_ATTENTE = {"id": ID, "subsystem": "memory", "summary": "apply 1 op(s)",
              "payload": {"action": "batch", "target": "user",
                          "operations": [{"action": "add", "content": "Stéphanie préfère le café sans sucre."}]}}


class TestMemoire(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        racine = Path(self.tmp.name)
        self.instances = racine / "instances"
        self.web_dir = self.instances / "jarvis" / "data" / "web"
        (self.web_dir / "decisions").mkdir(parents=True)
        (self.web_dir / "decisions-resultats").mkdir()
        self.pending = racine / "hermes" / "pending" / "memory"
        self.pending.mkdir(parents=True)
        (self.pending / f"{ID}.json").write_text(json.dumps(EN_ATTENTE), encoding="utf-8")
        (self.pending / "piege.json").write_text(json.dumps(EN_ATTENTE), encoding="utf-8")
        self.avant = {k: getattr(web, k) for k in ("DONNEES", "HERMES", "DECISIONS", "RESULTATS", "ATTENTE_DECISION")}
        web.DONNEES, web.HERMES = self.web_dir, racine / "hermes"
        web.DECISIONS, web.RESULTATS = self.web_dir / "decisions", self.web_dir / "decisions-resultats"
        web.ATTENTE_DECISION = 5
        self.appels = []

    def tearDown(self):
        for k, v in self.avant.items():
            setattr(web, k, v)
        self.tmp.cleanup()

    def faux_hermes(self, sortie):
        def hermes(c, *args, check=True, entree=None):
            self.appels.append(args)
            return subprocess.CompletedProcess(args, 0, json.dumps(sortie) + "\n", "")
        return hermes

    def traiter(self, sortie):
        with mock.patch.object(kit, "INSTANCES", self.instances), \
             mock.patch.object(kit, "config_instance", lambda p: {"hermes": {"profil": "jarvis"}}), \
             mock.patch.object(kit, "proprietaire", lambda p: (0, 0)), \
             mock.patch.object(kit, "hermes", self.faux_hermes(sortie)):
            kit.decisions_memoire("jarvis")

    def hote_en_fond(self, sortie):
        """L'unité systemd : traite la demande dès qu'elle arrive."""
        def boucle():
            for _ in range(50):
                if any((self.web_dir / "decisions").iterdir()):
                    self.traiter(sortie)
                    return
                time.sleep(0.05)
        t = threading.Thread(target=boucle, daemon=True)
        t.start()
        return t

    def test_liste_avec_identifiants(self):
        _, attente = web.memoire()
        self.assertEqual(attente, [{"id": ID, "texte": "Stéphanie préfère le café sans sucre."}])   # « piege » écarté

    def test_retenir_de_bout_en_bout(self):
        t = self.hote_en_fond({"ok": True, "absent": False, "message": "Approved 1 memory write(s)."})
        r = web.decider_memoire(ID, "retenir")
        t.join()
        self.assertEqual(r, {"ok": True, "message": "Retenu."})
        args = self.appels[0]
        self.assertEqual(args[0], kit.PYTHON_HERMES)
        self.assertEqual(args[3:], ("/opt/data/profiles/jarvis", "approve", ID))
        self.assertEqual(list((self.web_dir / "decisions").iterdir()), [])          # dossier vidé
        self.assertEqual(list((self.web_dir / "decisions-resultats").iterdir()), [])  # réponse lue

    def test_oublier_et_refus_d_hermes(self):
        t = self.hote_en_fond({"ok": False, "absent": False, "message": "Memory full"})
        r = web.decider_memoire(ID, "oublier")
        t.join()
        self.assertFalse(r["ok"])
        self.assertIn("Memory full", r["message"])
        self.assertEqual(self.appels[0][4], "reject")

    def test_refus_cote_interface(self):
        for id_, decision in (("../../etc", "retenir"), (ID, "valider"), ("", "retenir")):
            with self.subTest(id_=id_), self.assertRaises(ValueError):
                web.decider_memoire(id_, decision)
        with self.assertRaises(LookupError):
            web.decider_memoire("abcdef12", "retenir")
        web.DECISIONS = self.web_dir / "absent"
        with self.assertRaises(RuntimeError):
            web.decider_memoire(ID, "retenir")

    def test_demandes_douteuses_mises_de_cote(self):
        d = self.web_dir / "decisions"
        (d / "1795809283409-0011aabb.json").write_text(json.dumps({"id": "../x", "decision": "retenir"}), encoding="utf-8")
        (d / "nimporte.json").write_text("{}", encoding="utf-8")
        (d / "1795809283410-0011aabc.json").write_text("x" * 900, encoding="utf-8")
        (d / "1795809283411-0011aabd.json").mkdir()
        self.traiter({"ok": True})
        self.assertEqual(self.appels, [])                                     # Hermes jamais appelé
        self.assertEqual(list(d.iterdir()), [])                               # file vide : pas de boucle systemd
        self.assertEqual(len(list((self.web_dir / "decisions-rejetees").iterdir())), 4)   # rien supprimé

    def test_generation_soul(self):
        sys.path.insert(0, str(RACINE / "kit"))
        import generer
        c = generer.charger(str(RACINE / "kit" / "exemples" / "config-stephanie.json"))
        s = generer.soul(c)
        self.assertIn("bouton « Retenir » dans l'onglet J.A.R.V.I.S. de l'interface", s)
        self.assertIn("tu ne peux pas valider à sa place", s)


if __name__ == "__main__":
    unittest.main()
