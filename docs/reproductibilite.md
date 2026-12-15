# Reproductibilité du binaire — investigation et procédure (Phase 1)

> État au 2026-12-15 (Windows 11, Lean 4.36.0, clang/lld de la toolchain
> épinglée, dépôt au commit `26a3c9c` + chantier Phase 1 en cours).

## Constat initial

Trois relinks successifs du même exe (objets inchangés, seul le fichier
`.exe` supprimé entre chaque `lake build mots_verifie`) donnaient trois
SHA-256 différents :

| Relink | SHA-256 (préfixe) |
|---|---|
| 1 | `F77CB0A2…0C484` |
| 2 | `C2173A70…28B5` |
| 3 | `DF964325…182C` |

Taille constante : 152 576 000 octets.

## Cause racine (mesurée)

Comparaison octet à octet des relinks 2 et 3 : **différence limitée à
l'horodatage COFF de l'en-tête PE** (4 octets à l'offset `0x80`,
`TimeDateStamp` = heure du lien). Le lieur est `lld-link` (via le pilote
clang de la toolchain) ; sans indication, il horodate le lien à l'heure
courante. Le relink 1 présentait en outre un écart de layout ponctuel
(section `.rdata` : `vsize` differant de `0x80`, ~6,9 Mio d'octets
différents par des décalages d'adresses virtuelles) — observé une fois,
non reproduit depuis (voir ci-dessous) ; cause non déterminée, à
surveiller.

## Procédure déterministe

`SOURCE_DATE_EPOCH=0` dans l'environnement du lien : lld écrit alors un
horodatage nul et, à chemin de sortie identique (le nom de sortie est
embarqué dans `.rdata`), trois relinks manuels via le fichier de
réponses Lake sont **bit-identiques** (SHA-256
`121FB339…EE5C` pour une sortie temporaire donnée).

Double clean-build complet de nos modules (dossier `lean/.lake/build`
supprimé entre les deux, `SOURCE_DATE_EPOCH=0`, même machine et même
chemin) : exe et oleans identiques entre les deux builds.

| Artefact | SHA-256 |
|---|---|
| `mots_verifie.exe` | `CE33B280F7750DE7E3B5EDC8D56679678D501952B85A9D9C3ADBAC0490BEDA99` |
| `Mots/Basic.olean` | `B705CBF466E9A880C40EFFBD20295EEDD615F82950EE83C5BBD234F9B866928D` |
| `Mots/Order.olean` | `6B3BC851520C35423F9EF91D3A68B07825BFA1C5186C8E08DFD7C21D7CFBAA8B` |
| `Mots/Search.olean` | `06395527B0E3943D78DFD1BFB93C0E182B5FDE86ECA93CC512CE498F7C72F325` |
| `Mots/DP.olean` | `2AEF003C866817A486AF91EF095D122E1A56B272A833AA423C50C87DB3445402` |
| `Mots/Spec.olean` | `CB4757903B837A94D31A89A1BB7D9FFAB6DF7E8D31ABA6507D8759F8509737DD` |
| `Mots/Verify.olean` | `26995CF1E0ACC421289DD9AA4F20B595B6F49730D6F8BDEC96B3F6E895ADCEF7` |
| `Main.olean` | `961BF121AB5DC55554E67A0729AF64EAD0E6F9FA3493C2E8000387AFD4F17799` |

La CI pose `SOURCE_DATE_EPOCH: "0"` sur l'étape de compilation Lean
(`.github/workflows/certification.yml`) ; sur Linux, la reproductibilité
n'a pas été mesurée (les builds ELF ne portent pas d'horodatage
équivalent, mais ce n'est pas démontré ici).

## Limites de l'affirmation

- Reproductibilité démontrée **dans le même environnement** (même
  machine, même chemin absolu du dépôt, même toolchain, mêmes objets
  de dépendances issus du cache Mathlib). La reproductibilité
  cross-machine / cross-chemin n'est **pas** établie : le chemin de
  sortie est embarqué dans le binaire, et les objets de dépendances ne
  sont pas reconstruits ici.
- L'écart de layout ponctuel du relink 1 reste inexpliqué ; la
  procédure ci-dessus l'a écarté sur 5 relinks/builds consécutifs, sans
  le prouver impossible.
- En conséquence, l'épinglage `--moteur-sha256` conserve son sens
  (artefact distribué identifié par son hash), et un hash de release
  doit être produit par la procédure ci-dessus puis revérifié avant
  distribution (`tools/release_manifest.py`).
