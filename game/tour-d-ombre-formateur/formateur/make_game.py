#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Génère le jeu : <OUT>/{citadelle.git, grimoire.git, tour, jeu-moteur}"""
import os, sys, json, shutil, subprocess, hashlib, stat

SRC = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(sys.argv[1])
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)
B = os.path.join(OUT, "_build")
CIT = os.path.join(OUT, "citadelle.git")
GRI = os.path.join(OUT, "grimoire.git")
TOUR = os.path.join(OUT, "tour")
MOT = os.path.join(OUT, "jeu-moteur")

AUT = {
    "Borin": ("Borin, garde de la Tour", "borin@tour.example"),
    "Elric": ("Elric le Scribe", "elric@tour.example"),
    "Morwen": ("Morwen la Rôdeuse", "morwen@tour.example"),
    "Donjon": ("Le Donjon", "donjon@tour.example"),
    "Archiviste": ("Archiviste de la Crypte", "archiviste@tour.example"),
}
T = [1700000000]


def git(*a, cwd=B, env=None):
    e = dict(os.environ)
    e.update(env or {})
    p = subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, env=e)
    if p.returncode != 0:
        raise SystemExit(f"git {' '.join(a)} : {p.stderr}")
    return p.stdout.strip()


def commit(msg, who, files):
    for path, content in files.items():
        full = os.path.join(B, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        open(full, "w", encoding="utf-8").write(content)
    T[0] += 3600
    n, m = AUT[who]
    d = f"{T[0]} +0000"
    env = {"GIT_AUTHOR_NAME": n, "GIT_AUTHOR_EMAIL": m, "GIT_COMMITTER_NAME": n, "GIT_COMMITTER_EMAIL": m,
           "GIT_AUTHOR_DATE": d, "GIT_COMMITTER_DATE": d}
    git("add", "-A")
    git("commit", "-q", "-m", msg, env=env)
    return git("rev-parse", "HEAD")


os.makedirs(B)
git("init", "-q", "-b", "main")
git("config", "core.hooksPath", "/dev/null")

# ------------------------------------------------------------------ main
README = """# La Tour d'Ombre

Mira, apprentie archiviste du Royaume, a été enlevée par le sorcier Malvor.
Elle est retenue au sommet de la Tour d'Ombre.

Cette Tour est un dépôt Git : chaque salle est une branche, chaque objet un
fichier de `inventaire/`, chaque gardien un boss à vaincre.

Pour commencer : `./jeu start`
"""
c1 = commit("init: la Tour d'Ombre", "Borin", {
    "README.md": README,
    "salles/hall/registre.md": "# Registre des gardes\n\nPremière ronde : tout est calme.\n",
    "salles/hall/porte.md": "# La porte du Hall\n\nCode de la porte : 4217\n",
    "salles/pont/inscription.md": "Inscription du pont :\nLe passage s'ouvre à ???\n",
    "salles/crypte/plan.md": "# Plan de la crypte\n\nTrois salles, un escalier, un sceau.\n",
    "salles/crypte/sceau.md": "Le sceau est intact.\n",
    "inventaire/LISEZMOI.md": "Ici se range ton inventaire : un objet = un fichier.\n",
})
git("tag", "porte-avant", c1)
c2 = commit("garde: ronde du matin", "Borin", {
    "salles/hall/registre.md": "# Registre des gardes\n\nPremière ronde : tout est calme.\nDeuxième ronde : un bruit dans l'escalier.\n"})
c3 = commit("Borin : le mot qui ouvre le Hall est VELOURS (à ne pas répéter)", "Borin", {
    "salles/hall/registre.md": "# Registre des gardes\n\nPremière ronde : tout est calme.\nDeuxième ronde : un bruit dans l'escalier.\nTroisième ronde : rien à signaler.\n"})
git("tag", "-a", "parchemin", c3, "-m", "Parchemin du Royaume\n\nIl dit que tout grimoire se termine par un mot de passe.\nAZUR",
    env={"GIT_COMMITTER_NAME": AUT["Elric"][0], "GIT_COMMITTER_EMAIL": AUT["Elric"][1]})
RUNES = [
    "Rune 1 : la porte et la clé.",
    "Rune 2 : l'ombre craint la lumière.",
    "Rune 3 : l'épée tranche le brouillard.",
    "Rune 4 : le sceau garde le secret.",
    "Rune 5 : celui qui grave ceci ment.",
    "Rune 6 : l'anneau voit l'invisible.",
    "Rune 7 : le grimoire ferme la fissure.",
    "Rune 8 : au sommet, Mira attend.",
]
commit("runes: premières gravures", "Elric", {"salles/crypte/runes.md": "\n".join(RUNES[:3]) + "\n"})
commit("runes: la suite de la gravure", "Morwen", {"salles/crypte/runes.md": "\n".join(RUNES[:6]) + "\n"})
commit("runes: fin de la gravure", "Borin", {"salles/crypte/runes.md": "\n".join(RUNES) + "\n"})
c7 = commit("porte: nouveau code", "Borin", {"salles/hall/porte.md": "# La porte du Hall\n\nCode de la porte : 7391\n"})
git("tag", "porte-apres", c7)


def branch(name, base, steps):
    git("switch", "-q", "-c", name, base)
    last = None
    for msg, who, files in steps:
        last = commit(msg, who, files)
    git("switch", "-q", "main")
    return last


branch("armurerie", c1, [("armurerie: l'épée du Royaume", "Elric", {
    "inventaire/epee.txt": "Une épée qui tranche les brumes et les ombres.\n",
    "salles/armurerie/rack.md": "Un râtelier presque vide.\n"})])
branch("pont-gauche", c1, [("pont: inscription de gauche", "Morwen", {
    "salles/pont/inscription.md": "Inscription du pont :\nLe passage s'ouvre à l'aube.\n"})])
branch("pont-droit", c1, [("pont: inscription de droite", "Elric", {
    "salles/pont/inscription.md": "Inscription du pont :\nLe passage s'ouvre à minuit.\n"})])
branch("eclaireur", c2, [("éclaireur: carte de l'éclaireur", "Morwen", {
    "salles/eclaireur/carte.md": "Carte de l'éclaireur : la route passe par le pont.\n"})])
branch("butin", c2, [
    ("butin: un sac d'or", "Elric", {"inventaire/or.txt": "Cent pièces d'or.\n"}),
    ("butin: Anneau de l'ombre", "Elric", {"inventaire/anneau.txt": "Un anneau noir qui tient les ombres à distance.\n"}),
    ("butin: objet étrange", "Elric", {"inventaire/malediction.txt": "Un objet maudit. Ne pas toucher.\n"}),
])
branch("escalier", c1, [("escalier: les marches", "Borin", {"salles/escalier/marches.md": "Des marches usées descendent vers la crypte.\n"})])

# crypte-histoire : 24 commits, la fissure arrive au 13e
steps = []
txt = "Le sceau est intact.\n"
for k in range(1, 25):
    txt += f"Couche {k} : le sceau tient bon.\n" if k != 13 else "Couche 13 : FISSURE dans le sceau.\n"
    if k > 13 and "FISSURE" not in txt:
        raise SystemExit("bug")
    steps.append((f"crypte: couche {k}", "Archiviste", {"salles/crypte/sceau.md": txt}))
git("switch", "-q", "-c", "crypte-histoire", c3)
shas = []
for msg, who, files in steps:
    shas.append(commit(msg, who, files))
git("switch", "-q", "main")
BISECT = shas[12]

BOSSES = {
    "garde": ("Borin tombe : sa clé de bronze roule à tes pieds.", "inventaire/cle-bronze.txt", "Une clé de bronze, lourde et tiède.\n"),
    "troll": ("Le Troll s'incline et te laisse son sceau.", "inventaire/sceau-troll.txt", "Le sceau du Troll des Ponts.\n"),
    "passeur": ("Le Passeur s'efface et te laisse sa barque.", "inventaire/barque.txt", "Une barque de brume.\n"),
    "ombre": ("L'Ombre se dissout et laisse un éclat de lumière.", "inventaire/eclat-crypte.txt", "Un éclat de lumière pure, arraché à l'Ombre.\n"),
    "malvor": ("Malvor est vaincu : les chaînes de Mira se brisent.", "salles/sommet/mira-libre.md", "# Mira est libre\n\nMira se lève, enfin délivrée de la cellule du sommet.\n"),
}
for b, (msg, reward, content) in BOSSES.items():
    branch(f"boss/{b}", c1, [(f"combat: {b}", "Donjon", {f"combats/{b}.md": msg + "\n", reward: content})])

# ------------------------------------------------------------------ dépôts nus
git("init", "-q", "--bare", "-b", "main", CIT, cwd=OUT)
git("remote", "add", "origin", CIT)
git("push", "-q", "origin", "--all")
git("push", "-q", "origin", "--tags")

shutil.rmtree(os.path.join(OUT, "_g"), ignore_errors=True)
git("init", "-q", "-b", "main", os.path.join(OUT, "_g"), cwd=OUT)
G = os.path.join(OUT, "_g")
open(os.path.join(G, "formule.txt"), "w").write("Formule de rupture des chaînes : BRISE-LIEN.\n")
env = {"GIT_AUTHOR_NAME": AUT["Elric"][0], "GIT_AUTHOR_EMAIL": AUT["Elric"][1],
       "GIT_COMMITTER_NAME": AUT["Elric"][0], "GIT_COMMITTER_EMAIL": AUT["Elric"][1]}
git("add", ".", cwd=G)
git("commit", "-q", "-m", "grimoire: formule de rupture", cwd=G, env=env)
git("init", "-q", "--bare", "-b", "main", GRI, cwd=OUT)
git("push", "-q", GRI, "main", cwd=G)
shutil.rmtree(G)

# ------------------------------------------------------------------ moteur
os.makedirs(MOT)
for f in ("quests.py", "jeu.py", "rooms.py", "intro.txt"):
    shutil.copy(os.path.join(SRC, f), MOT)
HK = os.path.join(MOT, "hooks")
os.makedirs(HK)
hooks = {
    "post-checkout": '#!/bin/sh\n[ "$3" = "1" ] || exit 0\nB=$(git symbolic-ref --short -q HEAD) || exit 0\npython3 "$(dirname "$0")/../jeu.py" _salle "$B"\nexit 0\n',
    "pre-merge-commit": '#!/bin/sh\npython3 "$(dirname "$0")/../jeu.py" _porte || exit 1\nexit 0\n',
    "post-merge": '#!/bin/sh\npython3 "$(dirname "$0")/../jeu.py" _victoire\nexit 0\n',
    "pre-commit": '#!/bin/sh\npython3 "$(dirname "$0")/../jeu.py" _porte || exit 1\nH="$(git rev-parse --git-dir)/hooks/pre-commit"\n[ -x "$H" ] && exec "$H" "$@"\nexit 0\n',
}
for n, c in hooks.items():
    p = os.path.join(HK, n)
    open(p, "w").write(c)
    os.chmod(p, 0o755)
data = {"answers": {}, "bisect": BISECT}
for i, a in {"1.1": "velours", "1.3": "7391", "2.1": "armurerie", "4.4": "morwen", "5.4": "azur"}.items():
    data["answers"][i] = hashlib.sha256(a.encode()).hexdigest()
json.dump(data, open(os.path.join(MOT, "data.json"), "w"))

# ------------------------------------------------------------------ tour (clone du joueur)
git("clone", "-q", CIT, TOUR, cwd=OUT)
git("remote", "set-url", "origin", "../citadelle.git", cwd=TOUR)
git("config", "user.name", "Chevalier-Archiviste", cwd=TOUR)
git("config", "user.email", "chevalier@royaume.example", cwd=TOUR)
git("config", "core.hooksPath", HK, cwd=TOUR)
for b in git("for-each-ref", "--format=%(refname:short)", "refs/remotes/origin", cwd=TOUR).splitlines():
    n = b.replace("origin/", "", 1)
    if n in ("HEAD", "main", "origin"):
        continue
    git("branch", "-q", "--track", n, b, cwd=TOUR)
open(os.path.join(TOUR, ".git", "info", "exclude"), "a").write("jeu\n")
w = os.path.join(TOUR, "jeu")
open(w, "w").write('#!/bin/sh\nexec python3 "$(cd "$(dirname "$0")/.." && pwd)/jeu-moteur/jeu.py" "$@"\n')
os.chmod(w, 0o755)
shutil.rmtree(B)
print("OK", OUT, "bisect=", BISECT[:10])
