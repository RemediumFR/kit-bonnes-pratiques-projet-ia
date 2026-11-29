#!/usr/bin/env bash
# Inventaire en lecture seule pour le skill « nettoyer-le-projet ».
# Ne supprime rien. Seule écriture : `git fetch --prune` (références distantes),
# sautée avec --sans-reseau.
#
# Usage (Git Bash, depuis n'importe quel dossier du dépôt) :
#   bash .claude/skills/nettoyer-le-projet/inventaire.sh [--poste] [--tailles] [--sans-reseau]
#
# --poste   : ajoute la partie poste (espace libre, Temp, caches des outils, Docker).
# --tailles : mesure aussi la taille des copies de travail à retirer (lent : une
#             copie avec ses dépendances peut prendre plusieurs minutes).
# Ne mesure que les candidats au nettoyage, jamais des projets entiers.

set -u

POSTE=0
RESEAU=1
TAILLES=0
for arg in "$@"; do
    case "$arg" in
        --poste) POSTE=1 ;;
        --tailles) TAILLES=1 ;;
        --sans-reseau) RESEAU=0 ;;
        -h|--help) sed -n '2,14p' "$0"; exit 0 ;;
        *) echo "Option inconnue : $arg" >&2; exit 2 ;;
    esac
done

titre() { printf '\n=== %s ===\n' "$1"; }
taille() { du -sm "$1" 2>/dev/null | cut -f1; }

# ---------------------------------------------------------------- projet

if ! git rev-parse --git-dir >/dev/null 2>&1; then
    echo "Pas dans un dépôt Git : partie projet sautée."
else
    # La copie principale, même lancé depuis une copie de travail.
    commun=$(git rev-parse --path-format=absolute --git-common-dir)
    racine=$(dirname "$commun")
    distant=$(git -C "$racine" remote | head -1)
    titre "Projet : $racine"

    if [ -n "$distant" ] && [ "$RESEAU" -eq 1 ]; then
        git -C "$racine" fetch --prune --quiet "$distant" 2>/dev/null \
            || echo "git fetch impossible (réseau ?) : état distant peut-être ancien"
    fi
    principale=""
    if [ -n "$distant" ]; then
        principale=$(git -C "$racine" symbolic-ref --quiet --short "refs/remotes/$distant/HEAD" 2>/dev/null)
    fi
    if [ -z "$principale" ]; then
        for b in main master; do
            git -C "$racine" rev-parse --verify --quiet "$b" >/dev/null && { principale=$b; break; }
        done
    fi
    echo "Dépôt distant : ${distant:-aucun} ; branche principale : ${principale:-introuvable}"
    avec_gh=0
    command -v gh >/dev/null 2>&1 && gh auth status >/dev/null 2>&1 && avec_gh=1
    [ "$avec_gh" -eq 1 ] || echo "gh absent ou non connecté : état des PR non vérifié (demander au membre)"

    # Toutes les PR lues en un seul appel (un appel par branche prend des minutes).
    declare -A pr_de=()
    if [ "$avec_gh" -eq 1 ]; then
        while IFS=$'\t' read -r tete_pr etat; do
            tete_pr=${tete_pr%$'\r'}; etat=${etat%$'\r'}
            pr_de[$tete_pr]="${pr_de[$tete_pr]:+${pr_de[$tete_pr]}, }$etat"
        done < <(cd "$racine" && gh pr list --state all --limit 2000 --json headRefName,number,state \
            -q '.[] | "\(.headRefName)\t#\(.number) \(.state)"' 2>/dev/null)
    fi
    etat_pr() {  # $1 = nom de branche ; affiche « #12 MERGED, #13 OPEN » ou rien
        printf '%s' "${pr_de[$1]:-}"
    }

    titre "Copies de travail"
    pris=""   # branches prises par une copie de travail
    chemin=""; branche=""; prunable=0
    fin_copie() {
        [ -n "$chemin" ] || return 0
        if [ "$chemin" = "$racine" ]; then
            echo "principale | $chemin | ${branche:-détachée}"
        elif [ "$prunable" -eq 1 ] || [ ! -d "$chemin" ]; then
            echo "PRUNABLE | $chemin | dossier absent : git worktree prune"
        else
            modifs=$(git -C "$chemin" status --porcelain 2>/dev/null | wc -l)
            tete=$(git -C "$chemin" rev-parse HEAD 2>/dev/null)
            ou="commit propre à la copie"
            if [ -n "$principale" ] && git -C "$racine" merge-base --is-ancestor "$tete" "$principale" 2>/dev/null; then
                ou="commit dans $principale"
            elif [ -n "$(git -C "$racine" for-each-ref --count=1 --contains "$tete" refs/remotes 2>/dev/null)" ]; then
                ou="commit sur le dépôt distant"
            fi
            pr=""; [ -n "$branche" ] && pr=${pr_de[$branche]:-}
            verdict="GARDER"
            if [ "$modifs" -eq 0 ] && [ "$ou" != "commit propre à la copie" ] && [[ "$pr" != *OPEN* ]]; then
                verdict="à retirer ?"
            fi
            t=""
            [ "$TAILLES" -eq 1 ] && [ "$verdict" != "GARDER" ] && t=" | $(taille "$chemin") Mo"
            echo "$verdict | $chemin | ${branche:-détachée} | fichiers modifiés : $modifs | $ou | PR : ${pr:-aucune}$t"
        fi
        [ -n "$branche" ] && pris="$pris|$branche|"
        chemin=""; branche=""; prunable=0
    }
    while IFS= read -r ligne; do
        case "$ligne" in
            "worktree "*) fin_copie; chemin=${ligne#worktree } ;;
            "branch refs/heads/"*) branche=${ligne#branch refs/heads/} ;;
            prunable*) prunable=1 ;;
        esac
    done < <(git -C "$racine" worktree list --porcelain)
    fin_copie

    # Sur un disque lent, chaque appel à git coûte près d'une seconde : les états
    # de toutes les branches sont lus en un appel chacun, puis consultés en mémoire.
    declare -A fusion=()
    if [ -n "$principale" ]; then
        while read -r r; do fusion[$r]=1; done < <(
            git -C "$racine" for-each-ref --merged "$principale" --format='%(refname:short)' refs/heads "refs/remotes/${distant:-origin}")
    fi

    titre "Branches locales"
    echo "classe | branche | détail"
    while IFS='|' read -r b amont suivi; do
        [ "$b" = "${principale#*/}" ] && continue
        pr=${pr_de[$b]:-}
        if [[ "$pris" == *"|$b|"* ]]; then
            echo "4 garder | $b | prise par une copie de travail | PR : ${pr:-aucune}"
        elif [[ "$pr" == *OPEN* ]]; then
            echo "4 garder | $b | PR ouverte ($pr)"
        elif [ -n "${fusion[$b]:-}" ]; then
            echo "1 fusionnée | $b | PR : ${pr:-aucune}"
        elif [ -n "$amont" ] && [ "$suivi" != "[gone]" ] && [[ "$suivi" != *ahead* ]]; then
            echo "3 identique ou en retard sur $amont | $b | PR : ${pr:-aucune}"
        else
            # Seuls cas qui demandent un calcul. Le dernier commit est-il déjà sur une
            # branche distante (PR empilées pas encore fusionnées) ? Sinon, son
            # contenu a-t-il été repris par écrasement dans la principale ?
            sur=$(git -C "$racine" for-each-ref --count=1 --contains "$b" --format='%(refname:short)' "refs/remotes/${distant:-origin}" 2>/dev/null)
            if [ -n "$sur" ]; then
                echo "3 contenu sur $sur | $b | PR : ${pr:-aucune}"
            else
                n=$([ -n "$principale" ] && git -C "$racine" cherry "$principale" "$b" 2>/dev/null | grep -c '^+')
                if [ "${n:-1}" -eq 0 ]; then
                    echo "2 contenu dans $principale | $b | PR : ${pr:-aucune}"
                else
                    echo "4 garder | $b | ${n:-?} commit(s) sur aucune branche distante ni dans $principale | PR : ${pr:-aucune}"
                fi
            fi
        fi
    done < <(git -C "$racine" for-each-ref --format='%(refname:short)|%(upstream:short)|%(upstream:track)' refs/heads)

    if [ -n "$distant" ]; then
        titre "Branches distantes ($distant)"
        while read -r rb; do
            b=${rb#"$distant"/}
            { [ "$b" = "HEAD" ] || [ "$rb" = "$principale" ] || [ "$b" = "$distant" ]; } && continue
            pr=${pr_de[$b]:-}
            f="non fusionnée"; [ -n "${fusion[$rb]:-}" ] && f="fusionnée"
            echo "$rb | $f | PR : ${pr:-inconnue}"
        done < <(git -C "$racine" for-each-ref --format='%(refname:short)' "refs/remotes/$distant")
    fi

    titre "Pile de stash (partagée : à signaler seulement)"
    echo "$(git -C "$racine" stash list | wc -l) entrée(s)"

    titre "Caches du projet (copie principale, hors .claude/worktrees)"
    find "$racine" -path "$racine/.git" -prune -o -path "$racine/.claude/worktrees" -prune \
        -o -name node_modules -prune -o -name .venv -prune \
        -o -type d \( -name __pycache__ -o -name .pytest_cache -o -name .mypy_cache -o -name .ruff_cache \) -print -prune 2>/dev/null |
    while read -r d; do echo "$(taille "$d") Mo | ${d#"$racine"/}"; done
    find "$racine" -path "$racine/.git" -prune -o -path "$racine/.claude/worktrees" -prune \
        -o -type d \( -name node_modules -o -name .venv \) -print -prune 2>/dev/null |
    while read -r d; do
        t="taille non mesurée (--tailles)"
        [ "$TAILLES" -eq 1 ] && t="$(taille "$d") Mo"
        echo "$t | ${d#"$racine"/} (sur question à part seulement)"
    done
fi

# ---------------------------------------------------------------- poste

[ "$POSTE" -eq 1 ] || exit 0

titre "Poste : espace libre"
df -h "$HOME" 2>/dev/null | tail -1

temp=""
for t in "${LOCALAPPDATA:-}/Temp" "${TEMP:-}" "${TMPDIR:-}"; do
    [ -n "$t" ] || continue
    t=$(cygpath -u "$t" 2>/dev/null || echo "$t")
    [ -d "$t" ] && { temp=$t; break; }
done

if [ -n "$temp" ]; then
    titre "Temp : $temp (dossiers de 20 Mo ou plus)"
    for d in "$temp"/*/; do
        s=$(taille "$d"); [ "${s:-0}" -ge 20 ] && echo "$s Mo | $(basename "$d")"
    done | sort -rn
    if [ -d "$temp/claude" ]; then
        titre "Temp/claude : dossiers des sessions (dernière modification, taille)"
        for d in "$temp"/claude/*/*/; do
            der=$(find "$d" -type f -printf '%TY-%Tm-%Td\n' 2>/dev/null | sort | tail -1)
            echo "${der:-vide} | $(taille "$d") Mo | ${d#"$temp"/}"
        done | sort
    fi
fi

titre "Caches des outils"
cache_outil() {  # $1 = libellé, $2 = dossier
    [ -n "$2" ] && [ -d "$2" ] && echo "$(taille "$2") Mo | $1 | $2"
}
unix() {  # chemin lu sur l'entrée, rendu au format de Git Bash
    local p; p=$(tr -d '\r\n')
    [ -n "$p" ] && { cygpath -u "$p" 2>/dev/null || echo "$p"; }
}
cache_outil "uv" "$(uv cache dir 2>/dev/null | unix)"
cache_outil "pre-commit" "${PRE_COMMIT_HOME:-$HOME/.cache/pre-commit}"
cache_outil "npm" "$(npm config get cache 2>/dev/null | unix)"
cache_outil "pip" "$(pip cache dir 2>/dev/null | unix)"
pw="${LOCALAPPDATA:-}"; [ -n "$pw" ] && pw=$(cygpath -u "$pw" 2>/dev/null)/ms-playwright
cache_outil "Playwright (sur demande seulement)" "$pw"

titre "Docker"
if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
    docker system df -v 2>/dev/null
else
    echo "Docker absent ou arrêté : démarrer Docker Desktop pour l'inventorier."
fi
if [ -n "${LOCALAPPDATA:-}" ]; then
    vhdx="$(cygpath -u "$LOCALAPPDATA" 2>/dev/null)/Docker/wsl/disk/docker_data.vhdx"
    [ -f "$vhdx" ] && echo "Disque virtuel de Docker : $(taille "$vhdx") Mo ($vhdx) ; ne rétrécit qu'après compactage"
fi
