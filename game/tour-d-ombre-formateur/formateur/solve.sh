#!/bin/bash
# Joue la solution complète du jeu. Usage : solve.sh <dossier-du-jeu>
set -u
export GIT_EDITOR=true GIT_PAGER=cat
R="$1"; cd "$R/tour" || exit 1
./jeu start >/dev/null
run() { echo; echo "\$ $*"; "$@"; }
step() { echo; echo "######## $*"; }
chk() { ./jeu check "$1"; }

step "NIVEAU 1"
run git log --oneline | head -8
run ./jeu repondre 1.1 VELOURS
echo "Une lanterne de cuivre, claire et patiente." > inventaire/lanterne.txt
git add inventaire/lanterne.txt && git commit -q -m "forge: la lanterne" && echo "commit ok"
chk 1.2
run git diff porte-avant porte-apres -- salles/hall/porte.md
run ./jeu repondre 1.3 7391
run ./jeu scene 1.4
git status -s
run git restore salles/hall/registre.md
chk 1.4
run ./jeu scene 1.5
git status -s
echo "*.tmp" > .gitignore; git add .gitignore; git commit -q -m "ignore la poussière"
chk 1.5
./jeu check >/dev/null
run git merge --no-ff --no-edit boss/garde
chk B1

step "NIVEAU 2"
run git branch -a
run ./jeu repondre 2.1 armurerie
run git switch -c galerie
mkdir -p salles/galerie; echo "Une torche accrochée au mur." > salles/galerie/torche.md
git add salles/galerie && git commit -q -m "galerie: une torche"
run git switch main
chk 2.2
run git merge --no-edit armurerie
chk 2.3
run git merge --no-edit pont-gauche
run git merge --no-edit pont-droit
git status -s
printf 'Inscription du pont :\nLe passage s ouvre a l aube.\nLe passage s ouvre a minuit.\n' > salles/pont/inscription.md
git add salles/pont/inscription.md && git commit -q --no-edit && echo "conflit résolu"
chk 2.4
run git tag pont-franchi
chk 2.5
./jeu check >/dev/null
run git merge --no-ff --no-edit boss/troll
chk B2

step "NIVEAU 3"
run git clone ../citadelle.git ../camp-avance
chk 3.1
run git push origin main
chk 3.2
run ./jeu scene 3.3
run git fetch
run git log --oneline -3 origin/main
chk 3.3
run git pull
chk 3.4
run git switch eclaireur
run git rebase main
run git switch main
chk 3.5
run git log --oneline butin -3
A=$(git log butin --grep Anneau --format=%h -1)
run git cherry-pick "$A"
chk 3.6
./jeu check >/dev/null
run git merge --no-ff --no-edit boss/passeur
chk B3

step "NIVEAU 4"
run ./jeu scene 4.1
git status -s
run git stash
run git switch escalier
run git switch main
run git stash pop
git add -A && git commit -q -m "crypte: mes notes"
chk 4.1
run ./jeu scene 4.2
run git reflog -4
H=$(git reflog | grep -m1 'serment' | cut -d' ' -f1)
run git reset --hard "$H"
chk 4.2
run git switch crypte-histoire
run git bisect start
run git bisect bad
run git bisect good HEAD~24
run git bisect run sh -c '! grep -q FISSURE salles/crypte/sceau.md'
FIRST=$(git rev-parse --short=10 refs/bisect/bad)
run git bisect reset
run git switch main
run ./jeu repondre 4.3 "$FIRST"
run git blame -L 5,5 salles/crypte/runes.md
run ./jeu repondre 4.4 Morwen
run ./jeu scene 4.5
run git commit --amend -m "Le sceau est brisé"
chk 4.5
./jeu check >/dev/null
run git merge --no-ff --no-edit boss/ombre
chk B4

step "NIVEAU 5"
run git worktree add -b veille ../salle-secrete
chk 5.1
run git -c protocol.file.allow=always submodule add ../grimoire.git runes
git commit -q -m "runes: le grimoire en sous-module" && echo "commit ok"
chk 5.2
printf '#!/bin/sh\nif git diff --cached --name-only | grep -q "^maudit.txt$"; then echo "Objet maudit refusé"; exit 1; fi\nexit 0\n' > .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit
echo x > maudit.txt; git add maudit.txt
run git commit -m "test maudit"
git reset -q maudit.txt; rm maudit.txt
chk 5.3
run git cat-file -p parchemin
run ./jeu repondre 5.4 AZUR
./jeu check >/dev/null
run git merge --no-ff --no-edit boss/malvor
chk B5
run git tag -a mira-libre -m "Mira est libre"
chk 5.5
./jeu check
