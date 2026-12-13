#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Recherche de contre-exemples pour archive/mots_v1.py.

Compare la longueur retournee par Jeu.meilleure_suite (v1) a l'optimum
calcule par une recherche exhaustive independante sur de petits
dictionnaires generes aleatoirement (graine fixe).

Execution :
    python tests/find_counterexample_v1.py
"""

from __future__ import annotations

import importlib.util
import itertools
import os
import random
import sys
from pathlib import Path


# ---------------------------------------------------------------------------
# Chargement de la version archivee (ne pas modifier archive/mots_v1.py)
# ---------------------------------------------------------------------------

def load_v1():
    root = Path(__file__).resolve().parents[1]
    v1_path = root / "archive" / "mots_v1.py"
    spec = importlib.util.spec_from_file_location("mots_v1", v1_path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------------------
# Oracle exhaustif independant (reference brute force)
# ---------------------------------------------------------------------------

def neighbors(word: str, words: set[str], min_len: int) -> list[str]:
    """Voisins admissibles en UNE operation (interversion ou suppression)."""
    res: list[str] = []
    seen: set[str] = set()
    letters = list(word)
    # Interversions
    for i in range(len(word)):
        for j in range(i + 1, len(word)):
            if letters[i] == letters[j]:
                continue
            letters[i], letters[j] = letters[j], letters[i]
            cand = "".join(letters)
            letters[i], letters[j] = letters[j], letters[i]
            if cand in words and cand not in seen:
                seen.add(cand)
                res.append(cand)
    # Suppressions
    for i in range(len(word)):
        cand = word[:i] + word[i + 1 :]
        if len(cand) >= min_len and cand in words and cand not in seen:
            seen.add(cand)
            res.append(cand)
    return res


def exhaustive_best(start: str, words: set[str], min_len: int) -> list[str]:
    """Plus long chemin simple admissible depuis start (bruteforce DFS).

    IndÃ©pendant de v1 : pas de memo, pas de budget, pas d'heuristique.
    Tie-breaker aligne sur v1 : (longueur, -len(dernier), tuple(chemin))
    pour pouvoir comparer exactement, mais la metrique principale est la longueur.
    """
    best = [start]

    def key(path: list[str]):
        return (len(path), -len(path[-1]), tuple(path))

    def dfs(cur: str, path: list[str], visited: set[str]) -> None:
        nonlocal best
        if key(path) > key(best):
            best = list(path)
        for nb in neighbors(cur, words, min_len):
            if nb not in visited:
                visited.add(nb)
                path.append(nb)
                dfs(nb, path, visited)
                path.pop()
                visited.remove(nb)

    dfs(start, [start], {start})
    return best


def is_valid_path(path: list[str], words: set[str], min_len: int, start: str) -> tuple[bool, str]:
    """Verifie qu'un chemin est admissible selon les regles du probleme."""
    if not path:
        return False, "chemin vide"
    if path[0] != start:
        return False, f"depart {path[0]!r} != {start!r}"
    if len(set(path)) != len(path):
        return False, "repetition"
    for w in path:
        if len(w) < min_len:
            return False, f"mot trop court: {w!r}"
    # start peut etre hors dictionnaire (comportement v1), les autres non
    for w in path[1:]:
        if w not in words:
            return False, f"mot hors dictionnaire: {w!r}"
    for a, b in zip(path, path[1:]):
        ok = False
        # suppression
        if len(b) == len(a) - 1:
            for i in range(len(a)):
                if a[:i] + a[i + 1 :] == b:
                    ok = True
                    break
        # interversion
        if len(b) == len(a):
            diffs = [i for i in range(len(a)) if a[i] != b[i]]
            if len(diffs) == 2:
                i, j = diffs
                if a[i] == b[j] and a[j] == b[i]:
                    ok = True
        if not ok:
            return False, f"transition invalide: {a!r} -> {b!r}"
    return True, "ok"


# ---------------------------------------------------------------------------
# Generation de dictionnaires
# ---------------------------------------------------------------------------

def universe(alphabet: str, min_l: int, max_l: int) -> list[str]:
    words = []
    for l in range(min_l, max_l + 1):
        for tup in itertools.product(alphabet, repeat=l):
            words.append("".join(tup))
    return words


def random_dict(rng: random.Random, uni: list[str], size: int) -> set[str]:
    size = max(1, min(size, len(uni)))
    return set(rng.sample(uni, size))


# ---------------------------------------------------------------------------
# Recherche
# ---------------------------------------------------------------------------

def check_case(mod, words: set[str], min_len: int, start: str):
    """Retourne un dict de divergence ou None."""
    jeu = mod.Jeu(set(words), longueur_min=min_len)
    got = jeu.meilleure_suite(start)
    exp = exhaustive_best(start, words, min_len)

    valid_got, reason_got = is_valid_path(got, words, min_len, start)
    valid_exp, reason_exp = is_valid_path(exp, words, min_len, start)
    # L'oracle doit toujours etre valide
    assert valid_exp, f"oracle a produit un chemin invalide: {reason_exp} / {exp}"

    info = {
        "words": sorted(words),
        "min_len": min_len,
        "start": start,
        "got": got,
        "exp": exp,
        "got_len": len(got),
        "exp_len": len(exp),
        "valid_got": valid_got,
        "reason_got": reason_got,
    }

    # Divergence si v1 invalide, ou plus court, ou (meme longueur mais
    # tie-breaker different : on le signale, mais la question centrale est
    # l'optimalite en longueur).
    if (not valid_got) or (len(got) < len(exp)):
        return info
    return None


def run_random_search(mod) -> list[dict]:
    rng = random.Random(20251212)  # graine fixe, reproductible
    divergences: list[dict] = []
    cases = 0

    configs = [
        # (alphabet, min_word_len, max_word_len, dict_size_min, dict_size_max, n_dicts, min_lens)
        ("abc", 2, 4, 6, 18, 1200, [1, 2]),
        ("abcd", 2, 3, 6, 18, 800, [1, 2]),
        ("abcd", 2, 4, 8, 16, 400, [2]),
    ]

    for alphabet, lo, hi, smin, smax, n, min_lens in configs:
        if n == 0:
            continue
        uni = universe(alphabet, lo, hi)
        for _ in range(n):
            size = rng.randint(smin, min(smax, len(uni)))
            words = random_dict(rng, uni, size)
            for min_len in min_lens:
                # Tous les mots du dict comme departs + quelques departs hors dict
                starts = sorted(words)
                # Ajoute quelques mots hors dictionnaire de meme univers
                extra = [w for w in rng.sample(uni, min(3, len(uni))) if w not in words]
                starts.extend(extra)
                for start in starts:
                    if len(start) < min_len:
                        continue
                    cases += 1
                    div = check_case(mod, words, min_len, start)
                    if div is not None:
                        divergences.append(div)

    print(f"Cas testes (aleatoires) : {cases}")
    print(f"Divergences (invalidite ou sous-optimalite en longueur) : {len(divergences)}")
    return divergences


def run_structured_search(mod) -> list[dict]:
    """Quelques dictionnaires structures (classes d'anagrammes completes)."""
    rng = random.Random(99)
    divergences: list[dict] = []
    cases = 0

    # Toutes les permutations d'un mot court + quelques mots plus courts
    bases = ["abc", "abcd", "abcc", "aabc"]
    for base in bases:
        perms = sorted(set("".join(p) for p in itertools.permutations(base)))
        # Sous-ensembles de la classe + mots de longueur inferieure
        shorter_uni = universe("".join(sorted(set(base))), 1, len(base) - 1)
        for size in range(2, min(len(perms), 10) + 1):
            for _ in range(60):
                words = set(rng.sample(perms, size))
                # ajouter quelques mots courts
                extra_n = rng.randint(0, min(6, len(shorter_uni)))
                words |= set(rng.sample(shorter_uni, extra_n))
                for min_len in (1, 2):
                    for start in sorted(words):
                        if len(start) < min_len:
                            continue
                        cases += 1
                        div = check_case(mod, words, min_len, start)
                        if div is not None:
                            divergences.append(div)

    print(f"Cas testes (structures) : {cases}")
    print(f"Divergences (invalidite ou sous-optimalite en longueur) : {len(divergences)}")
    return divergences


def smallest_divergence(divergences: list[dict]) -> dict | None:
    if not divergences:
        return None
    # "Plus petit" = moins de mots dans le dict, puis chemin optimal court
    def score(d):
        return (len(d["words"]), d["exp_len"], len(d["start"]), d["start"], d["words"])
    return min(divergences, key=score)


def print_divergence(d: dict) -> None:
    print("-" * 60)
    print(f"depart   : {d['start']!r}")
    print(f"min_len  : {d['min_len']}")
    print(f"dict ({len(d['words'])} mots): {d['words']}")
    print(f"v1       : {d['got']} (len={d['got_len']}, valide={d['valid_got']}, {d['reason_got']})")
    print(f"oracle   : {d['exp']} (len={d['exp_len']})")
    print(f"ecart    : {d['exp_len'] - d['got_len']}")


# ---------------------------------------------------------------------------
# Contre-exemples figes (reproductibles)
# ---------------------------------------------------------------------------

def check_known_counterexamples(mod) -> list[dict]:
    """Contre-exemples figes (reproductibles).

    Cas observes par recherche exhaustive sur petits dictionnaires
    (graine fixe, voir run_random_search/run_structured_search).
    """
    known: list[dict] = [
        {
            # Plus petit contre-exemple observe (4 mots, classe d'anagrammes).
            # v1 renvoie un chemin de longueur 3 alors que l'optimum est 4.
            # Cause: _chemins_interversion ne conserve qu'UN chemin par anagramme
            # (le plus long vu) et ne re-explore pas quand un chemin de meme
            # longueur mene a une meilleure continuation apres suppression.
            "words": ["aabc", "abac", "baac", "baca"],
            "min_len": 1,
            "start": "abac",
            "expected_v1_len": 3,
            "expected_opt_len": 4,
        },
    ]
    divergences = []
    for case in known:
        d = check_case(mod, set(case["words"]), case["min_len"], case["start"])
        if d is None:
            print("[ECHEC] Contre-exemple fige non reproduit:", case)
            raise AssertionError("contre-exemple fige non reproduit")
        # Verifications dures sur le cas fige.
        got = mod.Jeu(set(case["words"]), longueur_min=case["min_len"]).meilleure_suite(case["start"])
        exp = exhaustive_best(case["start"], set(case["words"]), case["min_len"])
        assert len(got) == case["expected_v1_len"], ("v1 a change", got)
        assert len(exp) == case["expected_opt_len"], ("oracle inattendu", exp)
        assert len(got) < len(exp)
        assert is_valid_path(got, set(case["words"]), case["min_len"], case["start"])[0]
        print(f"Contre-exemple fige OK: start={case['start']!r} dict={case['words']} v1_len={len(got)} opt_len={len(exp)}")
        print(f"  v1     = {got}")
        print(f"  oracle = {exp}")
        divergences.append(d)
    return divergences


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    mod = load_v1()
    print("=== Recherche de contre-exemples : archive/mots_v1.py ===")
    print(f"Module charge : {mod.__file__}")
    print()

    all_div: list[dict] = []
    all_div.extend(check_known_counterexamples(mod))
    all_div.extend(run_random_search(mod))
    all_div.extend(run_structured_search(mod))

    print()
    if not all_div:
        print("AUCUN CONTRE-EXEMPLE TROUVE (sur les cas testes).")
        print()
        print("Limites de l'experience (ce n'est PAS une preuve) :")
        print(" - dictionnaires aleatoires de petite taille (<= ~18 mots),")
        print("   alphabets de 3-4 lettres, longueurs de mots 2 a 4 ;")
        print(" - quelques classes d'anagrammes structurees (permutations) ;")
        print(" - l'optimalite en longueur a ete comparee a un oracle exhaustif")
        print("   independant (DFS sur tous les chemins simples), mais seulement")
        print("   sur ces petits cas ;")
        print(" - absence de contre-exemple observe != absence de contre-exemple.")
        print()
        print("Conclusion experimentale : pas de bug d'optimalite en longueur mis")
        print("en evidence sur ces instances ; les risques identifies restent")
        print("theoriques (budget tronquant, absence de preuve formelle).")
        return 0

    # Dedupliquer
    seen = set()
    uniq = []
    for d in all_div:
        k = (d["start"], tuple(d["words"]), d["min_len"], tuple(d["got"]), tuple(d["exp"]))
        if k not in seen:
            seen.add(k)
            uniq.append(d)
    all_div = uniq

    print(f"NOMBRE TOTAL DE DIVERGENCES : {len(all_div)}")
    small = smallest_divergence(all_div)
    assert small is not None
    print()
    print("Plus petit contre-exemple (par taille de dictionnaire) :")
    print_divergence(small)

    # Verification du plus petit
    print()
    print("Verification du plus petit contre-exemple (re-execution) :")
    d2 = check_case(mod, set(small["words"]), small["min_len"], small["start"])
    assert d2 is not None, "le contre-exemple minimal n'est pas reproductible"
    assert d2["exp_len"] > d2["got_len"] or not d2["valid_got"], "divergence non confirmee"
    print("  -> divergence confirmee.")

    # Assertion dure sur le comportement observe.
    got_path = mod.Jeu(set(small["words"]), longueur_min=small["min_len"]).meilleure_suite(small["start"])
    assert len(got_path) == small["got_len"], (
        f"comportement v1 change sur le contre-exemple fige: {got_path}"
    )
    print("  -> assertion dure sur le comportement observe : OK.")

    print()
    print("Note : le contre-exemple ci-dessus est reproductible (graine fixe).")
    print("Il est rapporte dans docs/algorithm-analysis.md.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

