#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Moteur du jeu : La Tour d'Ombre. Lit l'état du dépôt Git pour valider les épreuves."""
import os, sys, json, hashlib, subprocess, re, shutil, tempfile, glob

ENGINE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(ENGINE)
TOUR = os.path.join(ROOT, "tour")
CIT = os.path.join(ROOT, "citadelle.git")
sys.path.insert(0, ENGINE)
from quests import Q, LEVELS, by_id, BOSS_ARTEFACTS, ARTEFACT_NOMS
from rooms import ROOMS

DATA = json.load(open(os.path.join(ENGINE, "data.json"))) if os.path.exists(os.path.join(ENGINE, "data.json")) else {}
PROG = os.path.join(TOUR, ".git", "jeu-progress.json")


def g(*a, cwd=None, env=None, inp=None):
    e = dict(os.environ)
    e["GIT_PAGER"] = "cat"
    e["LC_ALL"] = "C.UTF-8"
    e.update(env or {})
    p = subprocess.run(["git", *a], cwd=cwd or TOUR, capture_output=True, text=True, env=e, input=inp)
    return p.returncode, p.stdout.strip(), p.stderr.strip()


def has(path, ref="HEAD", cwd=None):
    return g("cat-file", "-e", f"{ref}:{path}", cwd=cwd)[0] == 0


def sha256(s):
    return hashlib.sha256(s.strip().lower().encode()).hexdigest()


def load():
    if os.path.exists(PROG):
        return json.load(open(PROG))
    return {"done": [], "answers": []}


def save(p):
    json.dump(p, open(PROG, "w"))


def flag(i):
    return os.path.join(TOUR, ".git", f"jeu-scene-{i}")


def need_scene(i):
    if not os.path.exists(flag(i)):
        return False, f"Lance d'abord la scène : ./jeu scene {i}"
    return True, ""


# ---------------------------------------------------------------- vérifications
def c_1_2():
    if not has("inventaire/lanterne.txt"):
        return False, "Le fichier inventaire/lanterne.txt n'est pas encore dans le dernier commit."
    if not g("show", "HEAD:inventaire/lanterne.txt")[1].strip():
        return False, "Le fichier est vide : écris quelques mots dans la lanterne."
    return True, "La lanterne est gravée dans l'histoire."


def c_1_4():
    ok, m = need_scene("1.4")
    if not ok:
        return ok, m
    if g("status", "--porcelain", "--", "salles/hall/registre.md")[1]:
        return False, "Le registre est encore différent de la dernière version enregistrée."
    return True, "Le registre est restauré."


def c_1_5():
    ok, m = need_scene("1.5")
    if not ok:
        return ok, m
    if not glob.glob(os.path.join(TOUR, "*.tmp")):
        return False, "Les fichiers .tmp ont disparu : il fallait les ignorer, pas les supprimer."
    if not has(".gitignore"):
        return False, "Ta règle .gitignore n'est pas encore enregistrée (commit)."
    if g("status", "--porcelain")[1]:
        return False, "git status n'est pas propre : " + g("status", "--porcelain")[1].replace("\n", " | ")
    return True, "La poussière est ignorée, le registre est propre."


def c_2_2():
    if g("rev-parse", "--verify", "-q", "refs/heads/galerie")[0] != 0:
        return False, "La branche galerie n'existe pas."
    if not g("log", "galerie", "--format=%H", "--", "salles/galerie/torche.md")[1]:
        return False, "Aucun commit de la branche galerie ne contient salles/galerie/torche.md."
    if g("symbolic-ref", "--short", "-q", "HEAD")[1] != "main":
        return False, "Reviens sur main (git switch main) pour la suite."
    return True, "La galerie est ouverte et éclairée."


def c_2_3():
    if not has("inventaire/epee.txt", "main"):
        return False, "L'épée n'est pas dans l'inventaire de main."
    if g("merge-base", "--is-ancestor", "armurerie", "main")[0] != 0:
        return False, "La branche armurerie n'a pas été fusionnée dans main."
    return True, "L'épée est à toi."


def c_2_4():
    f = "salles/pont/inscription.md"
    for b in ("pont-gauche", "pont-droit"):
        if g("merge-base", "--is-ancestor", b, "main")[0] != 0:
            return False, f"{b} n'a pas encore été fusionnée dans main."
    t = g("show", f"main:{f}")[1]
    if re.search(r"^(<<<<<<<|=======|>>>>>>>)", t, re.M):
        return False, "Il reste des marques de conflit dans l'inscription."
    if "aube" not in t or "minuit" not in t:
        return False, "L'inscription doit garder les deux messages (aube ET minuit)."
    return True, "Les deux inscriptions cohabitent."


def c_2_5():
    if g("rev-parse", "--verify", "-q", "refs/tags/pont-franchi")[0] != 0:
        return False, "Le tag pont-franchi n'existe pas."
    for b in ("pont-gauche", "pont-droit"):
        if g("merge-base", "--is-ancestor", b, "pont-franchi^{commit}")[0] != 0:
            return False, "Le tag doit être posé APRÈS la fusion des deux ponts."
    return True, "Le repère est planté."


def c_3_1():
    d = os.path.join(ROOT, "camp-avance")
    if not os.path.isdir(os.path.join(d, ".git")):
        return False, "Le dossier ../camp-avance n'existe pas (ou n'est pas un dépôt)."
    rc, url, _ = g("config", "--get", "remote.origin.url", cwd=d)
    if rc != 0 or os.path.realpath(os.path.join(d, url)) != os.path.realpath(CIT):
        return False, "camp-avance ne provient pas de la Citadelle."
    return True, "L'éclaireur est installé au camp avancé."


def c_3_2():
    rc, _, _ = g("cat-file", "-e", "main:inventaire/sceau-troll.txt", cwd=CIT)
    if rc != 0:
        return False, "La Citadelle ne connaît pas encore ton histoire (as-tu poussé main après le Troll ?)."
    return True, "La Citadelle est au courant de tes exploits."


def c_3_3():
    ok, m = need_scene("3.3")
    if not ok:
        return ok, m
    marker = open(flag("3.3")).read().strip()
    if g("merge-base", "--is-ancestor", marker, "refs/remotes/origin/main")[0] != 0:
        return False, "origin/main ne connaît pas encore le message du renfort (git fetch)."
    return True, "Le courrier est arrivé, sans toucher à ta branche."


def c_3_4():
    ok, m = need_scene("3.3")
    if not ok:
        return ok, m
    marker = open(flag("3.3")).read().strip()
    if g("merge-base", "--is-ancestor", marker, "main")[0] != 0:
        return False, "Le message du renfort n'est pas encore dans ta branche main."
    return True, "Le renfort est intégré."


def c_3_5():
    if g("rev-parse", "--verify", "-q", "eclaireur")[0] != 0:
        return False, "La branche eclaireur est introuvable."
    if g("merge-base", "--is-ancestor", "main", "eclaireur")[0] != 0:
        return False, "eclaireur ne repart pas du dernier commit de main."
    if g("rev-list", "--merges", "main..eclaireur")[1]:
        return False, "Il y a un commit de fusion : un rebase donne une histoire linéaire."
    if not g("log", "main..eclaireur", "--grep", "carte de l'éclaireur", "--format=%H")[1]:
        return False, "Le commit de la carte de l'éclaireur a disparu."
    return True, "L'éclaireur repart du bon pied."


def c_3_6():
    if not has("inventaire/anneau.txt", "main"):
        return False, "L'anneau n'est pas dans main."
    if has("inventaire/malediction.txt", "main"):
        return False, "La malédiction est aussi arrivée ! Il ne fallait prendre que l'anneau."
    if g("merge-base", "--is-ancestor", "butin", "main")[0] == 0:
        return False, "Tu as fusionné toute la branche butin : un cherry-pick ne prend qu'un commit."
    return True, "Seul l'anneau a été pris."


def c_4_1():
    ok, m = need_scene("4.1")
    if not ok:
        return ok, m
    if g("stash", "list")[1]:
        return False, "Il reste quelque chose dans le stash : ramène tes notes."
    plan = os.path.join(TOUR, "salles/crypte/plan.md")
    if not os.path.exists(plan) or "NOTES DU CHEVALIER" not in open(plan).read():
        return False, "Tes notes ne sont plus dans salles/crypte/plan.md (as-tu fait git stash pop ?)."
    r = g("reflog", "show", "HEAD")[1]
    if "moving from main to escalier" not in r or "moving from escalier to main" not in r:
        return False, "Tu dois aller dans la salle escalier (git switch escalier) puis revenir sur main."
    return True, "Tes notes ont voyagé avec toi."


def c_4_2():
    ok, m = need_scene("4.2")
    if not ok:
        return ok, m
    if not g("log", "HEAD", "--grep", "Le serment du chevalier", "--format=%H")[1]:
        return False, "Le commit « Le serment du chevalier » n'est pas dans ta branche."
    return True, "Le serment est retrouvé."


def c_4_5():
    ok, m = need_scene("4.5")
    if not ok:
        return ok, m
    parent = open(flag("4.5")).read().strip()
    if g("rev-parse", "HEAD~1")[1] != parent:
        return False, "L'historique a changé : il fallait corriger le commit existant (amend), pas en ajouter un."
    if g("log", "-1", "--format=%s")[1] != "Le sceau est brisé":
        return False, "Le message du dernier commit n'est pas « Le sceau est brisé »."
    return True, "La chronique est corrigée."


def c_5_1():
    rc, out, _ = g("worktree", "list", "--porcelain")
    paths = [l[9:] for l in out.splitlines() if l.startswith("worktree ")]
    if len(paths) < 2:
        return False, "Il n'y a qu'un seul dossier de travail."
    if g("rev-parse", "--verify", "-q", "refs/heads/veille")[0] != 0:
        return False, "La branche veille n'existe pas."
    if not all(os.path.isdir(p) for p in paths):
        return False, "Un dossier de travail n'existe plus."
    return True, "Deux salles ouvertes en même temps."


def c_5_2():
    if not has(".gitmodules"):
        return False, "Aucun sous-module enregistré dans le dernier commit (.gitmodules)."
    if not g("ls-tree", "HEAD", "runes")[1].startswith("160000"):
        return False, "Le dossier runes n'est pas un sous-module dans le dernier commit."
    if not os.path.exists(os.path.join(TOUR, "runes", "formule.txt")):
        return False, "Le sous-module est vide : il doit être initialisé."
    return True, "Le grimoire est incorporé."


def c_5_3():
    hook = os.path.join(TOUR, ".git", "hooks", "pre-commit")
    if not os.path.isfile(hook) or not os.access(hook, os.X_OK):
        return False, "Il n'y a pas de hook pre-commit exécutable dans .git/hooks/."
    tmp = tempfile.mkdtemp()
    try:
        idx = os.path.join(tmp, "index")
        shutil.copy(os.path.join(TOUR, ".git", "index"), idx)
        env = {"GIT_INDEX_FILE": idx}
        r_ok = subprocess.run([hook], cwd=TOUR, env={**os.environ, **env}, capture_output=True).returncode
        blob = g("hash-object", "-w", "--stdin", inp="x")[1]
        g("update-index", "--add", "--cacheinfo", f"100644,{blob},maudit.txt", env=env)
        r_ko = subprocess.run([hook], cwd=TOUR, env={**os.environ, **env}, capture_output=True).returncode
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if r_ok != 0:
        return False, "Ton hook refuse un commit parfaitement normal."
    if r_ko == 0:
        return False, "Ton hook laisse passer maudit.txt : il doit sortir avec un code différent de 0."
    return True, "La sentinelle refuse les objets maudits."


def c_5_5():
    if g("cat-file", "-t", "mira-libre")[1] != "tag":
        return False, "Il n'y a pas de tag ANNOTÉ mira-libre (utilise -a et -m)."
    if not has("salles/sommet/mira-libre.md", "mira-libre^{commit}"):
        return False, "Le tag doit désigner le commit de la victoire."
    return True, "Mira est libre, et la chronique s'en souvient."


CHECKS = {"1.2": c_1_2, "1.4": c_1_4, "1.5": c_1_5, "2.2": c_2_2, "2.3": c_2_3, "2.4": c_2_4,
          "2.5": c_2_5, "3.1": c_3_1, "3.2": c_3_2, "3.3": c_3_3, "3.4": c_3_4, "3.5": c_3_5,
          "3.6": c_3_6, "4.1": c_4_1, "4.2": c_4_2, "4.5": c_4_5, "5.1": c_5_1, "5.2": c_5_2,
          "5.3": c_5_3, "5.5": c_5_5}


def run_check(q):
    p = load()
    if q["kind"] == "reponse":
        if q["id"] in p["answers"]:
            return True, "Réponse exacte déjà donnée."
        return False, f"Réponds avec : ./jeu repondre {q['id']} TAREPONSE"
    if q["kind"] == "boss":
        if not has(q["reward"]):
            return False, f"Le boss n'est pas vaincu ({q['goal']})."
        tip = g("rev-parse", "-q", "--verify", f"refs/remotes/origin/boss/{q['boss']}")[1]
        found = None
        for l in g("log", "--merges", "--format=%H %P")[1].splitlines():
            parts = l.split()
            if len(parts) > 2 and parts[2] == tip:
                found = parts
                break
        if not found:
            return False, "Aucune fusion de la branche du boss dans ton histoire."
        for r in BOSS_ARTEFACTS[q["boss"]]:
            ok = g("ls-tree", found[1], "runes")[1].startswith("160000") if r == "runes" else has(r, found[1])
            if not ok:
                return False, "Tu as fusionné le boss sans avoir " + ARTEFACT_NOMS[r] + " : le combat ne compte pas."
        return True, "Boss vaincu !"
    return CHECKS[q["id"]]()


def record(q, ok):
    if ok:
        p = load()
        if q["id"] not in p["done"]:
            p["done"].append(q["id"])
            save(p)


# ---------------------------------------------------------------- scènes
def ident():
    return {"GIT_AUTHOR_NAME": "Le Donjon", "GIT_AUTHOR_EMAIL": "donjon@tour.example",
            "GIT_COMMITTER_NAME": "Le Donjon", "GIT_COMMITTER_EMAIL": "donjon@tour.example"}


def scene(i):
    q = by_id(i)
    if not q or not q.get("scene"):
        print("Cette quête n'a pas de scène à lancer.")
        return 1
    if i != "3.3" and g("status", "--porcelain")[1] and i not in ("1.5",):
        print("Ton dossier de travail n'est pas propre : enregistre ou annule tes changements avant de lancer la scène.")
        return 1
    if i == "1.4":
        open(os.path.join(TOUR, "salles/hall/registre.md"), "w").write("~~~ ENCRE RENVERSÉE ~~~\n")
        print("Un sort rate : le registre des gardes est couvert d'encre. Rien n'est perdu côté histoire.")
    elif i == "1.5":
        for n in ("poussiere-1.tmp", "poussiere-2.tmp", "toile.tmp"):
            open(os.path.join(TOUR, n), "w").write("poussière\n")
        print("Des nuages de poussière tombent du plafond : 3 fichiers .tmp apparaissent.")
    elif i == "3.3":
        if g("rev-parse", "main")[1] != g("--git-dir=" + CIT, "rev-parse", "main", cwd=ROOT)[1]:
            print("La Citadelle n'a pas ta version de main. Pousse d'abord (quête 3.2).")
            return 1
        col = os.path.join(ENGINE, ".collegue")
        shutil.rmtree(col, ignore_errors=True)
        g("clone", "-q", CIT, col, cwd=ROOT)
        open(os.path.join(col, "salles/pont/renfort.md"), "w").write("Le renfort tient le pont et attend tes ordres.\n")
        env = {"GIT_AUTHOR_NAME": "Eira", "GIT_AUTHOR_EMAIL": "eira@renfort.example",
               "GIT_COMMITTER_NAME": "Eira", "GIT_COMMITTER_EMAIL": "eira@renfort.example"}
        g("add", ".", cwd=col)
        g("-c", "core.hooksPath=/dev/null", "commit", "-q", "-m", "Renfort arrivé : le pont est tenu", cwd=col, env=env)
        g("push", "-q", "origin", "main", cwd=col)
        sha = g("rev-parse", "HEAD", cwd=col)[1]
        shutil.rmtree(col, ignore_errors=True)
        open(flag("3.3"), "w").write(sha)
        print("Eira, du renfort, vient de déposer un message à la Citadelle. Tu ne l'as pas encore reçu.")
        return 0
    elif i == "4.1":
        with open(os.path.join(TOUR, "salles/crypte/plan.md"), "a") as f:
            f.write("\nNOTES DU CHEVALIER : la dalle du fond sonne creux.\n")
        print("Tu griffonnes des notes sur le plan de la crypte... et un garde t'appelle vers l'escalier !")
    elif i == "4.2":
        env = ident()
        open(os.path.join(TOUR, "salles/hall/serment.md"), "w").write("Je jure de ramener Mira.\n")
        g("add", "salles/hall/serment.md")
        g("commit", "-q", "-m", "Le serment du chevalier", env=env)
        g("reset", "-q", "--hard", "HEAD~1")
        print("Tu prononces ton serment... puis un sort l'efface de ta chronique ! (Il n'est plus visible dans git log.)")
    elif i == "4.5":
        env = ident()
        parent = g("rev-parse", "HEAD")[1]
        open(os.path.join(TOUR, "salles/crypte/sceau-note.md"), "w").write("Le sceau est brisé, la voie est libre.\n")
        g("add", "salles/crypte/sceau-note.md")
        g("commit", "-q", "-m", "Le sceaux est brisé", env=env)
        open(flag("4.5"), "w").write(parent)
        print("Un commit « Le sceaux est brisé » vient d'être enregistré. Oups : la faute est dans le message.")
        return 0
    open(flag(i), "w").write("ok")
    return 0


# ---------------------------------------------------------------- affichage
def titre(q):
    return f"{q['id']} · {q['title']}  [{q['notion']}]"


def cmd_quete(i):
    q = by_id(i)
    if not q:
        print("Quête inconnue. Essaie ./jeu carte")
        return 1
    print(f"\n=== {titre(q)} ===\n")
    print(q["story"], "\n")
    print("OBJECTIF :", q["goal"])
    if q["kind"] == "boss":
        req = BOSS_ARTEFACTS[q["boss"]]
        if req:
            print("\nIl te faudra :", ", ".join(ARTEFACT_NOMS[r] for r in req))
        print(f"Et toutes les épreuves du niveau {q['level']} validées (./jeu check).")
    print("\nBesoin d'aide ? ./jeu indice", i)
    return 0


def cmd_carte():
    p = load()
    print("\n  LA TOUR D'OMBRE : Mira attend au sommet.\n")
    for lv, (nom, desc) in LEVELS.items():
        qs = [q for q in Q if q["level"] == lv]
        fait = sum(1 for q in qs if q["id"] in p["done"])
        print(f"  Niveau {lv} : {nom}  ({fait}/{len(qs)})  {desc}")
        for q in qs:
            m = "✔" if q["id"] in p["done"] else "○"
            b = "⚔ " if q["kind"] == "boss" else ""
            print(f"     {m} {q['id']:<3} {b}{q['title']}")
        print()
    inv = [f for f in ARTEFACT_NOMS if (g("ls-tree", "HEAD", "runes")[1].startswith("160000") if f == "runes" else has(f))]
    print("  Inventaire :", ", ".join(ARTEFACT_NOMS[f].split(" (")[0] for f in inv) or "(vide)")
    print()


def cmd_check(arg=None):
    qs = [by_id(arg)] if arg else Q
    if arg and not qs[0]:
        print("Quête inconnue.")
        return 1
    for q in qs:
        p = load()
        if q["id"] in p["done"] and not arg:
            continue
        ok, msg = run_check(q)
        record(q, ok)
        if arg or ok:
            print(("✔ " if ok else "✘ ") + f"{q['id']} {q['title']} : {msg}")
    if not arg:
        cmd_carte()
    return 0


def cmd_repondre(i, mot):
    q = by_id(i)
    if not q or q["kind"] != "reponse":
        print("Cette quête n'attend pas de réponse écrite.")
        return 1
    if i == "4.3":
        ok = bool(re.fullmatch(r"[0-9a-f]{7,40}", mot.strip().lower())) and DATA["bisect"].startswith(mot.strip().lower())
    else:
        ok = sha256(mot) == DATA["answers"][i]
    if ok:
        p = load()
        if i not in p["answers"]:
            p["answers"].append(i)
            save(p)
        record(q, True)
        print("✔ Exact. La porte de l'énigme s'ouvre.")
        return 0
    print("✘ Ce n'est pas la bonne réponse. Relis les indices : ./jeu indice", i)
    return 1


def cmd_start():
    g("config", "core.hooksPath", os.path.join(ENGINE, "hooks"))
    print(open(os.path.join(ENGINE, "intro.txt"), encoding="utf-8").read())


# ---------------------------------------------------------------- hooks internes
def hook_salle(branch):
    t = ROOMS.get(branch)
    if t:
        print("\n" + "─" * 60 + f"\n  {t[0]}\n" + "─" * 60 + "\n" + t[1] + "\n")


def boss_of_sha(sha, cwd=None):
    for b in BOSS_ARTEFACTS:
        if sha and g("rev-parse", "-q", "--verify", f"refs/remotes/origin/boss/{b}", cwd=cwd)[1] == sha:
            return b
    return None


def merge_boss():
    """Pendant pre-merge-commit, MERGE_HEAD n'existe pas encore : on lit GIT_REFLOG_ACTION (« merge boss/garde »)."""
    cwd = os.getcwd()
    gd = g("rev-parse", "--absolute-git-dir", cwd=cwd)[1]
    mh = os.path.join(gd, "MERGE_HEAD")
    if os.path.exists(mh):
        b = boss_of_sha(open(mh).read().split()[0], cwd=cwd)
        if b:
            return b
    act = os.environ.get("GIT_REFLOG_ACTION", "")
    for tok in act.split()[1:]:
        if tok.startswith("-"):
            continue
        sha = g("rev-parse", "-q", "--verify", tok + "^{commit}", cwd=cwd)[1]
        b = boss_of_sha(sha, cwd=cwd)
        if b:
            return b
    m = re.search(r"boss/([a-z0-9-]+)", act)
    return m.group(1) if m else None


def hook_porte():
    boss = merge_boss()
    if not boss:
        return 0
    q = [x for x in Q if x.get("boss") == boss][0]
    p = load()
    cwd = os.getcwd()
    todo = [x["id"] for x in Q if x["level"] == q["level"] and x["kind"] != "boss" and not x.get("after_boss") and x["id"] not in p["done"]]
    if todo:
        print(f"\n⚔  {q['title']} te toise : « Tu n'as pas fini tes épreuves ! »")
        print("   Épreuves restantes :", ", ".join(todo), "\n   (valide-les avec ./jeu check)")
        print("   Pour annuler ce combat raté : git reset --merge")
        return 1
    manque = []
    for r in BOSS_ARTEFACTS[boss]:
        if r == "runes":
            ok = g("ls-tree", "HEAD", "runes", cwd=cwd)[1].startswith("160000") and os.path.exists(os.path.join(cwd, "runes", "formule.txt"))
        else:
            ok = has(r, cwd=cwd)
        if not ok:
            manque.append(ARTEFACT_NOMS[r])
    if manque:
        print(f"\n⚔  {q['title']} rit : « Tes coups me traversent ! »")
        print("   Il te manque :", ", ".join(manque))
        print("   Pour annuler ce combat raté : git reset --merge")
        return 1
    return 0


def hook_victoire():
    b = boss_of_sha(g("rev-parse", "-q", "--verify", "HEAD^2", cwd=os.getcwd())[1], cwd=os.getcwd())
    if b in VICTOIRES:
        print("\n" + VICTOIRES[b] + "\n")
    return 0


VICTOIRES = {
    "garde": "🗝  Borin s'effondre en poussière de pierre. Dans ses mains : une CLÉ DE BRONZE. (inventaire/cle-bronze.txt)",
    "troll": "🌉 Le Troll grogne, s'incline et te laisse un SCEAU. Le pont est à toi.",
    "passeur": "🛶 Ta lame traverse la brume : le Passeur s'efface et te laisse sa BARQUE.",
    "ombre": "🔦 Ta lanterne éclaire la crypte, l'anneau brûle : l'Ombre se dissout, laissant un ÉCLAT.",
    "malvor": "👑 Malvor hurle, ses chaînes se brisent. Au sommet, Mira lève la tête : « Je savais que tu viendrais ». Grave ce jour dans la chronique : tag annoté mira-libre !",
}


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("aide", "-h", "--help"):
        print("Commandes : start · carte · quete ID · indice ID · check [ID] · repondre ID MOT · scene ID")
        return 0
    c = a[0]
    if not c.startswith("_") and os.path.isdir(TOUR):
        g("config", "core.hooksPath", os.path.join(ENGINE, "hooks"))
    if c in ("start",):
        cmd_start(); return 0
    if c == "carte":
        cmd_carte(); return 0
    if c == "quete" and len(a) > 1:
        return cmd_quete(a[1])
    if c == "indice" and len(a) > 1:
        q = by_id(a[1])
        print(q["hint"] if q else "Quête inconnue."); return 0
    if c == "check":
        return cmd_check(a[1] if len(a) > 1 else None)
    if c == "repondre" and len(a) > 2:
        return cmd_repondre(a[1], " ".join(a[2:]))
    if c == "scene" and len(a) > 1:
        return scene(a[1])
    if c == "_salle":
        hook_salle(a[1]); return 0
    if c == "_porte":
        return hook_porte()
    if c == "_victoire":
        return hook_victoire()
    print("Commande inconnue : ./jeu aide")
    return 1


if __name__ == "__main__":
    sys.exit(main())
