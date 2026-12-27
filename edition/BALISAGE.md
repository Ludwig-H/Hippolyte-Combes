# Balisage de la transcription diplomatique (spécification v1.2, décembre 2026)

But : restituer le plus fidèlement possible chaque page du *Livre-Journal* (lignes, soulignements, lettres suscrites,
traits, crochets et accolades couvrant plusieurs lignes, ratures, ajouts, blancs), de façon à ce que LaTeX
reproduise la disposition de l'autographe. Le texte est transcrit tel qu'il est écrit : graphie, accents (présents
ou absents), majuscules, ponctuation, abréviations NON développées (le développement va dans l'apparat).

## 1. Unités

- Le champ `transcription` contient **une ligne de texte par ligne manuscrite**, de haut en bas.
- Les lignes « techniques » (filets, blancs) occupent leur propre ligne et **ne sont pas numérotées**.
- Les numéros de ligne de l'apparat (`ligne:`) comptent **uniquement les lignes de texte** (1, 2, 3…), filets et blancs exclus.
- Une ligne manuscrite écrite en deux colonnes (ex. « Food : 60 c. —— Washing : 1 f. ») reste UNE ligne ; on sépare les colonnes par `\hfill`.

## 2. Balises en ligne

| Balise | Sens | Exemple |
|---|---|---|
| `\sl{…}` | souligné simple | `\sl{25 Ma.}` |
| `\sll{…}` | souligné double | `\sll{Total}` |
| `^{…}` | lettres ou chiffres suscrits (en exposant) | `M^{me}`, `8^{h}`, `lieu^{t}`, `1^{er}`, `M^{gte}` |
| `\del{…}` | mot(s) biffé(s), lisible(s) | `\del{venu}` |
| `\del{\ill}` | biffure illisible | |
| `\sur{a}{b}` | surcharge : *b* écrit par-dessus *a* | `\sur{5}{6}` |
| `\add{…}` | ajout interlinéaire (au-dessus de la ligne), placé à l'endroit où il s'insère | `ciel \add{très} bleu` |
| `\addm{…}` | ajout en marge (à gauche ou à droite) rattaché à la ligne | |
| `\inc{…}` | lecture incertaine (le mot est proposé) | `\inc{Sercus}` |
| `\ill` | un signe ou un mot illisible. `\ill[3]` indique environ trois mots illisibles. | `\sur{\ill}{5}` |
| `\lac` | lacune matérielle (papier manquant, tache masquant le texte) | |
| `\hfill` | la suite de la ligne est rejetée à droite (date de mois, montant, 2e colonne) | `\sl{25 Ma.} \hfill \sl{Juillet 1916}` |
| `\trait` | trait horizontal tiré jusqu'au bout de la ligne après un mot (remplissage) | `gde paix épandue \trait` |
| `\fr{1}{2}` | fraction à barre horizontale (empilée) ; si Hippolyte Combes écrit `1/2` avec une barre oblique, écrire `1/2` | `7^{h} \fr{1}{2}` |

Signes autographes transcrits tels quels : `&` (esperluette), `+`, `=`, `—` (tiret long), `–` (tiret court), `/`,
`"` (guillemets ou signe de répétition « idem »), `[` et `]` lorsqu'ils tiennent sur une seule ligne, `(` `)`.
Ne jamais utiliser `[ ]` pour une intervention éditoriale : utiliser `\inc`, `\ill`, `\lac` ou l'apparat.

## 3. Balises de début de ligne (disposition)

| Balise | Sens |
|---|---|
| `\ind ` | la ligne commence en retrait (alinéa) |
| `\ind[2] ` | retrait plus marqué (environ 2 unités) |
| `\centre ` | ligne centrée |
| `\droite ` | ligne entièrement rejetée à droite |

## 4. Lignes techniques (sur une ligne propre, non numérotées)

| Balise | Sens |
|---|---|
| `\filet` | trait horizontal sur toute la largeur (séparation de journées, au-dessus des comptes) |
| `\filet[g]{0.5}` | trait partiel : position g (gauche), c (centre), d (droite) ; fraction de la largeur |
| `\blanc{n}` | espace laissé blanc, d'environ n lignes d'écriture |

## 5. Signes couvrant plusieurs lignes

Placer la balise **au début de la première ligne concernée** ; `n` = nombre de lignes de texte couvertes (y compris celle-ci).

| Balise | Sens |
|---|---|
| `\crochet{n}` | grand crochet ouvrant `[` à gauche, haut de n lignes (fréquent devant les blocs de dépenses) |
| `\crochetd{n}` | grand crochet fermant `]` à droite, haut de n lignes |
| `\accolade{n}` | accolade fermante `}` à droite regroupant n lignes (éventuellement suivie d'un total : `\accolade{3}[= 2 f 50]`) |
| `\accoladeg{n}` | accolade ouvrante `{` à gauche |
| `\barre{n}` | trait vertical en marge gauche sur n lignes |
| `\equerre{n}` | équerre ouvrante ⌜ (trait horizontal en tête puis trait vertical à gauche) sur n lignes, devant les comptes |
| `\equerreb{n}` | équerre basse ⌞ (trait vertical puis trait horizontal au-dessus de la ligne), devant un nouvel alinéa |
| `\equerred{n}` | équerre fermante ⌝ à droite sur n lignes |
| `\equerreg{n}` | équerre ⌞ à gauche sur n lignes (trait vertical, puis pied sous la dernière) |

Si un crochet ouvrant `[` ne couvre qu'une ligne, l'écrire simplement dans le texte.

## 6. Exemple

```
\sl{25 Ma.} Levé \inc{dès} 8^{H} m. Bien reposé \hfill \sl{Juillet 1916}
Courte nuit, pensé très vivement à Marg^{te} —
...
\filet
\crochet{2}A M^{me} \inc{Backer}, pour repas d'hier & 4 oeufs : 1 f 75
Varia : 75 c
```

## 7. Règles de fidélité

- Les variantes de forme des lettres (s long, r ou d bouclés, etc.) ne sont pas reproduites : « s » s'écrit s. Le chiffre « 1 » mis pour « un, une » reste un chiffre.

- Ne pas corriger l'orthographe, ni restituer d'accents absents (« Aout », « chateau » restent tels quels), ni ajouter de ponctuation.
- Abréviations : transcrire la forme abrégée exacte (lettres suscrites comprises) ; les formes récurrentes figurent dans l'annexe des abréviations, et seules les formes rares ou obscures sont développées dans l'apparat.
- Mots anglais : tels qu'écrits ; le vocabulaire courant figure dans le glossaire en annexe, et seules les expressions rares ou contextuelles sont glosées dans l'apparat.
- Chiffres et montants : exactement comme écrits (`1 f 75`, `0.50 c`, `2^{f}`).
- Pour un mot douteux, utiliser `\inc{…}`. Conserver les arguments et les variantes dans les données de travail et le dossier de vérification.

## 8. Les autres champs d'une page (`donnees/pages/NNN.yaml`)

| Champ | Contenu |
|---|---|
| `date`, `mois`, `lieux`, `titre` | en-tête de la page de gauche ; le titre dit en quelques mots ce que la page raconte |
| `lecture` | la page en français courant, exportée dans `transcriptions/livre_journal_lecture_suivie.md` |
| `apparat` | notes complètes avec `ligne`, `lemme` (les mots de la ligne, tels quels), `type`, `note` et, si nécessaire, `marge`. Chaque ligne comportant un `\inc{}` doit être documentée dans les données. |
| `critique` | remarque, seulement quand la photographie ne suffit pas (verso blanc, journée qui continue) |
| `historique` | commentaire, de 40 à 90 mots |
| `sources` | références complètes de ce que le commentaire cite |

Dans `lecture`, le premier signe de la ligne dit ce qu'elle est, suivi d'une espace : `=` ouvre une journée (`= Mardi 25 juillet
1916`) ; `+` continue la phrase ou la journée de la page précédente ; `$` donne les dépenses ; sans signe, un paragraphe. Un mot
ajouté pour lier la phrase est entre crochets ; `(?)` suit un mot de lecture incertaine ; `[…]` remplace un mot illisible.

Employer `\del{}` seulement quand un trait a été tiré exprès sur le mot. Un mot noirci par une bavure, une
plume trop chargée ou l'humidité se transcrit normalement, sans note dans le livre.

## 9. Notes destinées au lecteur

Le champ `note` contient l'explication complète, conservée dans le YAML et dans l'export JSON.
Le champ facultatif `marge` règle l'impression dans le livre et le livret A4.

| Valeur de `marge` | Effet |
|---|---|
| champ absent | imprimer les types `abreviation`, `emprunt`, `autre`, `correction`, `compte`, `signe` et `disposition` |
| `true` | imprimer la note intégrale, quel que soit le type |
| `false` | réserver cette entrée au dossier et aux données |
| texte | imprimer cette formulation courte avec le même mot et le même numéro de ligne |

Donner en marge ce qui aide à comprendre un mot, une date ou une somme. Les signes de la transcription
suffisent en général à signaler les ajouts, les ratures et les lectures incertaines. Les mentions automatiques
tirées du balisage restent disponibles dans `Rangee.notes_auto` pour la vérification.
