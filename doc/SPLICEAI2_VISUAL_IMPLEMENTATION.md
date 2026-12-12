# SpliceAI2 et `SpliceAI2-visual` : documentation technique pour la relecture de David Baux

> **Où trouver le code** : la branche de travail est `spliceai2-visual` sur le fork `hakim-bouazzaoui/MobiDetails`. Elle part de `vidboda/MobiDetails@master`, au commit `d38ec39`.
>
> **À quoi sert ce document** : il accompagne la présentation HTML interactive `doc/spliceai2_presentation_david.html`. Là où la présentation donne la vue d'ensemble, ce fichier entre dans le détail : la carte complète des 84 colonnes du TSV SpliceAI2, un exemple réel décodé ligne par ligne, et surtout la raison d'être de chaque règle et de chaque seuil, en s'appuyant sur le code de `MobiDetailsApp/md_utilities.py` et sur le preprint SpliceAI2. Les extraits de code sont copiés tels quels depuis `HEAD`, avec leur chemin et leurs numéros de lignes.
>
> **Attention avant toute fusion** : il ne faut pas fusionner cette branche telle quelle dans `vidboda/MobiDetails`. Elle contient deux commits qui servent uniquement à contourner des problèmes de droits sur la VM `mddev` (`0cd3b58` et `28ad8ee`). Ils sont décrits en [Section 7](#7-deux-modifications-propres-à-mddev-à-ne-pas-envoyer-en-production) et doivent être retirés au moment de préparer la branche de PR.

---

## Table des matières
1. [Vue d'ensemble : ce que la branche apporte et ce qu'elle laisse intact](#1-vue-densemble--ce-que-la-branche-apporte-et-ce-quelle-laisse-intact)
2. [Les 84 colonnes du TSV SpliceAI2, et un exemple réel décodé](#2-les-84-colonnes-du-tsv-spliceai2-et-un-exemple-réel-décodé)
3. [Le backend pas à pas : extraits de code et raisons de chaque choix](#3-le-backend-pas-à-pas--extraits-de-code-et-raisons-de-chaque-choix)
4. [Ce qui est affiché, où, et pourquoi le SVG ne montre que des données réelles](#4-ce-qui-est-affiché-où-et-pourquoi-le-svg-ne-montre-que-des-données-réelles)
5. [Le visualiseur Sashimi SVG, la piste `A C G T` et les ressources serveur](#5-le-visualiseur-sashimi-svg-la-piste-a-c-g-t-et-les-ressources-serveur)
6. [Tests automatisés et vérifications (43/43)](#6-tests-automatisés-et-vérifications-4343)
7. [Deux modifications propres à `mddev`, à ne pas envoyer en production](#7-deux-modifications-propres-à-mddev-à-ne-pas-envoyer-en-production)
8. [Pour la suite : un serveur pour calculer SpliceAI2 à la volée sur les indels absentes (les 2 modèles Hugging Face)](#8-pour-la-suite--un-serveur-pour-calculer-spliceai2-à-la-volée-sur-les-indels-absentes-les-2-modèles-hugging-face)

---

## 1. Vue d'ensemble : ce que la branche apporte et ce qu'elle laisse intact

### 1.1 Ce que la branche apporte

1. **Lecture du TSV précalculé SpliceAI2 en tenant compte du brin.** Le fichier fait 84 colonnes, en GRCh38, avec un jeu pour les SNV et un autre pour les indels. MobiDetails interroge le bon fichier tabix selon le type de variant, puis garde la ligne qui correspond au brin du transcrit affiché. Au passage, si un gène codant chevauchant sur le **brin opposé** reçoit un score fort (`score >= 0.25`), on le note pour pouvoir prévenir l'utilisateur.

2. **Une interprétation qui ne montre que ce que le TSV contient.** Les jonctions prédites (`JG`/`JL`, la partie 2D du modèle) et les sites prédits (`DG`/`DL`/`AG`/`AL`, la partie 1D) sont replacés sur les bornes d'exons RefSeq du transcrit affiché, lues dans `VariantValidator/genes/{GENE}.json`. Aucun score n'est inventé ni extrapolé : si une valeur n'est pas dans le TSV, elle n'apparaît pas comme un chiffre à l'écran.

3. **Deux niveaux de lecture dans l'interface.** Le tableau `#spliceai2_outcomes_table` résume les conséquences prédites sur l'ARNm. Il s'affiche dès qu'un impact est prédit et il est repris dans le rapport PDF de MobiDetails. Pour qui veut les chiffres bruts, le tableau complet `#spliceai2_full_table` (les trois meilleurs résultats de chaque catégorie, donc l'intégralité des 84 colonnes) reste disponible dans un panneau repliable, `Toggle full SpliceAI2 results`.

4. **Deux alertes, réglées pour ne pas crier au loup.**
   * **Gène sur le brin opposé (`#spliceai2_antisense_alert`)** : quand le brin opposé porte un impact `>= 0.25`, l'alerte propose un lien direct vers la fiche MobiDetails de ce variant si elle existe déjà en base (on a ajouté `c.strand` à `otherIds` pour le savoir). Sinon, elle affiche les identifiants `ENSG...` des gènes chevauchants, lus localement dans `protein_coding_genes.tsv` avec un lien Ensembl, ainsi qu'un pseudo-VCF GRCh38 prêt à copier.
   * **Autre transcrit `NM_` du même gène (`#spliceai2_alt_tx_alert`, `|Δ| >= 0.25`)** : l'alerte ne s'affiche que si un autre `NM_` géré par MobiDetails apporte vraiment une information nouvelle, c'est-à-dire s'il possède un site canonique ou une jonction absents du `NM_` affiché, ou si l'exon touché n'a pas la même géométrie `(c3, c5)` sur les deux transcrits.

5. **Le visualiseur interactif `SpliceAI2-visual`, en SVG natif et sans aucune bibliothèque JavaScript supplémentaire.**
   * Il empile les pistes `Mutant (ALT)`, `Wild-Type (REF)` et `1D Sites (ALT)`, cette dernière graduée de `0.0` à `1.0` et alimentée uniquement par les scores réels du TSV. En dessous viennent le modèle de gène RefSeq et, sur demande, une **piste de séquence `A C G T`** (l'option B de la présentation, servie par `POST /spliceai2_seq` à partir de `hg38.2bit`).
   * Le déplacement reste fluide et ne se déforme pas : on calcule une seule fois, au chargement, une correspondance entre coordonnées génomiques et coordonnées d'affichage (`u(g) <-> g(u)`), et un `<clipPath>` délimite la zone de tracé. L'utilisateur dispose des boutons `+/-`, `±45 bp`, `Reset` et `All exons`, du zoom par `Ctrl+molette`, et d'un export **SVG** autonome de `980 x 400` sur fond blanc, signé du filigrane `MobiDetails - SpliceAI2 Visual`.

Le diagramme ci-dessous résume l'architecture bout en bout de la branche : ressources disque locales interrogées en lecture seule, modules Python impliqués, séparation stricte entre `external_data` (format JSON de l'API inchangé) et `internal_data`, puis composants rendus côté navigateur dans `variant.html` et `md_variant.js`.

```mermaid
flowchart TD
    subgraph DISK["1. Ressources disque locales (/data/MobiDetails/resources)"]
        D_SNV[("snv/chr*.filtered.tsv.bgz + snv/spliceai2_covered.bed.gz")]
        D_INDEL[("indel/chr*.filtered.tsv.bgz (indels précalculées non nulles)")]
        D_GENES[("protein_coding_genes.tsv (coordonnées GENCODE)")]
        D_VV[("VariantValidator/genes/{GENE}.json (exons RefSeq)")]
        D_2BIT[("hg38.2bit (génome GRCh38)")]
    end

    subgraph BACKEND["2. Modules Python (compatibles Python 3.6.8)"]
        API["api.py : variant() - bloc SpliceAI2 + SQL otherIds (c.strand) & result_all_genes"]
        MDU_TAB["md_utilities.py : get_value_from_tabix_file() (SpliceAI2 & SpliceAI2Bed)"]
        MDU_VV["md_utilities.py : get_gene_exons_from_vv_json() (ouverture unique)"]
        MDU_PARSE["md_utilities.py : parse_spliceai2_record() (règles 1-4 + plotData)"]
        MDU_ALERTS["md_utilities.py : build_spliceai2_antisense_info() & find_spliceai2_alt_transcripts()"]
        AJAX["ajax.py : POST /spliceai2_seq (CSRF, regex, twobitreader <= 600 bp)"]
    end

    subgraph CONTRACT["3. Structures de données Jinja2 / API"]
        EXT["external_data['splicingPredictions'] : uniquement spliceai2Summary (format API inchangé)"]
        INT["internal_data['splicingPredictions'] : spliceai2SummaryColor, spliceai2Top1D, spliceai2Visual, spliceai2Antisense, spliceai2AltTranscripts (+ noMatch.spliceai2)"]
    end

    subgraph FRONT["4. Interface variant.html et moteur client md_variant.js (ES5)"]
        UI_BANNERS["2 bandeaux W3.CSS : #spliceai2_antisense_alert & #spliceai2_alt_tx_alert"]
        UI_TABLES["3 tables : #splicing_table, #spliceai2_outcomes_table (+ PDF), #spliceai2_full_table (84 cols)"]
        UI_SVG["Bloc SVG #sai2_visual_block (#sai2_svg) : ALT, REF, 1D Sites, RefSeq, piste A C G T"]
        JS["md_variant.js : carte u(g), zoom/pan, export SVG, cache 500 bp + vérification REF"]
    end

    D_SNV --> MDU_TAB
    D_INDEL --> MDU_TAB
    D_VV --> MDU_VV
    D_GENES --> MDU_ALERTS
    D_2BIT --> AJAX

    API --> MDU_TAB
    MDU_TAB --> API
    API --> MDU_VV
    MDU_VV --> MDU_PARSE
    MDU_VV --> MDU_ALERTS
    MDU_TAB --> MDU_PARSE
    MDU_TAB --> MDU_ALERTS

    API --> EXT
    MDU_PARSE --> INT
    MDU_ALERTS --> INT
    API --> INT

    EXT --> UI_TABLES
    INT --> UI_BANNERS
    INT --> UI_TABLES
    INT --> UI_SVG
    UI_SVG <--> JS
    JS -->|"POST X-CSRFToken"| AJAX
    AJAX -->|"JSON {chrom, start, end, seq}"| JS

    classDef disk fill:#f1f5f9,stroke:#475569,color:#0f172a,stroke-width:1.5px
    classDef backend fill:#eff6ff,stroke:#2563eb,color:#1e3a8a,stroke-width:1.5px
    classDef contract fill:#f0fdf4,stroke:#16a34a,color:#14532d,stroke-width:1.5px
    classDef ui fill:#fffbeb,stroke:#d97706,color:#78350f,stroke-width:1.5px

    class D_SNV,D_INDEL,D_GENES,D_VV,D_2BIT disk
    class API,MDU_TAB,MDU_VV,MDU_PARSE,MDU_ALERTS,AJAX backend
    class EXT,INT contract
    class UI_BANNERS,UI_TABLES,UI_SVG,JS ui
```

### 1.2 Ce qui ne change pas (aucune régression attendue)

* **Aucune nouvelle dépendance.** Côté Python, `requirements.txt` n'a pas bougé : tout repose sur `tabix`, `twobitreader`, `Flask-WTF`, `PyYAML` et `psycopg2`, déjà présents. Côté navigateur, le code est écrit en JavaScript ES5 strict (ni `let`, ni `const`, ni `=>`, ni backticks) et s'appuie uniquement sur W3.CSS et sur l'instance DataTables 1.11.5 déjà en place.
* **Compatibilité stricte avec Python 3.6.8.** Tous les fichiers `.py` passent `ast.parse(..., feature_version=(3, 6))` : pas d'opérateur `:=`, pas d'annotations PEP 604/585, et le formatage se fait avec `.format()`.
* **Le format JSON `external_data` est inchangé.** La seule clé SpliceAI2 qui y figure est l'historique `external_data['splicingPredictions']['spliceai2Summary']`, ce qui ne casse aucun client de l'API. Toutes les nouvelles structures sont rangées dans `internal_data['splicingPredictions']` : `spliceai2SummaryColor`, `spliceai2Top1D`, `spliceai2Visual`, `spliceai2Antisense` et `spliceai2AltTranscripts`.
* **Les routes de création et l'ancien `SpliceAI-visual` sont intacts.** Rien n'a été modifié dans `api_variant_g_create`, `api_create_vcf_str`, le bedGraph SpliceAI v1.3, IGV.js ou AbSplice.
* **Style et sécurité.** Les nouveaux panneaux d'alerte sont de simples blocs W3.CSS qui laissent l'auto-échappement Jinja2 actif. La macro `danger()` a été volontairement laissée de côté, parce qu'elle passe par `{% autoescape false %}`. L'endpoint `POST /spliceai2_seq` valide ses paramètres par expressions régulières et profite de la protection CSRF déjà configurée dans l'application.

### 1.3 Fichiers modifiés ou ajoutés par rapport à `origin/master`

| Fichier | Type | Ce qui change | Diff exact (`--numstat`) |
|---|---|---|---|
| `MobiDetailsApp/sql/md_resources.yaml` | Modifié | Ajout de `urls.ensembl_g`, pour les liens Ensembl Gene de l'alerte sur le brin opposé | `+1 / -0` |
| `MobiDetailsApp/md_utilities.py` | Modifié | Lecture tabix SpliceAI2 selon le brin, cache de `protein_coding_genes.tsv`, lecture de `{GENE}.json` en une seule ouverture, décodage des 84 colonnes et règles d'interprétation (filtre des échos préexistants, extension d'exon à `300 bp` par défaut ou `1 000 bp` quand la borne canonique est abolie via `_get_spliceai2_abolished_anchors`, exitrons, appariement des sites 1D, fusion des boîtes en double, arcs des pertes non canoniques), cadrage `local_exons`/`coreRegion` et détection des autres `NM_`. Le fichier contient aussi les 2 contournements propres à `mddev`, à retirer avant la production | `+2103 / -6` |
| `MobiDetailsApp/api.py` | Modifié | Remplissage de `internal_data`, ajout de `c.strand` dans `otherIds`, correction du test `mapped_canonical`, sélection de `canonical`/`variant_creation` dans `result_all_genes`, et bloc `# SpliceAI2` dans `variant()` | `+111 / -31` |
| `MobiDetailsApp/ajax.py` | Modifié | Nouvel endpoint `POST /spliceai2_seq`, qui renvoie au plus `600 bp` de séquence GRCh38 lue dans `hg38.2bit` avec `twobitreader` | `+60 / -1` |
| `MobiDetailsApp/templates/md/variant.html` | Modifié | Alertes brin opposé et autres `NM_`, ligne dans `#splicing_table`, tableaux `#spliceai2_outcomes_table` et `#spliceai2_full_table`, barre d'outils et conteneur SVG `#sai2_visual_block`, cache-buster `?20261211f` | `+191 / -18` |
| `MobiDetailsApp/templates/base.html` | Modifié | Cache-buster `?20261211` sur `md.css` | `+1 / -1` |
| `MobiDetailsApp/static/javascript/md_variant.js` | Modifié | Export PDF de `#spliceai2_outcomes_table` et tout le moteur Sashimi SVG : carte de coordonnées `u(g)`, cadrage automatique `get_sai2_auto_range`, étiquette du variant en `Arial` 9.5, `resolve_corner_anchor` capable de lire des `oid` joints par virgule, `<clipPath>`, zoom et déplacement, export SVG, piste `A C G T` avec cache par blocs de 500 bp | `+1945 / -8` |
| `MobiDetailsApp/static/styles/md.css` | Modifié | Styles compatibles W3.CSS pour `#sai2_toolbar`, `#sai2_plot_wrap`, `#sai2_hover_tip`, `.sai2-dragging`, `#spliceai2_outcomes_table` et `.sai2-seq-base` | `+143 / -0` |
| `tests/test_md_utilities.py` | Modifié | 9 tests Python purs pour SpliceAI2 : brin `-`, pseudo-exon, exon 14 réel de *MET*, cadrage `coreRegion`/`autoRegion` avec un intron de 60 kb, gènes chevauchants `MUTYH`/`TOE1`, ouverture unique du JSON VariantValidator, autres `NM_` sans bruit, une série de 6 cas de non-régression dont `MET:c.-14-17T>A`, et le contrôle du plafond `300 bp / 1 000 bp` sur 5 cas `+`/`-` (total `43/43` tests SpliceAI2) | `+1182 / -0` |
| `tests/test_spliceai2_seq.py` | **Nouveau** | 22 tests isolés pour `POST /spliceai2_seq` : validation, CSRF, découpage 0-based avec `twobitreader`, réponses HTTP 400/404/405/503, présence de `plotData.ref/alt` | `+445 / -0` |
| `tests/test_spliceai2_acgt_js.js` | **Nouveau** | 12 tests Node.js (`vm.runInNewContext`) : piste `A C G T` (`GT`/`AG` sur brins `+` et `-`, `True Genomic Scale`, couleurs IGV, indels en complément inverse, contrôle de `REF`, cache de 500 bp), cadrages `coreRegion`/`autoRegion`, étiquette du variant, export SVG, et ancrage par `resolve_corner_anchor` sur un `oid` fusionné `'o1,o2'` | `+821 / -0` |

> **Total `git diff --stat origin/master`** : les **11 fichiers d'application et de tests** ci-dessus totalisent **`+7003 / -65`**. Le dossier `doc/` rassemble ce guide illustré (`doc/SPLICEAI2_VISUAL_IMPLEMENTATION.md`), la présentation HTML interactive (`doc/spliceai2_presentation_david.html`) et les 18 illustrations de `doc/img/spliceai2/`.

---

## 2. Les 84 colonnes du TSV SpliceAI2, et un exemple réel décodé

### 2.1 Organisation des 84 colonnes (index 0-based `0..83`)

Chaque ligne des fichiers `snv/chr{chr}.filtered.tsv.bgz` et `indel/chr{chr}.filtered.tsv.bgz` compte exactement **84 colonnes** séparées par des tabulations. Elles se regroupent en quatre familles :
* **5 colonnes d'identification (`0..4`)** : le variant lui-même et le brin du gène codant pour lequel il a été scoré.
* **4 blocs 1D de 12 colonnes (`5..52`)**, un par catégorie de site (`DG`, `DL`, `AG`, `AL`). Chaque bloc donne les 3 sites les plus touchés, rangés par `delta` décroissant. Pour un bloc commençant à `base`, on trouve dans l'ordre les trois deltas (`base+0..2`), les trois scores sauvages WT/REF (`base+3..5`), les trois scores mutants MT/ALT (`base+6..8`), puis les trois distances génomiques signées au variant (`base+9..11`).
* **2 blocs 2D de 15 colonnes (`53..82`)**, un pour les jonctions gagnées (`JG`) et un pour les jonctions perdues (`JL`). Même principe, avec les 3 jonctions les plus touchées : deltas (`base+0..2`), scores REF (`base+3..5`), scores ALT (`base+6..8`), distance au site donneur (`base+9..11`) et distance au site accepteur (`base+12..14`).
* **1 colonne de synthèse (`83`)** : le score résumé, qui vaut le plus grand des deltas 1D. MobiDetails sait où le trouver grâce à `external_tools['SpliceAI2']['summary_score_col'] = 83`, déclaré dans `MobiDetailsApp/sql/md_resources.yaml:1010-1016`.

| Index 0-based | Bloc | Champs (rang 1, 2, 3) | Signe / Type | Interprétation dans MobiDetails |
|---|---|---|---|---|
| `0` | Métadonnées | `chrom` | str (`chr7`) | Chromosome GRCh38 |
| `1` | Métadonnées | `pos` | int 1-based | Position VCF GRCh38 (`record[1] == str(var['pos'])`) |
| `2` | Métadonnées | `ref` | str | Allèle REF GRCh38 |
| `3` | Métadonnées | `alt` | str | Allèle ALT GRCh38 |
| `4` | Métadonnées | `strand` | `+` ou `-` | Brin du transcrit ; filtré dans `get_value_from_tabix_file` |
| `5..7` | **DG** (base `5`) | `DG_delta_1, DG_delta_2, DG_delta_3` | `+1` / `don` | Delta Donor Gain (`> 0.0` actif ; `-0.0` = emplacement vide) |
| `8..10` | **DG** | `DG_ref_1, DG_ref_2, DG_ref_3` | float `[0, 1]` | Usage WT (racine cubique) |
| `11..13` | **DG** | `DG_alt_1, DG_alt_2, DG_alt_3` | float `[0, 1]` | Usage MT (racine cubique) |
| `14..16` | **DG** | `DG_dist_1, DG_dist_2, DG_dist_3` | int (`-32761` = vide) | `gPos = pos_int + dist` (sur brins `+` et `-`) |
| `17..19` | **DL** (base `17`) | `DL_delta_1, DL_delta_2, DL_delta_3` | `-1` / `don` | Delta Donor Loss |
| `20..22` | **DL** | `DL_ref_1, DL_ref_2, DL_ref_3` | float `[0, 1]` | Usage WT |
| `23..25` | **DL** | `DL_alt_1, DL_alt_2, DL_alt_3` | float `[0, 1]` | Usage MT |
| `26..28` | **DL** | `DL_dist_1, DL_dist_2, DL_dist_3` | int | `gPos = pos_int + dist` |
| `29..31` | **AG** (base `29`) | `AG_delta_1, AG_delta_2, AG_delta_3` | `+1` / `acc` | Delta Acceptor Gain |
| `32..34` | **AG** | `AG_ref_1, AG_ref_2, AG_ref_3` | float `[0, 1]` | Usage WT |
| `35..37` | **AG** | `AG_alt_1, AG_alt_2, AG_alt_3` | float `[0, 1]` | Usage MT |
| `38..40` | **AG** | `AG_dist_1, AG_dist_2, AG_dist_3` | int | `gPos = pos_int + dist` |
| `41..43` | **AL** (base `41`) | `AL_delta_1, AL_delta_2, AL_delta_3` | `-1` / `acc` | Delta Acceptor Loss |
| `44..46` | **AL** | `AL_ref_1, AL_ref_2, AL_ref_3` | float `[0, 1]` | Usage WT |
| `47..49` | **AL** | `AL_alt_1, AL_alt_2, AL_alt_3` | float `[0, 1]` | Usage MT |
| `50..52` | **AL** | `AL_dist_1, AL_dist_2, AL_dist_3` | int | `gPos = pos_int + dist` |
| `53..55` | **JG** (base `53`) | `JG_delta_1, JG_delta_2, JG_delta_3` | `+1` / 2D | Delta Junction Gain |
| `56..58` | **JG** | `JG_ref_1, JG_ref_2, JG_ref_3` | float `[0, 1]` | Usage jonction WT |
| `59..61` | **JG** | `JG_alt_1, JG_alt_2, JG_alt_3` | float `[0, 1]` | Usage jonction MT |
| `62..64` | **JG** | `JG_dDist_1, JG_dDist_2, JG_dDist_3` | int | `dPos = pos_int + donor_dist` |
| `65..67` | **JG** | `JG_aDist_1, JG_aDist_2, JG_aDist_3` | int | `aPos = pos_int + acceptor_dist` |
| `68..70` | **JL** (base `68`) | `JL_delta_1, JL_delta_2, JL_delta_3` | `-1` / 2D | Delta Junction Loss |
| `71..73` | **JL** | `JL_ref_1, JL_ref_2, JL_ref_3` | float `[0, 1]` | Usage jonction WT |
| `74..76` | **JL** | `JL_alt_1, JL_alt_2, JL_alt_3` | float `[0, 1]` | Usage jonction MT |
| `77..79` | **JL** | `JL_dDist_1, JL_dDist_2, JL_dDist_3` | int | `dPos = pos_int + donor_dist` |
| `80..82` | **JL** | `JL_aDist_1, JL_aDist_2, JL_aDist_3` | int | `aPos = pos_int + acceptor_dist` |
| `83` | **Summary** | `summary_score` | float `[0, 1]` | Score résumé (`thresholds` : `0.1 / 0.25 / 0.5`) |

![Organisation proportionnelle des 84 colonnes du TSV SpliceAI2 (index 0 à 83)](img/spliceai2/plate_tsv_84cols.svg)

*Figure 2.1 - Découpage proportionnel des 84 colonnes du fichier TSV SpliceAI2 (index 0-based `0..83`) : 5 colonnes de métadonnées, 4 blocs 1D de 12 colonnes (`DG`, `DL`, `AG`, `AL`), 2 blocs 2D de 15 colonnes (`JG`, `JL`) et la colonne de synthèse `83` (`summary_score`).*

#### Les trois niveaux de score et leurs couleurs (`md_resources.yaml:1081-1083`, `md_utilities.py:1213-1225`)

Les trois seuils configurés sont `spliceai2_min = 0.1`, `spliceai2_mid = 0.25` et `spliceai2_max = 0.5`. Ils ne sortent pas de nulle part : ils reprennent les paliers que le preprint SpliceAI2 utilise dans ses Figures 3 et 4, à partir de la sélection purificatrice dans les grandes cohortes, de la protéomique plasmatique de l'UK Biobank et des maladies rares de Genomics England. Le détail est donné à la fin de la [Section 3.4](#34-traduire-les-prédictions-en-conséquences-dépissage-parse_spliceai2_record-md_utilitiespy3761-4981).

La fonction `get_splice_predictor_color('spliceai2', val)` utilise des inégalités strictes : au-dessus de `0.5` le score est rouge (`#FF0000`), au-dessus de `0.25` orange (`#FF6020`), au-dessus de `0.1` jaune (`#FFA020`), et vert (`#00A020`) pour tout ce qui reste à `0.1` ou moins.

### 2.2 Exemple réel décodé : `NM_000245.4(MET):c.3028+1G>A`

Cet exemple est une vraie ligne du fichier tabix GRCh38, reprise telle quelle dans le test unitaire `tests/test_md_utilities.py:1817-1867`. Il montre bien comment une seule mutation, qui détruit le site donneur canonique de l'exon 14 de *MET*, produit à la fois un saut d'exon et deux sites donneurs cryptiques qui entrent en compétition.
* **Le variant** : `chr7:116771990 G>A`, brin `+`, score résumé `0.9` (colonne `83`).
* **Les exons RefSeq voisins sur `NM_000245.4`** :
  * **Exon 13** : `116771500..116771654`. Son site donneur, au sens de STAR, est `c5 = 116771655`, à `-335 bp` du variant.
  * **Exon 14** : `116771849..116771989`, soit `141 bp`. Son accepteur est `c3 = 116771848` (`-142 bp`) et son donneur `c5 = 116771990` (`+0 bp`), c'est-à-dire exactement la base mutée.
  * **Exon 15** : `116774881..116775111`. Son accepteur est `c3 = 116774880`, à `+2890 bp`.

**Les valeurs brutes des 84 colonnes :**
* `0..4` (Meta) : `['chr7', '116771990', 'G', 'A', '+']`
* `5..16` (DG) : `['0.4', '0.25', '0.04', '0.08', '0.02', '0.01', '0.48', '0.27', '0.05', '-79', '129', '-64']`
* `17..28` (DL) : `['0.9', '0.02', '0.01', '0.9', '0.89', '0.88', '0.0', '0.87', '0.87', '0', '-335', '3122']`
* `29..40` (AG) : `['0.01', '0.01', '0.0', '0.05', '0.05', '0.01', '0.07', '0.05', '0.01', '1128', '4626', '108']` *(le rang 3 est filtré car `delta = 0.0`)*
* `41..52` (AL) : `['0.12', '0.02', '0.01', '0.87', '0.89', '0.87', '0.74', '0.86', '0.86', '-142', '2890', '5398']`
* `53..67` (JG) : `['0.56', '0.42', '0.27', '0.08', '0.07', '0.02', '0.64', '0.48', '0.28', '-335', '-79', '129', '2890', '2890', '2890']`
* `68..82` (JL) : `['0.87', '0.2', '0.07', '0.87', '0.87', '0.07', '0.0', '0.67', '0.0', '0', '-335', '0', '2890', '-142', '5398']`
* `83` (Summary) : `'0.9'`

**Ce que `parse_spliceai2_record` en tire :**

| ID | Signal lu dans le TSV | Coordonnées `gPos = pos + dist` | Conséquence (`feat`) | Delta 2D (`jSub`) | Site 1D associé (`sDelta`, `sSub`) | Effet sur l'ARNm et sur le cadre de lecture |
|---|---|---|---|---|---|---|
| `o1` | `JG[1]` | `116771655` (Ex13 `c5`) -> `116774880` (Ex15 `c3`) | `Exon 14 skipping:` | `+0.56` (`from 0.08 to 0.64`) | `-` | `-141 bp deletion of Exon 14` (**`multiple of 3 bp, frame-preserving length`**) |
| `o2` | `JG[2]` + `DG[1]` | `116771911` (Ex14 `-79`) -> `116774880` (Ex15 `c3`) | `Cryptic 5'ss (Exon 14, -79 bp):` | `+0.42` (`from 0.07 to 0.48`) | `+0.40` (`DG, -79`) | `-79 bp exon truncation at Exon 14 5'ss` (**`not a multiple of 3 bp, frameshift if coding`**) |
| `o3` | `JG[3]` + `DG[2]` | `116772119` (Ex14 `+129`) -> `116774880` (Ex15 `c3`) | `Cryptic 5'ss (Exon 14, +129 bp):` | `+0.27` (`from 0.02 to 0.28`) | `+0.25` (`DG, +129`) | `+129 bp exon extension at Exon 14 5'ss` (**`multiple of 3 bp, frame-preserving length; check PTC`**) |
| `l1` | `JL[1]` + `DL[1]` | `116771990` (Ex14 `c5`) -> `116774880` (Ex15 `c3`) | `Canonical loss (Exon 14->Exon 15):` | `-0.87` (`from 0.87 to 0.00`) | `-0.90` (`DL, +0`) | Perte complète : comme `alt < 0.02`, la jonction devient un arc fantôme (`lostGhost: True`) dans `altJxns` |
| `l2` | `JL[2]` + `AL[1]` | `116771655` (Ex13 `c5`) -> `116771848` (Ex14 `c3`) | `Canonical loss (Exon 13->Exon 14):` | `-0.20` (`from 0.87 to 0.67`) | `-0.12` (`AL, -142`) | Sert à calculer la hauteur réduite de l'exon 14, `altScale = round(0.67 / 0.87, 3) = 0.77`, tirée directement des scores du TSV. Les exons 13 et 15 restent à `1.0` |

Deux petits libellés complètent l'affichage :
* `top1DTag`, montré dans `#splicing_table`, vaut ici `'DL, +0'`.
* `optLabel`, qui alimente le menu `Display:`, donne par exemple `Exon 14 skipping (-141 bp, in-frame)`.

![Vue produit complète de MobiDetails pour NM_000245.4(MET):c.3028+1G>A](img/spliceai2/ui_met_ex14_full_product.png)

*Figure 2.2 - Rendu complet de l'interface MobiDetails pour `NM_000245.4(MET):c.3028+1G>A` : en haut, la ligne SpliceAI2 insérée dans `#splicing_table` (`0.90 (DL, +0)`) ; au centre, les 4 colonnes du tableau interprété `#spliceai2_outcomes_table` (`o1`, `o2`, `o3`, `l1`, `l2`) suivies du bouton cliquable `Toggle full SpliceAI2 results` ; en bas, le bloc `#sai2_visual_block` avec sa barre d'outils `#sai2_toolbar` (`Display:`, `Scale:`, `-`, `+`, `±45 bp`, `Reset`, `All exons`, `SVG`), le diagramme Sashimi `#sai2_svg` et la ligne de lecture `#sai2_readout_line`.*

---

## 3. Le backend pas à pas : extraits de code et raisons de chaque choix

### 3.1 Lire la bonne ligne du TSV : SNV ou indel, BED de couverture, brin et gène sur le brin opposé

Tout commence dans le bloc `# SpliceAI2` de `variant()`, dans `MobiDetailsApp/api.py`. Le backend choisit d'abord le jeu de fichiers : `snv` pour une substitution (`dna_type == 'substitution'`), `indel` pour tout le reste. Il fabrique ensuite une petite copie du dictionnaire des caractéristiques du variant, `spliceai2_vf = dict(variant_features)`, à laquelle il ajoute le brin du gène. On évite ainsi de modifier le dictionnaire partagé avec les prédicteurs appelés plus loin, comme AbSplice.

On interroge d'abord le TSV filtré, et seulement ensuite le BED de couverture : quand un score non nul existe, il est trouvé dès la première lecture et on économise un second accès disque. Quand le TSV ne renvoie rien, deux situations très différentes se présentent :
* **Pour un SNV**, l'absence dans le TSV (`'No match in SpliceAI2'`) peut vouloir dire deux choses. Soit le variant est bien dans une région scorée et son effet est nul, soit la région n'a tout simplement pas été calculée. Pour trancher, MobiDetails consulte l'index de couverture `snv/spliceai2_covered.bed.gz` (cas `SpliceAI2Bed` de `get_value_from_tabix_file`, qui filtre sur le brin en colonne 6 d'un BED6 et accepte aussi un BED3). Si la position est couverte, on affiche un vrai `0.0`. Sinon, on affiche `'Variant not scored by SpliceAI2'`.
* **Pour une indel**, le raisonnement est différent. Le fichier publié ne contient que les prédictions non nulles, sur environ 150 millions d'indels observées dans les populations. Une indel absente n'a donc pas forcément un effet nul : elle n'a peut-être jamais été calculée. Afficher `0.0` serait faux, et l'interface dit explicitement `'Indel not present in SpliceAI2 precomputed non-zero dataset'`.

```python
# MobiDetailsApp/api.py:1679-1709
                        # SpliceAI2
                        # results are stored per chromosome in bgzipped tabix files (snv or indel)
                        variant_type = 'indel'
                        if variant_features['dna_type'] == 'substitution':
                            variant_type = 'snv'
                        # copy variant_features to pass strand without mutating it for downstream tools
                        spliceai2_vf = dict(variant_features)
                        if external_data['gene']['strand'] in ('+', '-'):
                            spliceai2_vf['strand'] = external_data['gene']['strand']
                        spliceai2_file = '{0}{1}/chr{2}.filtered.tsv.bgz'.format(
                            md_utilities.local_files['spliceai2_folder']['abs_path'],
                            variant_type,
                            external_data['VCF']['chr']
                        )
                        if os.path.isfile(spliceai2_file):
                            record = md_utilities.get_value_from_tabix_file(
                                'SpliceAI2',
                                spliceai2_file,
                                var,
                                spliceai2_vf,
                                db
                            )
                        else:
                            record = 'Variant not scored by SpliceAI2'
                        # report strong opposite-strand hit when overlapping antisense genes exist
                        if caller == 'browser' and spliceai2_vf.get('_sai2_antisense'):
                            internal_data['splicingPredictions']['spliceai2Antisense'] = md_utilities.build_spliceai2_antisense_info(
                                spliceai2_vf['_sai2_antisense'],
                                external_data['nomenclatures']['hg38PseudoVCF'],
                                internal_data['admin']['otherIds']
                            )
```

```python
# MobiDetailsApp/api.py:1765-1792
                        elif record == 'No match in SpliceAI2' and variant_type == 'snv':
                            # check whether the SNV position is covered in the SpliceAI2 BED before assigning 0.0
                            spliceai2_bed = '{0}snv/spliceai2_covered.bed.gz'.format(
                                md_utilities.local_files['spliceai2_folder']['abs_path']
                            )
                            if os.path.isfile(spliceai2_bed):
                                is_spliceai2_computed = md_utilities.get_value_from_tabix_file(
                                    'SpliceAI2Bed',
                                    spliceai2_bed,
                                    var,
                                    spliceai2_vf,
                                    db
                                )
                            else:
                                is_spliceai2_computed = 0
                            if isinstance(is_spliceai2_computed, int) and is_spliceai2_computed > 0:
                                external_data['splicingPredictions']['spliceai2Summary'] = 0.0
                                internal_data['splicingPredictions']['spliceai2SummaryColor'] = md_utilities.get_splice_predictor_color(
                                    'spliceai2',
                                    0.0
                                )
                            else:
                                internal_data['noMatch']['spliceai2'] = 'Variant not scored by SpliceAI2'
                        elif record == 'No match in SpliceAI2':
                            # indels are only stored when non-zero, so absence cannot be reported as 0.0
                            internal_data['noMatch']['spliceai2'] = 'Indel not present in SpliceAI2 precomputed non-zero dataset'
                        else:
                            internal_data['noMatch']['spliceai2'] = record
```

#### Choisir le bon brin quand deux gènes se chevauchent

Dans `get_value_from_tabix_file`, la requête porte sur une position unique, `chr{chr}:{pos}-{pos}`. Elle peut pourtant renvoyer plusieurs lignes. D'une part, tabix indexe les indels par intervalle, si bien qu'une indel voisine qui recouvre `pos` remonte aussi. D'autre part, quand deux gènes se chevauchent sur des brins opposés, le fichier contient une ligne pour le brin `+` et une pour le brin `-`.

Le code commence donc par écarter tout enregistrement dont la position n'est pas exactement celle du variant (`record[1] != str(var['pos'])`). Parmi les lignes restantes, il garde celle du brin du transcrit affiché dans `sai2_matched`. S'il voit passer une ligne de l'autre brin avec un score résumé d'au moins `0.25`, il la met de côté dans `variant_features['_sai2_antisense']`, pour l'alerte décrite en [Section 3.5](#35-deux-alertes--un-gène-sur-le-brin-opposé-ou-un-autre-transcrit-nm_-du-même-gène).

```python
# MobiDetailsApp/md_utilities.py:993-1011 et 1039-1044
            elif text == 'SpliceAI2':
                # Verify exact genomic position (defensive for interval-indexed indel files)
                if len(record) <= 1 or record[1] != str(var['pos']):
                    continue
                # Backward-compatible fallback when callers/tests do not provide transcript strand
                if not isinstance(variant_features, dict) or \
                        'strand' not in variant_features or \
                        variant_features['strand'] not in ('+', '-'):
                    return record
                sai2_sum_col = int(external_tools['SpliceAI2']['summary_score_col'])
                # Keep the record matching the transcript strand; also track strong opposite-strand hits
                if len(record) > 4 and record[4] == variant_features['strand']:
                    sai2_matched = record
                elif len(record) > sai2_sum_col:
                    try:
                        if float(record[sai2_sum_col]) >= predictor_thresholds['spliceai2_mid']:
                            sai2_antisense = record
                    except ValueError:
                        pass
...
    if text == 'SpliceAI2':
        if isinstance(variant_features, dict):
            variant_features['_sai2_antisense'] = sai2_antisense
        if sai2_matched is not None:
            return sai2_matched
        return 'No match in SpliceAI2'
```

L'arbre de décision suivant détaille le cheminement exact dans `api.py:variant()` et `md_utilities.py:get_value_from_tabix_file()`, depuis la sélection du jeu `snv` ou `indel` jusqu'à la distinction finale entre un vrai `0.0` sur un SNV couvert, un SNV hors BED, et une indel absente du jeu précalculé non nul.

```mermaid
flowchart TD
    START(["Entrée : variant_features + external_data['gene']['strand']"])
    COPY["Copie défensive : spliceai2_vf = dict(variant_features) + ajout 'strand' ('+' ou '-')"]
    IS_SUB{"dna_type == 'substitution' ?"}
    TYPE_SNV["variant_type = 'snv' - snv/chr{chr}.filtered.tsv.bgz"]
    TYPE_INDEL["variant_type = 'indel' - indel/chr{chr}.filtered.tsv.bgz"]
    FILE_OK{"os.path.isfile(spliceai2_file) ?"}
    NO_FILE["noMatch['spliceai2'] = 'Variant not scored by SpliceAI2'"]

    subgraph TABIX_LOOP["get_value_from_tabix_file('SpliceAI2', ...) - requête chr{chr}:{pos}-{pos}"]
        LOOP_POS{"record[1] == str(var['pos']) ?"}
        SKIP_POS["Ignorer (continue : défensif pour les indels voisines)"]
        CHECK_STRAND{"record[4] == strand ?"}
        MATCH_SAME["Mémoriser dans sai2_matched"]
        CHECK_ANTI{"Brin opposé : float(record[83]) >= 0.25 ?"}
        KEEP_ANTI["Mémoriser dans spliceai2_vf['_sai2_antisense']"]
        IGNORE_OPP["Ignorer cette ligne du brin opposé"]
    end

    ANTI_ALERT["Si caller == 'browser' et _sai2_antisense présent : build_spliceai2_antisense_info() (indépendant de sai2_matched)"]
    FOUND{"sai2_matched trouvé ?"}
    HIT_OK["spliceai2Summary = record[83] ; si browser : parse_spliceai2_record() + find_spliceai2_alt_transcripts()"]
    NO_MATCH["Retour 'No match in SpliceAI2'"]
    IS_SNV_MISS{"variant_type == 'snv' ?"}
    BED_QUERY["get_value_from_tabix_file('SpliceAI2Bed', 'snv/spliceai2_covered.bed.gz', ...) (filtre brin col 6 si BED6)"]
    BED_COV{"is_spliceai2_computed > 0 ?"}
    SNV_ZERO["SNV couvert : spliceai2Summary = 0.0 (vert #00A020)"]
    SNV_UNSCORED["SNV hors BED : noMatch['spliceai2'] = 'Variant not scored by SpliceAI2'"]
    INDEL_ABSENT["Une indel absente (jamais 0.0) : noMatch['spliceai2'] = 'Indel not present in SpliceAI2 precomputed non-zero dataset'"]

    START --> COPY
    COPY --> IS_SUB
    IS_SUB -->|"Oui (SNV)"| TYPE_SNV
    IS_SUB -->|"Non (une indel ou une delins)"| TYPE_INDEL
    TYPE_SNV --> FILE_OK
    TYPE_INDEL --> FILE_OK
    FILE_OK -->|"Non"| NO_FILE
    FILE_OK -->|"Oui"| LOOP_POS

    LOOP_POS -->|"Non"| SKIP_POS
    LOOP_POS -->|"Oui"| CHECK_STRAND
    CHECK_STRAND -->|"Oui"| MATCH_SAME
    CHECK_STRAND -->|"Non"| CHECK_ANTI
    CHECK_ANTI -->|"Oui"| KEEP_ANTI
    CHECK_ANTI -->|"Non"| IGNORE_OPP

    KEEP_ANTI --> ANTI_ALERT
    MATCH_SAME --> FOUND
    KEEP_ANTI --> FOUND
    IGNORE_OPP --> FOUND
    SKIP_POS --> FOUND

    FOUND -->|"Oui"| HIT_OK
    FOUND -->|"Non"| NO_MATCH
    NO_MATCH --> IS_SNV_MISS
    IS_SNV_MISS -->|"Oui (SNV)"| BED_QUERY
    IS_SNV_MISS -->|"Non (une indel)"| INDEL_ABSENT
    BED_QUERY --> BED_COV
    BED_COV -->|"Oui"| SNV_ZERO
    BED_COV -->|"Non (0 ou BED absent)"| SNV_UNSCORED

    classDef neutral fill:#f8fafc,stroke:#475569,color:#0f172a,stroke-width:1.5px
    classDef backend fill:#eff6ff,stroke:#2563eb,color:#1e3a8a,stroke-width:1.5px
    classDef ok fill:#f0fdf4,stroke:#16a34a,color:#14532d,stroke-width:1.5px
    classDef warn fill:#fffbeb,stroke:#d97706,color:#78350f,stroke-width:1.5px
    classDef alert fill:#fef2f2,stroke:#dc2626,color:#7f1d1d,stroke-width:1.5px

    class START,COPY,IS_SUB,FILE_OK,LOOP_POS,CHECK_STRAND,CHECK_ANTI,FOUND,IS_SNV_MISS,BED_COV neutral
    class TYPE_SNV,TYPE_INDEL,MATCH_SAME,BED_QUERY backend
    class HIT_OK,SNV_ZERO ok
    class NO_FILE,SKIP_POS,IGNORE_OPP,NO_MATCH,SNV_UNSCORED,INDEL_ABSENT warn
    class KEEP_ANTI,ANTI_ALERT alert
```

### 3.2 Décoder les blocs 1D et 2D : emplacements vides, coordonnées et échelle des scores

La fonction `_decode_spliceai2_blocks` découpe la ligne TSV en quatre blocs 1D (`DG`, `DL`, `AG`, `AL`) et deux blocs 2D (`JG`, `JL`). Trois points méritent une explication, car ils ont tous été vérifiés sur les données réelles et dans le preprint.

**1. Comment reconnaître un emplacement vide (`-0.0` et `-32761`).**
Les fichiers d'Illumina réservent toujours trois places par catégorie. Quand un variant a moins de trois effets dans une catégorie, les places libres sont remplies avec des valeurs sentinelles : `delta = -0.0` (ou `0.0`) et `dist = -32761`. En Python, `float('-0.0') == 0.0`, donc un simple test `if delta_val > 0.0:` suffit à écarter toutes ces places vides. On a ainsi la garantie que `-32761` ne sera jamais transformé par erreur en coordonnée génomique.

**2. Pourquoi la même formule `gPos = pos_int + dist` vaut sur les deux brins.**
Certains outils expriment leurs distances dans le sens de lecture du transcrit, de 5' vers 3'. Ce n'est pas le cas de SpliceAI2 : les décalages `dist` (en 1D) comme `donor_dist` et `acceptor_dist` (en 2D) sont toujours comptés le long de l'axe GRCh38 `+`, pour les SNV comme pour les indels, et quel que soit le brin du gène. MobiDetails calcule donc partout `gPos = pos_int + dist`, `dPos = pos_int + donor_dist` et `aPos = pos_int + acceptor_dist`, sans jamais inverser le signe à ce stade. Le sens de transcription n'intervient que plus tard, quand `_find_spliceai2_exon_site` replace ces positions sur les exons.

**3. Pourquoi les scores sont en racine cubique de l'usage, et pourquoi on les affiche tels quels (`from WT to MT`).**

*D'où vient cette échelle.* SpliceAI2 a appris à partir des fichiers de jonctions `SJ.out.tab` produits par l'aligneur **STAR** sur **314 745 échantillons RNA-seq**, répartis sur 10 espèces de mammifères (preprint, Methods p. 19 et p. 22). Pour chaque gène, on additionne les lectures de toutes les jonctions qui partagent un même donneur, un même accepteur ou une même paire donneur-accepteur. On divise ensuite par le plus grand total observé pour un site du gène, ce qui donne un usage relatif `u` compris entre 0 et 1. Avant l'entraînement, chaque valeur est enfin élevée à la puissance un tiers. Dans le code d'entraînement officiel, cela s'écrit littéralement `.pow(0.33)` (`SpliceAI2/spliceai2/dataset.py`, lignes 107 et 121, une fois pour les sites et une fois pour les jonctions), et le modèle est ensuite entraîné par entropie croisée binaire sur ces cibles.

*Ce que change concrètement `.pow(0.33)`.* L'exposant `0.33` est presque exactement `1/3`, et les deux donnent les mêmes valeurs au centième près. Sur une échelle linéaire, un site alternatif ou cryptique utilisé à 0,1 % ou à 2 % de l'usage maximal du gène (`u = 0.001` à `0.02`) resterait collé à zéro et ne pèserait presque rien dans l'apprentissage. La racine cubique étire fortement le bas de l'échelle et tasse le haut :

| Usage relatif `u` | `u^0.33` (code d'entraînement) | `u^(1/3)` |
|---|---|---|
| `0.001` (0,1 %) | `0.10` | `0.10` |
| `0.01` (1 %) | `0.22` | `0.22` |
| `0.125` (12,5 %) | `0.50` | `0.50` |
| `0.66` (66 %) | `0.87` | `0.87` |

En sens inverse, cela aide à se représenter les seuils : un score de `0.10` correspond à environ 0,1 % de l'usage maximal du gène, `0.25` à environ 1,5 %, et `0.50` à environ 12 %. Le gain est mesurable. Les études d'ablation du preprint (Extended Data Fig. 2, p. 52, modèle humain évalué sur le benchmark GTEx GT/AG, avec `n_cryptic = 4 545` contre `n_null = 573 967`) montrent qu'avec la racine cubique (`Cbrt`), l'auPRC sur les variants **introniques profonds (à `>= 500 bp` des exons)** passe de **`0.56`** sans transformation (`None`) à **`0.64`**, et l'auPRC globale de `0.66` à `0.74`. Le texte principal du preprint (p. 4-5) insiste d'ailleurs sur ce point.

*Pourquoi MobiDetails n'élève pas les scores au cube pour les convertir en pourcentage de lectures.* Il y a deux raisons. La première est que `u` mesure une abondance relative, tous tissus confondus, rapportée au site le plus utilisé du gène. Ce n'est ni un PSI ni un pourcentage de lectures dans un tissu donné. Afficher `0.50` sous la forme « 12,5 % » ferait croire à l'utilisateur qu'il lit un taux de lectures RNA-seq, ce qui serait trompeur. La seconde est que les seuils de SpliceAI2 (`0.10`, `0.25`, `0.50`) et les deltas (`delta = alt - ref`) sont tous définis sur l'échelle en racine cubique. En affichant `from 0.08 to 0.64`, les deux nombres se soustraient directement pour donner le delta, et ils se lisent avec le même code couleur.

![Échelle racine cubique SpliceAI2 et correspondance usage relatif vers score](img/spliceai2/plate_cuberoot.svg)

*Figure 3.2 - Effet de la transformation en racine cubique (`score ≈ u^(1/3)`) sur la lisibilité des sites alternatifs ou cryptiques faibles, et lecture directe `from WT to MT` appliquée aux jonctions réelles de `NM_000245.4(MET):c.3028+1G>A`.*

```python
# MobiDetailsApp/md_utilities.py:3536-3617
    spec_1d = [
        ('Donor Gain (DG)', 'DG', 'don', 1, 5),
        ('Donor Loss (DL)', 'DL', 'don', -1, 17),
        ('Acceptor Gain (AG)', 'AG', 'acc', 1, 29),
        ('Acceptor Loss (AL)', 'AL', 'acc', -1, 41)
    ]
    spec_2d = [
        ('Junction Gain (JG)', 'JG', 1, 53),
        ('Junction Loss (JL)', 'JL', -1, 68)
    ]

    full6 = []
    active_1d = []
    top_1d = None
    for label, short, site_type, sign, base in spec_1d:
        ranks = [None, None, None]
        for rank_idx in range(3):
            delta_val = safe_float(record[base + rank_idx])
            if delta_val > 0.0:
                ref_score = safe_float(record[base + 3 + rank_idx])
                alt_score = safe_float(record[base + 6 + rank_idx])
                dist = safe_int(record[base + 9 + rank_idx])
                signed_val = sign * delta_val
                if signed_val >= 0:
                    signed_delta = '+{0:.2f}'.format(signed_val)
                else:
                    signed_delta = '{0:.2f}'.format(signed_val)
                ranks[rank_idx] = {
                    'delta': signed_delta,
                    'color': get_splice_predictor_color('spliceai2', delta_val),
                    'detail': 'from {0:.2f} to {1:.2f} ({2})'.format(
                        ref_score, alt_score, _sai2_signed_int(dist)
                    )
                }
                site_item = {
                    'short': short, 'type': site_type, 'sign': sign, 'k': rank_idx,
                    'delta': delta_val, 'signed': signed_val, 'sTxt': signed_delta,
                    'ref': ref_score, 'alt': alt_score, 'dist': dist, 'gPos': pos_int + dist
                }
                active_1d.append(site_item)
                if rank_idx == 0 and (top_1d is None or delta_val > top_1d['delta']):
                    top_1d = site_item
        full6.append({'label': label, 'ranks': ranks})

    jxn_gains = []
    jxn_losses = []
    for label, short, sign, base in spec_2d:
        ranks = [None, None, None]
        for rank_idx in range(3):
            delta_val = safe_float(record[base + rank_idx])
            if delta_val > 0.0:
                ref_score = safe_float(record[base + 3 + rank_idx])
                alt_score = safe_float(record[base + 6 + rank_idx])
                donor_dist = safe_int(record[base + 9 + rank_idx])
                acceptor_dist = safe_int(record[base + 12 + rank_idx])
                signed_val = sign * delta_val
                if signed_val >= 0:
                    signed_delta = '+{0:.2f}'.format(signed_val)
                else:
                    signed_delta = '{0:.2f}'.format(signed_val)
                ranks[rank_idx] = {
                    'delta': signed_delta,
                    'color': get_splice_predictor_color('spliceai2', delta_val),
                    'detail': 'from {0:.2f} to {1:.2f} ({2} -> {3})'.format(
                        ref_score, alt_score,
                        _sai2_signed_int(donor_dist), _sai2_signed_int(acceptor_dist)
                    )
                }
                jxn_item = {
                    'short': short, 'sign': sign, 'k': rank_idx,
                    'delta': delta_val, 'signed': signed_val, 'sTxt': signed_delta,
                    'ref': ref_score, 'alt': alt_score,
                    'dDist': donor_dist, 'aDist': acceptor_dist,
                    'dPos': pos_int + donor_dist, 'aPos': pos_int + acceptor_dist
                }
                if sign > 0:
                    jxn_gains.append(jxn_item)
                else:
                    jxn_losses.append(jxn_item)
        full6.append({'label': label, 'ranks': ranks})

    return full6, active_1d, top_1d, jxn_gains, jxn_losses
```

### 3.3 Replacer les prédictions sur les exons RefSeq

#### Une seule lecture de `VariantValidator/genes/{GENE}.json`

Certains gènes ont beaucoup d'isoformes, et relire leur fichier JSON plusieurs fois coûte cher. La fonction `get_gene_exons_from_vv_json` n'ouvre donc `{GENE}.json` **qu'une fois**. Elle renvoie en même temps les exons du transcrit affiché (`current_tx_info`) et ceux des autres `NM_` que MobiDetails sait gérer (`alt_tx_map`), dont aura besoin la détection des autres transcrits. L'ancienne fonction `get_exons_from_vv_json` (`md_utilities.py:3506-3510`) est conservée comme simple enveloppe et se comporte exactement comme avant.

```python
# MobiDetailsApp/md_utilities.py:3477-3503
def get_gene_exons_from_vv_json(gene_symbol, transcript, ncbi_chr, allowed_transcripts=None):
    """Open local VV {GENE}.json once and return (current_tx_info, alt_nm_tx_map)."""
    try:
        with open('{0}{1}.json'.format(
            local_files['variant_validator']['abs_path'],
            gene_symbol
        )) as json_file:
            vv_json = json.load(json_file)
    except (IOError, ValueError):
        return None, {}
    if not isinstance(vv_json, dict) or 'transcripts' not in vv_json:
        return None, {}
    current_tx_info = None
    alt_tx_map = {}
    for vv_transcript in (vv_json['transcripts'] or []):
        refseq = vv_transcript.get('reference')
        if not refseq:
            continue
        if refseq == transcript:
            tx_info = _extract_vv_tx_exons(vv_transcript, ncbi_chr)
            if tx_info is not None:
                current_tx_info = tx_info
        elif refseq.startswith('NM_') and (allowed_transcripts is None or refseq in allowed_transcripts):
            tx_info = _extract_vv_tx_exons(vv_transcript, ncbi_chr)
            if tx_info is not None:
                alt_tx_map[refseq] = tx_info
    return current_tx_info, alt_tx_map
```

#### Les sites d'épissage canoniques en convention STAR, à une base de l'exon

SpliceAI2 a été entraîné sur les tables `SJ.out.tab` de STAR, et il en hérite la convention de coordonnées. Pour STAR, une jonction est décrite par **la première et la dernière base de l'intron**, en coordonnées 1-based fermées. Le site donneur canonique (`c5`) et le site accepteur canonique (`c3`) ne désignent donc pas la dernière ou la première base de l'exon, mais la base juste à côté, côté intron. Concrètement, c'est le `G` du dinucléotide donneur `GT` et le `G` du dinucléotide accepteur `AG`, à une base de la borne exonique `[start, end]`.
* **Sur le brin `+`** : le site donneur canonique est `c5 = ex['end'] + 1` (sauf pour le dernier exon) et le site accepteur canonique `c3 = ex['start'] - 1` (sauf pour l'exon 1).
* **Sur le brin `-`** : le site donneur canonique est `c5 = ex['start'] - 1` (sauf pour le dernier exon) et le site accepteur canonique `c3 = ex['end'] + 1` (sauf pour l'exon 1).

```python
# MobiDetailsApp/md_utilities.py:3793-3815
    tx_exons = []
    for idx, ex in enumerate(raw_exons):
        donor_anchor = None
        if idx < exon_count - 1:
            donor_anchor = ex['end'] + 1 if strand == '+' else ex['start'] - 1
        acceptor_anchor = None
        if idx > 0:
            acceptor_anchor = ex['start'] - 1 if strand == '+' else ex['end'] + 1
        tx_exons.append({
            'num': ex['num'],
            'start': ex['start'],
            'end': ex['end'],
            'cds': not is_non_coding,
            'c5': donor_anchor,
            'c3': acceptor_anchor,
            'altScale': 1.0,
            'skipDeltas': [],
            'maxInGain': 0.0,
            'maxOutGain': 0.0,
            'skippedBy': [],
            'exts': [],
            'truncs': []
        })
```

#### Rattacher une position à un exon : `_find_spliceai2_exon_site`

Cette fonction prend une position génomique et cherche à quel exon elle se rapporte. Elle procède en deux temps.

**D'abord, une correspondance exacte, sans limite de distance.** On parcourt tous les exons du transcrit et on regarde si la position tombe pile sur un site d'épissage canonique (`g_pos == exon[anchor_key]`). Un site canonique impliqué dans un saut d'exon lointain, par exemple à `25 kb` du variant, est ainsi toujours reconnu sans ambiguïté.

**Ensuite, si rien ne correspond, une recherche locale.** Pour chaque exon, on calcule le décalage `shift` en tenant compte du brin. Un `shift` positif signifie que le site est dans l'intron et que l'exon serait **allongé**. Un `shift` négatif signifie que le site est à l'intérieur de l'exon, qui serait **raccourci**. Avant même de comparer les distances, on vérifie que la position est plausible pour cet exon (`in_bounds`) : elle doit se trouver strictement entre l'autre borne de ce même exon (`opp_bound`) et le site d'épissage canonique de l'exon voisin (`next_acc` ou `prev_don`).

Deux choix de conception méritent d'être expliqués.

* **Pourquoi tester `in_bounds` exon par exon, avant de chercher le plus proche.** C'est indispensable dans les introns courts. Prenons un intron de `100 bp` entre l'exon 1 (`1000..1100`) et l'exon 2 (`1201..2500`), et un donneur cryptique à l'intérieur de l'exon 2, en position `1250`. Ce site n'est qu'à `149 bp` du donneur de l'exon 1 (`c5 = 1101`), mais il est au-delà de l'exon 2 (`1250 > 1200`), donc impossible pour l'exon 1. Par rapport au donneur de l'exon 2 (`c5 = 2501`), il est à `-1251 bp`, bien à l'intérieur de cet exon. Si l'on prenait simplement le candidat le plus proche, l'exon 1 l'emporterait à tort. En éliminant d'abord les candidats impossibles, on retrouve le bon exon, et on évite aussi de rattacher un site qui déborderait sur l'exon d'à côté.

* **Un plafond guidé par la biologie du site canonique (`300 bp` par défaut, `1 000 bp` si la borne est abolie, jamais plafonné en raccourcissement).**
  * **Raccourcissement (`shift < 0`)** : jamais plafonné, car `in_bounds` empêche déjà de sortir de l'exon. Le 4e cas de `test_parse_spliceai2_record_rules_p0_p1_audit` ([Section 6](#6-tests-automatisés-et-vérifications-4343)) le vérifie avec une troncature de `-1251 bp` sur un exon de `1300 bp`.
  * **Allongement (`shift > 0`)** : **`300 bp` par défaut**. Au-delà de `300 bp`, une jonction vers un site intronique est en général un pseudo-exon ou un site distant plutôt qu'un glissement de borne. Toutefois, quand un variant détruit directement le site canonique d'un exon, l'épissage peut recruter un site cryptique plus loin dans l'intron et allonger l'exon au-delà de `300 bp` (comme sur *MET* `7-116672577-G-A`, situé sur la dernière base de l'Exon 1). `_get_spliceai2_abolished_anchors` (`md_utilities.py:3682-3723`) repère alors les sites d'épissage canoniques `('c5'/'c3', g_coord)` abolis et autorise l'allongement jusqu'à **`1 000 bp`** (cohérent avec la limite haute d'un exon cryptique en règle 1) **uniquement sur la borne de cet exon**, selon deux critères :
    1. **perte 1D directe** (`DL` sur `c5` ou `AL` sur `c3`) avec `(k == 0 and delta >= 0.05) or delta >= 0.10`, ou
    2. **repli si la perte 1D est absente du Top-3 (`not in lost_1d`)** : une perte 2D canonique adjacente `JL` (`(k == 0 and delta >= 0.05) or delta >= 0.10`) et un variant situé dans ou à moins de `300 bp` de cet exon (`exon['start'] - 300 <= var_end and var_start <= exon['end'] + 300`), ce qui évite de débloquer l'exon voisin à 20 kb ou sur un variant intronique profond.
  * `abolished_anchors` est calculé au début de `parse_spliceai2_record` (`3942-3944`) et transmis uniquement au pré-filtrage des échos (`4056-4061`), à la règle 2 (`4086-4091`), à `has_coupled_gain` en règle 3 (`4508-4513`) et à la règle 4 (`4651-4653`), ainsi que dans `find_spliceai2_alt_transcripts` (`5107-5123`). Il reste volontairement absent de la règle 1 et de la détection des pertes canoniques en règle 3, qui exigent `shift == 0`.

![Sites d'épissage canoniques STAR c3/c5 sur brins plus et moins et plafond d'extension 300 bp / 1 000 bp](img/spliceai2/plate_star_extension.svg)

*Figure 3.3 - Convention des sites d'épissage canoniques introniques STAR (`c3` et `c5`, décalés d'une base hors de l'exon sur les brins `+` et `-`) et mécanisme du plafond conditionnel d'extension d'exon (`300 bp` par défaut, relevé à `1 000 bp` uniquement sur un site canonique aboli).*

```python
# MobiDetailsApp/md_utilities.py:3620-3679
def _find_spliceai2_exon_site(g_pos, tx_exons, strand, tx_start, tx_end, site_type, abolished_anchors=None):
    # map a genomic donor/acceptor coordinate to a RefSeq exon boundary using STAR 1-based closed intron anchors
    # '+' strand: canonical donor c5 = exon_end + 1, acceptor c3 = exon_start - 1
    # '-' strand: canonical donor c5 = exon_start - 1, acceptor c3 = exon_end + 1
    # returns (exon_index, shift_bp): 0 = canonical, >0 = exon extension (<=300 bp, or <=1000 bp if boundary abolished), <0 = exon truncation
    anchor_key = 'c5'
    if site_type != 'don':
        anchor_key = 'c3'
    exon_count = len(tx_exons)

    # check exact canonical match first
    for idx, exon in enumerate(tx_exons):
        if exon[anchor_key] is not None and exon[anchor_key] == g_pos:
            return idx, 0

    # search for the closest valid in-bounds exon boundary (300 bp cap, or 1000 bp if boundary abolished)
    best_idx = -1
    best_abs_dist = None
    best_shift = None
    for idx, exon in enumerate(tx_exons):
        if exon[anchor_key] is None:
            continue
        if site_type == 'don':
            if strand == '+':
                shift = g_pos - exon['c5']
                opp_bound = exon['c3'] if exon['c3'] is not None else tx_start
                next_acc = tx_exons[idx + 1]['c3'] if idx + 1 < exon_count else None
                in_bounds = g_pos > opp_bound and (next_acc is None or g_pos < next_acc)
            else:
                shift = exon['c5'] - g_pos
                opp_bound = exon['c3'] if exon['c3'] is not None else tx_end
                next_acc = tx_exons[idx + 1]['c3'] if idx + 1 < exon_count else None
                in_bounds = g_pos < opp_bound and (next_acc is None or g_pos > next_acc)
        else:
            if strand == '+':
                shift = exon['c3'] - g_pos
                prev_don = tx_exons[idx - 1]['c5'] if idx > 0 else None
                opp_bound = exon['c5'] if exon['c5'] is not None else tx_end
                in_bounds = (prev_don is None or g_pos > prev_don) and g_pos < opp_bound
            else:
                shift = g_pos - exon['c3']
                prev_don = tx_exons[idx - 1]['c5'] if idx > 0 else None
                opp_bound = exon['c5'] if exon['c5'] is not None else tx_start
                in_bounds = (prev_don is None or g_pos < prev_don) and g_pos > opp_bound
        if not in_bounds:
            continue
        abs_dist = abs(shift)
        max_ext = 300
        if abolished_anchors and (anchor_key, exon[anchor_key]) in abolished_anchors:
            max_ext = 1000
        if shift > 0 and abs_dist > max_ext:
            continue
        if best_abs_dist is None or abs_dist < best_abs_dist:
            best_abs_dist = abs_dist
            best_idx = idx
            best_shift = shift

    if best_idx == -1:
        return -1, None
    return best_idx, best_shift
```

```python
# MobiDetailsApp/md_utilities.py:3682-3723
def _get_spliceai2_abolished_anchors(tx_exons, active_1d, jxn_losses, var_start, var_end):
    # collect canonical exon boundaries ('c5'/'c3', g_coord) abolished by 1D loss or nearby canonical 2D loss
    lost_1d = set()
    for site in active_1d:
        if site['sign'] < 0 and (
            (site['k'] == 0 and site['delta'] >= 0.05) or site['delta'] >= 0.10
        ):
            lost_1d.add((site['type'], site['gPos']))

    abolished = set()
    # Condition 1: direct 1D loss on canonical donor (c5) or acceptor (c3)
    for exon in tx_exons:
        if exon['c5'] is not None and ('don', exon['c5']) in lost_1d:
            abolished.add(('c5', exon['c5']))
        if exon['c3'] is not None and ('acc', exon['c3']) in lost_1d:
            abolished.add(('c3', exon['c3']))

    # Condition 2: canonical 2D loss fallback when neither anchor was captured by 1D Top-3
    canon_loss_pairs = set()
    for jl in jxn_losses:
        if (jl['k'] == 0 and jl['delta'] >= 0.05) or jl['delta'] >= 0.10:
            canon_loss_pairs.add((jl['dPos'], jl['aPos']))

    if canon_loss_pairs:
        for idx in range(len(tx_exons) - 1):
            d_ex = tx_exons[idx]
            a_ex = tx_exons[idx + 1]
            d_c5 = d_ex['c5']
            a_c3 = a_ex['c3']
            if d_c5 is None or a_c3 is None:
                continue
            if (d_c5, a_c3) not in canon_loss_pairs:
                continue
            if ('don', d_c5) in lost_1d or ('acc', a_c3) in lost_1d:
                continue
            # unlock only the exon anchor near the variant (+/-300 bp around exon span)
            if (d_ex['start'] - 300) <= var_end and var_start <= (d_ex['end'] + 300):
                abolished.add(('c5', d_c5))
            if (a_ex['start'] - 300) <= var_end and var_start <= (a_ex['end'] + 300):
                abolished.add(('c3', a_c3))

    return abolished
```

#### Corriger la longueur d'ARNm quand le variant est une indel : `_vcf_indel_seg_adj`

Au format VCF, une indel commence par une base d'ancrage commune aux deux allèles, et une delins complexe peut aussi partager des bases à la fin. Si l'on croisait directement l'allèle brut avec un segment inclus dans l'ARNm (un pseudo-exon ou une extension d'exon, `[seg_lo, seg_hi]`), cette base d'ancrage, qui n'est pas mutée, serait comptée à tort et pourrait inverser la conclusion sur le cadre de lecture.

La fonction retire donc d'abord le préfixe et le suffixe communs à `ref_seq` et `alt_seq`, puis calcule la correction à apporter à `mrna_bp` ou à `shift_bp`. Par exemple, une extension de `+4 bp` qui contient une délétion de `1 bp` donne un gain net de `+3 bp`, un multiple de 3 (vérifié dans `tests/test_md_utilities.py:1748`). Pour une insertion pure, une fois la base de référence commune retirée, la borne gauche du segment est incluse (`seg_lo <= mut_start <= seg_hi`). Une insertion placée exactement au début d'un pseudo-exon ou d'une extension (`pe_start` ou `ext_start`) est ainsi bien comptée dans le segment, comme le confirme `_vcf_indel_seg_adj(100, 'G', 'GTT', 101, 120) == 2`.

```python
# MobiDetailsApp/md_utilities.py:3726-3758
def _vcf_indel_seg_adj(pos_int, ref_seq, alt_seq, seg_lo, seg_hi):
    # compute exact mRNA length adjustment (bp) when a VCF indel overlaps an included segment [seg_lo, seg_hi]
    # strips shared VCF prefix/suffix anchor bases first so anchor-adjacent indels do not flip reading-frame parity
    if len(ref_seq) == len(alt_seq):
        return 0
    trimmed_ref = ref_seq
    trimmed_alt = alt_seq
    mut_start = pos_int
    while trimmed_ref and trimmed_alt and trimmed_ref[0] == trimmed_alt[0]:
        trimmed_ref = trimmed_ref[1:]
        trimmed_alt = trimmed_alt[1:]
        mut_start += 1
    while trimmed_ref and trimmed_alt and trimmed_ref[-1] == trimmed_alt[-1]:
        trimmed_ref = trimmed_ref[:-1]
        trimmed_alt = trimmed_alt[:-1]

    if not trimmed_ref and trimmed_alt:
        # pure insertion between mut_start - 1 and mut_start (inclusive of seg_lo boundary)
        if seg_lo <= mut_start <= seg_hi:
            return len(trimmed_alt)
        return 0
    if trimmed_ref and not trimmed_alt:
        # pure deletion covering [mut_start, mut_start + len(trimmed_ref) - 1]
        del_end = mut_start + len(trimmed_ref) - 1
        overlap_bp = min(del_end, seg_hi) - max(mut_start, seg_lo) + 1
        if overlap_bp > 0:
            return -overlap_bp
        return 0
    # complex delins: adjust only when the entire mutated span lies inside [seg_lo, seg_hi]
    del_end = mut_start + len(trimmed_ref) - 1
    if mut_start >= seg_lo and del_end <= seg_hi:
        return len(trimmed_alt) - len(trimmed_ref)
    return 0
```

### 3.4 Traduire les prédictions en conséquences d'épissage (`parse_spliceai2_record`, `md_utilities.py:3761-4981`)

Le TSV ne décrit pas des transcrits complets. Il donne des sites d'épissage isolés (1D) et des paires donneur-accepteur isolées (2D). Le rôle de `parse_spliceai2_record` est de reconstruire, à partir de ces paires et des exons RefSeq du transcrit affiché, des événements biologiques directement lisibles : un saut d'exon, un exon allongé ou raccourci, l'inclusion d'un pseudo-exon, ou la perte d'une jonction canonique.

> **Point de discussion et de validation avant mise en production :** les règles ci-dessous (seuils de couplage, filtre des échos hors RefSeq, plafond d'allongement `300 bp` / `1 000 bp`) reposent sur la biologie connue de l'épissage et sur des tests unitaires issus du TSV réel GRCh38, mais elles restent **à discuter ensemble et à confronter à des cas réels validés en RNA-seq** (par exemple sur des données RNA-seq de patients comme celles de Nantes ou du laboratoire). Cette confrontation permettra de vérifier si les conséquences reconstituées à partir du TSV correspondent bien aux transcrits réellement observés, et d'ajuster si besoin tel ou tel seuil ou cas limite.

La fonction procède dans cet ordre : quelques contrôles préalables, un premier passage qui repère les extrémités déjà expliquées, puis quatre règles appliquées l'une après l'autre. Le schéma ci-dessous résume l'ordre exact d'exécution, depuis le contrôle hors transcrit et le repérage des sites d'épissage canoniques abolis jusqu'aux quatre règles successives et à la construction des données transmises au SVG.

```mermaid
flowchart TD
    subgraph PREP["0. Décodage, contrôle hors transcrit et sites d'épissage canoniques abolis"]
        DEC["Décodage 84 colonnes : _decode_spliceai2_blocks() (active_1d, jxn_gains, jxn_losses, top_1d) + exons RefSeq (c3, c5)"]
        OOB_Q{"Contrôle 0 : var_outside_tx ?"}
        OOB_OUT["Résultat unique id = 'oob' (Outside transcript bounds) - les règles 1-4 ne sont pas appliquées"]
        ABOL["_get_spliceai2_abolished_anchors() : perte 1D sur c5/c3 ou perte 2D canonique si variant <= 300 bp -> plafond 300 bp ou 1 000 bp"]
    end

    subgraph R1["Règle 1 : Pseudo-exon (couplage de 2 JG)"]
        R1_STEP["Coupler 2 JG entre exons voisins i et i+1 : 15..1000 bp, flancs >= 20 bp, dans l'intron, min >= 0.05, max >= 0.10, hors intra-insertion"]
        R1_RES["Produit 'Cryptic exon' (PE) ; alimente used_gain_idx, pe_donors et pe_acceptors"]
    end

    subgraph ECHO["Pré-passe et filtre des échos (4 conditions simultanées)"]
        PRE["Pré-passe indépendante de l'ordre : collecte covered_nm_donors et covered_nm_acceptors (Règle 1 + JG ayant 2 extrémités sur le NM_ affiché)"]
        LOCK_DEF["Évaluation des 4 conditions sur chaque JG restant : (1) 1 bout inconnu u_pos hors pe_* ; (2) bout connu dans covered_nm_* ; (3) aucun gain 1D >= 0.05 en u_pos ; (4) preuve WT (JL ref >= 0.05 ou perte 1D ref >= 0.20)"]
        LOCK{"4 conditions réunies ?"}
        DROP_ECHO["Écho hors RefSeq écarté de outcomes/SVG (conservé dans full6) - protège vrai gain 1D >= 0.05 et intron géant > 32.7 kb"]
    end

    subgraph R2["Règle 2 : Classement des JG restants (rang 1 >= 0.05, rangs 2-3 >= 0.10) - premier cas vérifié"]
        R2_HUB["Classement prioritaire de chaque JG conservé (+ match_1d_site >= 0.05 par extrémité)"]
        R2_C["2c - Cas structuraux : Out-of-bounds / Boundary-crossing -> Intra-insertion -> De novo intron -> Canonical reinforcement (+ hidden_loss >= 0.10) -> Exitron (Internal exon deletion)"]
        R2_A["2a - Saut d'exon (acceptor_idx > donor_idx + 1) : Exon(s) skipping + bilan net_bp (del_bp + shifts + _vcf_indel_seg_adj)"]
        R2_B["2b - Décalage de borne : Cryptic (ref < 0.10) vs Alternative (ref >= 0.10), exts/truncs, compensation 0 bp, Dual cryptic 5'ss/3'ss, phase (+ '; check PTC' si gain multiple de 3)"]
        R2_D["2d - 1 ou 0 site canonique annoté : Novel 3'ss/5'ss from/to Cryptic exon (bord pe_*), Novel 3'ss/5'ss from/to Exon X, ou Junction gain (dDist->aDist)"]
    end

    subgraph R3["Règle 3 : Jonctions perdues JL (3 paliers, jamais sous 0.05)"]
        R3_TIERS["Paliers JL : canonique voisine (k=0 >= 0.05 ou >= 0.10) ; annotée non voisine (k=0 >= 0.05 ou >= 0.25) ; non annotée hors is_echo_loss (k=0 >= 0.05 ou >= 0.25)"]
        R3_DIAG["Perte canonique : diagnostic has_coupled_gain (JG >= 0.10 ciblé) dans in_sai2_win (+/-32 768 bp) ; arcs #64748b ou lostGhost (#94a3b8 si alt < 0.02)"]
    end

    subgraph R4_FIN["Règle 4 (repli 1D) et finalisation SVG"]
        R4_Q{"outcomes vide et top_1d >= 0.05 ?"}
        R4_OUT["Règle 4 : 1D Donor/Acceptor gain/loss + liaison rule4_1d_bind"]
        FIN["Finalisation plotData : altScale (0.25..1.0 sur exons sautés ou 2 flancs perdus), déduplication exts/truncs ('o1,o2'), local_exons continu, coreRegion et autoRegion"]
    end

    DEC --> OOB_Q
    OOB_Q -->|"Oui (signal > 0)"| OOB_OUT
    OOB_Q -->|"Non"| ABOL
    ABOL --> R1_STEP
    R1_STEP --> R1_RES
    R1_RES --> PRE
    PRE --> LOCK_DEF
    LOCK_DEF --> LOCK
    LOCK -->|"Oui"| DROP_ECHO
    LOCK -->|"Non"| R2_HUB
    R2_HUB --> R2_C
    R2_HUB --> R2_A
    R2_HUB --> R2_B
    R2_HUB --> R2_D
    R2_C --> R3_TIERS
    R2_A --> R3_TIERS
    R2_B --> R3_TIERS
    R2_D --> R3_TIERS
    DROP_ECHO --> R3_TIERS
    R3_TIERS --> R3_DIAG
    R3_DIAG --> R4_Q
    R4_Q -->|"Oui"| R4_OUT
    R4_Q -->|"Non"| FIN
    R4_OUT --> FIN
    OOB_OUT --> FIN

    classDef prep fill:#f1f5f9,stroke:#475569,color:#0f172a,stroke-width:1.5px
    classDef rule fill:#eff6ff,stroke:#2563eb,color:#1e3a8a,stroke-width:1.5px
    classDef filter fill:#fffbeb,stroke:#d97706,color:#78350f,stroke-width:1.5px
    classDef guard fill:#fef2f2,stroke:#dc2626,color:#7f1d1d,stroke-width:1.5px
    classDef ok fill:#f0fdf4,stroke:#16a34a,color:#14532d,stroke-width:1.5px

    class DEC,ABOL prep
    class OOB_Q,OOB_OUT guard
    class R1_STEP,R1_RES,R2_HUB,R2_C,R2_A,R2_B,R2_D,R3_TIERS,R3_DIAG,R4_Q,R4_OUT rule
    class PRE,LOCK_DEF,LOCK,DROP_ECHO filter
    class FIN ok
```

#### Avant les règles : contrôles préalables et outils communs (`md_utilities.py:3764-3940`)

**Ligne incomplète ou JSON absent.** Une ligne de moins de 84 colonnes est rejetée (`None`). Si le fichier `{GENE}.json` est introuvable (`vv_tx_info is None`), le parseur ne plante pas : il se contente des coordonnées génomiques brutes et de la vue 1D.

**Cas 1 : le variant tombe hors du transcrit affiché.** SpliceAI2 prédit sur tout le locus du gène, sans savoir quelle isoforme RefSeq l'utilisateur a choisie dans MobiDetails. Il arrive donc qu'un variant ait un score non nul tout en étant entièrement en dehors de `[tx_start, tx_end]` pour le transcrit affiché (`var_outside_tx`). Projeter ses jonctions sur ce transcrit inventerait de faux sauts d'exons. Dans ce cas (`is_oob_guard`), le parseur produit un seul résultat, d'identifiant `oob`, qui résume le signal du brin, et laisse l'alerte sur les autres `NM_` indiquer le transcrit pertinent.

**Cas 2 : un gain prédit à l'intérieur d'une insertion.** Dans `SpliceAI2/model.py`, les bases insérées n'ont pas de coordonnée de référence propre. Elles sont toutes ramenées sur la base d'ancrage, avec `dist == len(ref) - 1` et `ref == 0.0`. Comme le TSV ne fournit pas la séquence ALT base par base, on ne peut savoir ni quelle base insérée porte le site, ni de combien le cadre est décalé. Ces gains sont donc annoncés comme tels : `Intra-insertion junction gain:`, avec la mention `exact position and frame indeterminable from TSV` (fonction `is_intra_insertion`).

```python
# MobiDetailsApp/md_utilities.py:3816, 3825-3827, 3917-3940
    var_outside_tx = bool(exon_count > 0 and (var_end < tx_start or var_start > tx_end))
...
    def is_intra_insertion(dist_val, ref_score):
        # in SpliceAI2/model.py, bases inside an insertion collapse to dist == len(ref)-1 and have ref == 0.0
        return indel_delta > 0 and dist_val == (len(ref_seq) - 1) and ref_score == 0.0
...
    # Guard 0: variant lies completely outside the displayed RefSeq transcript span
    is_oob_guard = bool(var_outside_tx and (summary > 0.0 or jxn_gains or jxn_losses))
    if is_oob_guard:
        max_jxn = 0.0
        for jxn in jxn_gains + jxn_losses:
            if jxn['delta'] > max_jxn:
                max_jxn = jxn['delta']
        ...
        outcomes.append({
            'id': 'oob',
            'feat': 'Outside {0} bounds:'.format(transcript_id or 'transcript'),
            'jDelta': '{0:.2f}'.format(max_jxn) if max_jxn > 0.0 else '-',
            'jColor': get_splice_predictor_color('spliceai2', max_jxn) if max_jxn > 0.0 else None,
            'jSub': '(strand-level)' if max_jxn > 0.0 else '',
            'sDelta': site_delta, 'sColor': site_color, 'sSub': site_sub,
            'desc': 'Variant {0}:{1} lies outside transcribed span ({0}:{2}-{3})'.format(
                chrom, pos_int, tx_start, tx_end
            )
        })
```

**Associer une jonction 2D à ses sites 1D (`match_1d_site`).** Pour qu'un site 1D soit rattaché à une jonction, il faut qu'il tombe exactement sur l'une de ses extrémités (`0 bp` d'écart), qu'il soit du bon type (donneur ou accepteur), qu'il ait le même signe, et que son delta atteigne au moins `0.05`. Ce dernier seuil écarte les petites fluctuations, comme un `-0.02` sur un exon voisin. Le point important est que la fonction retient le meilleur site **pour chaque extrémité** de la jonction (`best_by_target`, départagé par `(-delta, k, abs(dist))`). Quand un même événement crée à la fois un donneur et un accepteur, ce qui est le cas d'un pseudo-exon ou d'une jonction à deux sites cryptiques comme `MET:c.-15+3300A>G`, les deux sites sont affichés ensemble (`sDelta = '+0.26'`, `sSub = '(DG, -4; AG +0.18, -101)'`). Sans cela, le second signal disparaîtrait sans prévenir.

**Fusionner les boîtes d'extension ou de troncature en double (`add_exon_ext`, `add_exon_trunc`).** Il arrive que deux conséquences partagent exactement la même zone d'exon allongée ou raccourcie : par exemple une jonction `o1` *Cryptic 3'ss* et une jonction `o2` *Dual cryptic 5'ss/3'ss*, ou un saut d'exon, qui utilisent le même site à `+15 bp`. Plutôt que de dessiner deux boîtes superposées, on n'en garde qu'une. Elle prend le score le plus élevé et ses identifiants sont réunis dans `oid`, séparés par une virgule (`'o1,o2'`). La liste interne `oids` n'est pas envoyée au navigateur, et côté JavaScript `resolve_corner_anchor` découpe `oid` avec `split(',')` pour raccorder chacun des arcs sur le coin de cette boîte unique. La série de non-régression décrite en [Section 6](#6-tests-automatisés-et-vérifications-4343) couvre précisément ce cas.

```python
# MobiDetailsApp/md_utilities.py:3845-3905 (match_1d_site et fusion des boîtes exts/truncs en double)
    def match_1d_site(typed_targets, expected_sign):
        # match exact (0 bp), typed (don/acc), same-polarity 1D sites >= 0.05 per distinct target endpoint
        best_by_target = {}
        for target_pos, target_type in typed_targets:
            t_key = (target_pos, target_type)
            for site in active_1d:
                if site['sign'] != expected_sign or site['delta'] < 0.05:
                    continue
                if site['gPos'] == target_pos and site['type'] == target_type:
                    prev = best_by_target.get(t_key)
                    if prev is None or (site['delta'], -site['k'], -abs(site['dist'])) > (
                        prev['delta'], -prev['k'], -abs(prev['dist'])
                    ):
                        best_by_target[t_key] = site
        if not best_by_target:
            return '-', None, ''
        matched = sorted(
            best_by_target.values(),
            key=lambda s: (-s['delta'], s['k'], abs(s['dist']))
        )
        best_site = matched[0]
        site_color = get_splice_predictor_color('spliceai2', best_site['delta'])
        if len(matched) == 1:
            site_sub = '({0}, {1})'.format(best_site['short'], _sai2_signed_int(best_site['dist']))
        else:
            sec = matched[1]
            site_sub = '({0}, {1}; {2} {3}, {4})'.format(
                best_site['short'], _sai2_signed_int(best_site['dist']),
                sec['short'], sec['sTxt'], _sai2_signed_int(sec['dist'])
            )
        return best_site['sTxt'], site_color, site_sub

    def add_exon_ext(exon, ext_start, ext_end, outcome_id, bp_val, score_val):
        if bp_val <= 0 or ext_end < ext_start:
            return
        for existing in exon['exts']:
            if existing['start'] == ext_start and existing['end'] == ext_end:
                existing['score'] = max(existing['score'], score_val)
                if outcome_id not in existing['oids']:
                    existing['oids'].append(outcome_id)
                    existing['oid'] = ','.join(existing['oids'])
                return
        exon['exts'].append({
            'start': ext_start, 'end': ext_end,
            'oid': outcome_id, 'oids': [outcome_id],
            'bp': bp_val, 'score': score_val
        })

    def add_exon_trunc(exon, trunc_start, trunc_end, outcome_id, bp_val):
        if trunc_end < trunc_start:
            return
        for existing in exon['truncs']:
            if existing['start'] == trunc_start and existing['end'] == trunc_end:
                if outcome_id not in existing['oids']:
                    existing['oids'].append(outcome_id)
                    existing['oid'] = ','.join(existing['oids'])
                return
        exon['truncs'].append({
            'start': trunc_start, 'end': trunc_end,
            'oid': outcome_id, 'oids': [outcome_id], 'bp': bp_val
        })
```

#### Règle 1 : reconstituer un pseudo-exon à partir de deux jonctions gagnées (`md_utilities.py:3947-4025`)

**Pourquoi apparier deux `JG`.** Biologiquement, l'inclusion d'un pseudo-exon dans un intron se traduit par **deux nouvelles jonctions** entre deux exons voisins `i` et `i+1` : l'une va du donneur de l'exon `i` vers un accepteur dans l'intron, l'autre va d'un donneur dans l'intron vers l'accepteur de l'exon `i+1`. Le TSV donne ces deux jonctions séparément. En les réunissant, on reconstitue l'événement complet (`Cryptic exon (Exon i-Exon i+1):`), on calcule la longueur exacte ajoutée à l'ARNm (`mrna_bp = ref_span + _vcf_indel_seg_adj(...)`), on en déduit l'effet sur le cadre (`get_phase_tag`) et on peut dessiner la boîte `PE` correspondante dans le Sashimi.

**Pourquoi une longueur comprise entre `15` et `1000 bp`.** En dessous de `15 bp`, il s'agit presque toujours de deux sites cryptiques voisins ou chevauchants qui se font concurrence, pas d'un exon physique. Les vrais micro-exons, rares, commencent autour de cette taille et restent acceptés. Au-dessus de `1000 bp`, on sort de la taille habituelle d'un exon chez les vertébrés, y compris pour les grands exons cryptiques issus d'éléments *Alu* ou *LINE*. Cette limite évite de fusionner deux sites indépendants séparés par des dizaines de kilobases dans un grand intron.

**Pourquoi exiger au moins `20 bp` d'intron de chaque côté (`flank_ok`).** Le spliceosome a besoin d'une vingtaine de nucléotides de part et d'autre pour placer le site donneur, le point de branchement et la séquence riche en pyrimidines de l'accepteur. Le test `pe_start > intr_lo and pe_end < intr_hi` vérifie en plus que le pseudo-exon est bien contenu dans l'intron.

**Pourquoi `min(delta) >= 0.05` et `max(delta) >= 0.10`.** Un variant intronique profond crée ou renforce souvent nettement une seule des deux extrémités du pseudo-exon (`delta >= 0.10`). L'autre extrémité, qui existait déjà, ne bouge que modérément (de `0.05` à `0.09`). Ce seuil asymétrique retient ces inclusions réelles sans ramasser le bruit de fond sous `0.05`.

```python
# MobiDetailsApp/md_utilities.py:3953-3990
        for idx_up in range(len(jxn_gains)):
            for idx_dn in range(len(jxn_gains)):
                if idx_up == idx_dn or idx_up in used_gain_idx or idx_dn in used_gain_idx:
                    continue
                j_up = jxn_gains[idx_up]
                j_dn = jxn_gains[idx_dn]
                if min(j_up['delta'], j_dn['delta']) < 0.05 or max(j_up['delta'], j_dn['delta']) < 0.10:
                    continue
                if is_intra_insertion(j_up['aDist'], j_up['ref']) or is_intra_insertion(j_dn['dDist'], j_dn['ref']):
                    continue
                donor_idx, donor_shift = _find_spliceai2_exon_site(
                    j_up['dPos'], tx_exons, strand, tx_start, tx_end, 'don'
                )
                acceptor_idx, acceptor_shift = _find_spliceai2_exon_site(
                    j_dn['aPos'], tx_exons, strand, tx_start, tx_end, 'acc'
                )
                if donor_idx != -1 and donor_shift == 0 and acceptor_idx == donor_idx + 1 and acceptor_shift == 0:
                    if strand == '+':
                        pe_start = j_up['aPos'] + 1
                        pe_end = j_dn['dPos'] - 1
                    else:
                        pe_start = j_dn['dPos'] + 1
                        pe_end = j_up['aPos'] - 1
                    ref_span = pe_end - pe_start + 1
                    intr_lo = min(tx_exons[donor_idx]['end'], tx_exons[acceptor_idx]['end'])
                    intr_hi = max(tx_exons[donor_idx]['start'], tx_exons[acceptor_idx]['start'])
                    flank_ok = abs(j_up['aPos'] - j_up['dPos']) >= 20 and abs(j_dn['aPos'] - j_dn['dPos']) >= 20
                    if 15 <= ref_span <= 1000 and flank_ok and pe_start > intr_lo and pe_end < intr_hi:
                        mrna_bp = ref_span + _vcf_indel_seg_adj(pos_int, ref_seq, alt_seq, pe_start, pe_end)
                        used_gain_idx.add(idx_up)
                        used_gain_idx.add(idx_dn)
                        out_counter += 1
                        outcome_id = 'o{0}'.format(out_counter)
                        arc_color = '#c53030' if out_counter == 1 else '#0f766e'
                        max_delta = max(j_up['delta'], j_dn['delta'])
                        site_delta, site_color, site_sub = match_1d_site(
                            [(j_up['aPos'], 'acc'), (j_dn['dPos'], 'don')], 1
                        )
```

![Capture produit MobiDetails pour le pseudo-exon MET:c.-15+3300A>G](img/spliceai2/ui_met_pseudoexon_rule1.png)

*Figure 3.4a - Scénario réel de la règle 1 sur `NM_000245.4(MET):c.-15+3300A>G` : `#spliceai2_outcomes_table` et `#sai2_visual_block` reconstituent le pseudo-exon `+96 bp` (`PE`, `in-frame; check PTC`) avec double site 1D associé (`DG, -4; AG +0.10, -101`), la branche de la règle 2d `Novel 3'ss from Cryptic exon (-4->+19872)` et un cadrage initial `coreRegion` qui englobe `Exon 1` malgré le `+0.09` amont.*

#### Un cas réel qui a guidé le filtre des échos : `NM_000245.4(MET):c.-14-17T>A` (`md_utilities.py:4027-4132`)

**Ce que fait le variant.** Il s'agit de `chr7:116699054 T>A`, sur le brin `+`, situé `17 bp` avant l'exon 2 de `NM_000245.4` (`116699071..116700284`, accepteur canonique `c3 = 116699070`, soit `+16` par rapport au variant). Il crée un accepteur cryptique fort juste à côté, en `+1` (`chr7:116699055`, `AG +0.59`), ce qui allonge l'exon 2 de `15 bp`, et il affaiblit l'accepteur canonique (`AL -0.62` en `+16`). Les trois jonctions gagnées du TSV valent `JG +0.54 / +0.42 / +0.22`, et les deux jonctions perdues `JL -0.71 / -0.35`. La jonction `+0.54` est la jonction principale attendue, du donneur de l'exon 1 vers le nouvel accepteur. La jonction `+0.22` correspond au saut de l'exon 2, et la perte `-0.71` à la jonction canonique exon 1 -> exon 2.

**D'où sortent les deux autres jonctions.** La jonction gagnée `+0.42` et la jonction perdue `-0.35` partent toutes deux de la position `-3254`, soit `chr7:116699054 - 3254 = chr7:116695800`. Elles s'écrivent `JG -3254->+1` et `JL -3254->+16`. Or cette position ne correspond à rien dans `MET.json` côté RefSeq. C'est en fait le **donneur canonique `c5` de l'exon 2 de l'isoforme Ensembl/GENCODE `ENST00000456159.1`**, un exon alternatif que RefSeq ne connaît pas. Comme SpliceAI2 prédit sur tout le locus, ce donneur est déjà actif à l'état sauvage, et il s'épisse vers l'accepteur canonique de l'exon 2 (`+16`). Quand le variant déplace l'accepteur de l'exon 2 vers `+1`, ce flux suit simplement le mouvement : il quitte `+16` (d'où `JL -3254->+16`) pour rejoindre `+1` (d'où `JG -3254->+1`). Au passage, le signal 1D du donneur `chr7:116695800` baisse à peine, de `0.46` à `0.41` (**`-0.05`**).

**Pourquoi il faut les filtrer, et comment.** Affichées telles quelles, ces deux jonctions apparaîtraient comme un nouvel événement et une perte non annotée, alors qu'elles ne font que refléter le même déplacement d'accepteur vu depuis une autre isoforme. Elles encombreraient `#spliceai2_outcomes_table` et le SVG, d'autant que l'écho `JG` peut se retrouver au premier rang, devant la vraie jonction RefSeq. Pour les retirer sans jamais masquer une vraie biologie, le parseur travaille en deux temps.

*Premier temps : repérer ce qui est déjà expliqué, sans dépendre de l'ordre.* Avant d'examiner une seule jonction avec la règle 2, le parseur note les extrémités des pseudo-exons de la règle 1 (`pe_donors`, `pe_acceptors`), puis toutes les extrémités de jonctions dont **les deux** bouts appartiennent au transcrit affiché (`covered_nm_donors`, `covered_nm_acceptors`), quel que soit leur rang `k` dans le TSV. Peu importe donc que l'écho arrive avant ou après la jonction principale.

*Second temps : les 4 conditions pour écarter un écho préexistant.* Une jonction `JG` n'est retirée des conséquences et du SVG que si les quatre conditions suivantes sont réunies en même temps :
1. **Une seule de ses extrémités est inconnue du transcrit affiché, et ce n'est pas une extrémité de pseudo-exon.** L'extrémité inconnue est notée `u_pos`, l'autre est sur le transcrit affiché. Les sites de pseudo-exon reconnus par la règle 1 ne sont jamais concernés.
2. **L'extrémité connue est déjà expliquée par une jonction principale du transcrit (`s_covered`).** C'est cette condition qui protège les introns géants, au-delà de `32.7 kb`. Si l'exon partenaire est hors de la fenêtre de `+/-32.7 kb` lue par le modèle (par exemple l'exon 1 à `49 kb` de l'exon 2, dans le deuxième cas du test de non-régression), aucune jonction interne au transcrit ne couvre `+1`. `s_covered` vaut alors `False`, et la jonction `-3254->+1` est conservée car c'est la seule preuve disponible (`Novel 5'ss to Exon 2 (+15 bp 3'ss)`).
3. **Aucun gain 1D n'est prédit à l'extrémité inconnue (`not has_1d_gain_at_u`).** On entend par là un `DG` ou un `AG` d'au moins `0.05` en `u_pos`. Un site réellement créé par le variant porte un tel gain, et il ne peut donc jamais être filtré. C'est le cas de `MET:c.-15+3300A>G`, en `-4`.
4. **L'extrémité inconnue était déjà active avant la mutation (`had_wt_pair_loss or had_wt_1d_site`).** Il en faut la preuve dans le TSV : soit une perte `JL` (avec `ref >= 0.05`) qui relie `u_pos` au site d'épissage canonique `s_canon` du même exon (ici `JL -3254->+16`), soit une perte 1D (`DL` ou `AL`) en `u_pos` avec `ref >= 0.20` (ici `0.46 -> 0.41`).

Même écartée, la jonction ne disparaît pas des données : le filtre n'agit que sur `outcomes` et sur les arcs du SVG (`altJxns`, `refJxns`). Les trois rangs bruts de `JG` (`+0.54 / +0.42 / +0.22`) et de `JL` (`-0.71 / -0.35`) restent consultables dans `full6`, c'est-à-dire dans `#spliceai2_full_table`.

**Et du côté des jonctions perdues.** La règle 3 applique la même logique avec `is_echo_loss` (`md_utilities.py:4457-4498`). La perte `JL -3254->+16` aboutit à l'accepteur canonique `+16`, qui est déjà expliqué par la perte canonique `Canonical loss (Exon 1->Exon 2)` (`canon_lost_acceptors`), et aucune perte 1D d'au moins `0.10` n'est prédite en `-3254`. Elle est donc gardée dans `full6`, mais retirée des conséquences et du SVG. Au final, `MET:c.-14-17T>A` affiche exactement trois conséquences : `o1` (`Cryptic 3'ss`, `+15 bp`), `o2` (le saut de l'exon 2) et `l1` (la perte canonique).

```python
# MobiDetailsApp/md_utilities.py:4027-4065 et 4098-4132 (repérage des extrémités déjà couvertes, puis les 4 conditions pour écarter un écho)
        # track Rule 1 pseudo-exon splice anchors and order-independent primary NM_curr endpoints
        pe_donors = set()
        pe_acceptors = set()
        for pe in pseudo_exons:
            if strand == '+':
                pe_donors.add(pe['end'] + 1)
                pe_acceptors.add(pe['start'] - 1)
            else:
                pe_donors.add(pe['start'] - 1)
                pe_acceptors.add(pe['end'] + 1)

        covered_nm_donors = set()
        covered_nm_acceptors = set()
        for u_idx in used_gain_idx:
            covered_nm_donors.add(jxn_gains[u_idx]['dPos'])
            covered_nm_acceptors.add(jxn_gains[u_idx]['aPos'])

        for idx, jg in enumerate(jxn_gains):
            if idx in used_gain_idx:
                continue
            if jg['delta'] < 0.05:
                continue
            if jg['k'] > 0 and jg['delta'] < 0.10:
                continue
            intra_ins_pre = is_intra_insertion(jg['dDist'], jg['ref']) or is_intra_insertion(jg['aDist'], jg['ref'])
            d_oob_pre = exon_count > 0 and (jg['dPos'] < tx_start or jg['dPos'] > tx_end)
            a_oob_pre = exon_count > 0 and (jg['aPos'] < tx_start or jg['aPos'] > tx_end)
            if d_oob_pre or a_oob_pre or intra_ins_pre:
                continue
            d_idx_pre, _ = _find_spliceai2_exon_site(
                jg['dPos'], tx_exons, strand, tx_start, tx_end, 'don', abolished_anchors
            )
            a_idx_pre, _ = _find_spliceai2_exon_site(
                jg['aPos'], tx_exons, strand, tx_start, tx_end, 'acc', abolished_anchors
            )
            if d_idx_pre != -1 and a_idx_pre != -1:
                covered_nm_donors.add(jg['dPos'])
                covered_nm_acceptors.add(jg['aPos'])
...
            # 4-lock filter for redundant pre-existing non-RefSeq partner echoes
            if not donor_outside and not acceptor_outside and not intra_ins:
                u_pos = None
                u_type = None
                s_covered = False
                s_canon = None
                if donor_idx == -1 and not d_is_pe and acceptor_idx != -1:
                    u_pos = jg['dPos']
                    u_type = 'don'
                    s_covered = jg['aPos'] in covered_nm_acceptors
                    s_canon = tx_exons[acceptor_idx]['c3']
                elif acceptor_idx == -1 and not a_is_pe and donor_idx != -1:
                    u_pos = jg['aPos']
                    u_type = 'acc'
                    s_covered = jg['dPos'] in covered_nm_donors
                    s_canon = tx_exons[donor_idx]['c5']
                if u_pos is not None and s_covered:
                    has_1d_gain_at_u = any(
                        s['sign'] > 0 and s['delta'] >= 0.05 and s['type'] == u_type and s['gPos'] == u_pos
                        for s in active_1d
                    )
                    if not has_1d_gain_at_u:
                        had_wt_pair_loss = s_canon is not None and any(
                            (
                                (u_type == 'don' and jl['dPos'] == u_pos and jl['aPos'] == s_canon) or
                                (u_type == 'acc' and jl['aPos'] == u_pos and jl['dPos'] == s_canon)
                            ) and jl['ref'] >= 0.05
                            for jl in jxn_losses
                        )
                        had_wt_1d_site = any(
                            s['sign'] < 0 and s['ref'] >= 0.20 and s['type'] == u_type and s['gPos'] == u_pos
                            for s in active_1d
                        )
                        if had_wt_pair_loss or had_wt_1d_site:
                            continue
```

![Capture produit MobiDetails du filtre anti-écho sur MET:c.-14-17T>A](img/spliceai2/ui_met_echo_filter.png)

*Figure 3.4b - Effet concret du filtre anti-écho sur `NM_000245.4(MET):c.-14-17T>A` : le tableau interprété `#spliceai2_outcomes_table` est épuré à trois événements biologiques (`o1`, `o2`, `l1`), tandis que la table complète `#spliceai2_full_table` dépliée conserve intégralement les échos bruts hors RefSeq (`JG +0.42 (-3254 -> +1)` et `JL -0.35 (-3254 -> +16)`) et que `#sai2_visual_block` reste lisible.*

#### Règle 2 : les autres jonctions gagnées (`md_utilities.py:4067-4446`)

**Quelles jonctions sont retenues.** Un gain `JG` de moins de `0.05` n'apparaît jamais dans les conséquences. Ce plancher de `0.05` est le même pour les règles 2, 3 et 4. Pour les rangs secondaires (`k > 0`), on demande en plus `delta >= 0.10` : on garde ainsi les vrais effets multiples, comme les trois jonctions de *MET* (`+0.56` / `+0.42` / `+0.27`), sans afficher les fluctuations à `+0.01` ou `+0.02`, qui restent visibles dans `#spliceai2_full_table`.

**Dans quel ordre les cas sont examinés.** Chaque jonction retenue est classée dans le premier cas qui lui correspond :
* **Jonction hors du transcrit ou à cheval sur son extrémité** : `Out-of-bounds junction:` ou `Boundary-crossing junction:`.
* **Gain à l'intérieur d'une insertion** : `Intra-insertion junction gain:`, pour les raisons données plus haut (`dist == len(ref) - 1` et `ref == 0.0`).
* **Création d'un intron dans un gène à un seul exon** : `De novo intron creation:`.
* **Renforcement d'une jonction canonique** : les deux extrémités sont des sites d'épissage canoniques d'exons voisins, sans décalage, donc la structure du transcrit ne change pas. La règle regarde quand même si un site ou une jonction perd au moins `0.10` à l'intérieur de l'intron (`hidden_loss`, entre `intr_lo` et `intr_hi`). En effet, une jonction canonique qui se renforce reflète souvent la perte d'un exon cassette que le transcrit affiché n'annote pas. MobiDetails ajoute alors la mention `unannotated intronic site loss - check alternative isoforms`.
* **Délétion interne d'un exon, ou exitron (`is_exitron`)** : les deux extrémités tombent dans le même exon, dans l'ordre donneur puis accepteur selon le brin (`dPos < aPos` sur `+`, `dPos > aPos` sur `-`). Une partie interne de l'exon est alors retirée (`Internal exon deletion (Exon X):`). La zone retirée est ajoutée à `exon['truncs']` sans modifier `altScale`, et `_vcf_indel_seg_adj` corrige `net_bp` si une indel chevauche cette zone.
* **Saut d'un ou de plusieurs exons** (`acceptor_idx > donor_idx + 1`) : la longueur supprimée additionne celle de tous les exons sautés (`del_bp`), et tient compte d'un éventuel décalage simultané des bornes voisines (`net_bp`).
* **Allongement ou raccourcissement d'un exon** (côté 5'ss, côté 3'ss, ou des deux côtés). Si le nouveau site était déjà utilisé à l'état sauvage (`jg['ref'] >= 0.10`), il est qualifié d'**`Alternative`** ; sinon (`jg['ref'] < 0.10`) de **`Cryptic`**. Pour un allongement, `_vcf_indel_seg_adj` corrige la longueur en présence d'une indel, afin de ne pas se tromper sur le cadre. Si une délétion compense exactement l'allongement (`shift_bp == 0`), le libellé le dit clairement : `0 bp net exon length change (extension offset by deletion)`. Enfin, `get_phase_tag` distingue les transcrits non codants (`NR_`), les pertes multiples de 3 (`multiple of 3 bp, frame-preserving length`) et les décalages de cadre (`not a multiple of 3 bp, frameshift if coding`). Pour un gain multiple de 3, il ajoute **`; check PTC`**, car des nucléotides introniques insérés en phase peuvent apporter un codon stop prématuré.
* **Jonctions dont une seule extrémité est annotée** :
  * si l'une des extrémités est un bord de pseudo-exon reconnu par la règle 1 (`d_is_pe` ou `a_is_pe`), la jonction devient `Novel 3'ss from Cryptic exon` ou `Novel 5'ss to Cryptic exon` (par exemple `-4->+19872` sur `MET:c.-15+3300A>G`) ;
  * si l'une des extrémités tombe sur un exon RefSeq avec un décalage non nul (`shift_bp != 0`), ce décalage et son effet sur le cadre sont indiqués (par exemple `Novel 5'ss to Exon 2 (+15 bp 3'ss):`) ;
  * si aucune des deux extrémités n'appartient au transcrit affiché, la jonction est simplement présentée comme `Junction gain (dDist->aDist):`.

```python
# MobiDetailsApp/md_utilities.py:4134-4138 et 4242-4257 (Exitron : donor_idx == acceptor_idx)
            is_exitron = (
                not donor_outside and not acceptor_outside and not intra_ins
                and donor_idx != -1 and acceptor_idx == donor_idx
                and ((strand == '+' and jg['dPos'] < jg['aPos']) or (strand == '-' and jg['dPos'] > jg['aPos']))
            )
...
            elif is_exitron:
                ex_num = tx_exons[donor_idx]['num']
                excised_bp = abs(jg['aPos'] - jg['dPos']) + 1
                adj = _vcf_indel_seg_adj(
                    pos_int, ref_seq, alt_seq,
                    min(jg['dPos'], jg['aPos']), max(jg['dPos'], jg['aPos'])
                )
                net_bp = -max(1, excised_bp + adj)
                feat = 'Internal exon deletion (Exon {0}):'.format(ex_num)
                opt_label = 'Exon {0} internal deletion ({1} bp, {2})'.format(
                    ex_num, _sai2_signed_int(net_bp), get_short_phase(net_bp)
                )
                desc = '{0}:{1}->{2}, {3} bp intra-exonic splicing within Exon {4}'.format(
                    chrom, jg['dPos'], jg['aPos'], _sai2_signed_int(net_bp), ex_num
                )
                phase_tag = get_phase_tag(net_bp, False)
```

![Cas structuraux spéciaux traités par la règle 2c](img/spliceai2/plate_rule2c_special.svg)

*Figure 3.4c - Synthèse des quatre cas structuraux pris en charge en amont par la règle 2c : délétion interne d'exon (exitron), renforcement d'une jonction canonique avec perte cachée, gain replié à l'intérieur d'une insertion (`is_intra_insertion`) et jonction franchissant une borne du transcrit.*

```python
# MobiDetailsApp/md_utilities.py:4258-4274 et 4298-4301 (Saut d'exon simple ou multi-exons)
            elif donor_idx != -1 and acceptor_idx != -1 and acceptor_idx > donor_idx + 1:
                skipped_exons = tx_exons[donor_idx + 1:acceptor_idx]
                del_bp = 0
                for skipped_ex in skipped_exons:
                    skipped_ex['skippedBy'].append(outcome_id)
                    skipped_ex['skipDeltas'].append(jg['delta'])
                    del_bp += skipped_ex['end'] - skipped_ex['start'] + 1
                donor_net = (donor_shift or 0) + donor_ext_adj
                acceptor_net = (acceptor_shift or 0) + acceptor_ext_adj
                net_bp = donor_net + acceptor_net - del_bp
                if len(skipped_exons) == 1:
                    skip_label = 'Exon {0}'.format(skipped_exons[0]['num'])
                    skip_opt = skip_label
                else:
                    skip_label = 'Exons {0}-{1}'.format(skipped_exons[0]['num'], skipped_exons[-1]['num'])
                    skip_opt = 'Exons {0}\u2013{1}'.format(skipped_exons[0]['num'], skipped_exons[-1]['num'])
                feat_extra = []
...
                desc = '{0}:{1}->{2}, -{3} bp deletion of {4}{5}{6}'.format(
                    chrom, jg['dPos'], jg['aPos'], del_bp, skip_label, desc_extra, net_str
                )
                phase_tag = get_phase_tag(net_bp, net_bp > 0)
```

```python
# MobiDetailsApp/md_utilities.py:3829-3836 et 4329-4355 (effet sur le cadre de lecture et cas shift_bp == 0)
    def get_phase_tag(nt_delta, is_gain):
        if is_non_coding:
            return 'non-coding transcript'
        if abs(nt_delta) % 3 == 0:
            if is_gain:
                return 'multiple of 3 bp, frame-preserving length; check PTC'
            return 'multiple of 3 bp, frame-preserving length'
        return 'not a multiple of 3 bp, frameshift if coding'
...
            elif acceptor_idx != -1 and acceptor_shift == 0 and donor_idx != -1 and acceptor_idx == donor_idx + 1 and donor_shift:
                ex_num = tx_exons[donor_idx]['num']
                shift_bp = donor_shift + donor_ext_adj
                site_prefix = 'Alternative' if jg['ref'] >= 0.10 else 'Cryptic'
                site_short = 'alt.' if jg['ref'] >= 0.10 else 'cryptic'
                feat = '{0} 5\'ss (Exon {1}, {2} bp):'.format(site_prefix, ex_num, _sai2_signed_int(shift_bp))
                if shift_bp == 0:
                    opt_label = "Exon {0} 5'ss (0 bp net, {1}, {2})".format(
                        ex_num, site_short, get_short_phase(shift_bp)
                    )
                    desc = '{0}:{1}->{2}, 0 bp net exon length change (extension offset by deletion) at Exon {3} 5\'ss'.format(
                        chrom, jg['dPos'], jg['aPos'], ex_num
                    )
                else:
                    if shift_bp > 0:
                        kind_txt = '+{0} bp exon extension'.format(shift_bp)
                        kind_short = 'extension'
                    else:
                        kind_txt = '{0} bp exon truncation'.format(shift_bp)
                        kind_short = 'truncation'
                    opt_label = "Exon {0} {1} ({2} bp, {3} 5'ss, {4})".format(
                        ex_num, kind_short, _sai2_signed_int(shift_bp), site_short, get_short_phase(shift_bp)
                    )
                    desc = '{0}:{1}->{2}, {3} at Exon {4} 5\'ss'.format(
                        chrom, jg['dPos'], jg['aPos'], kind_txt, ex_num
                    )
                phase_tag = get_phase_tag(shift_bp, shift_bp > 0)
```

```python
# MobiDetailsApp/md_utilities.py:4372-4417 (jonctions dont une seule extrémité est annotée)
            elif d_is_pe and acceptor_idx == -1:
                feat = "Novel 3'ss from Cryptic exon ({0}->{1}):".format(
                    _sai2_signed_int(jg['dDist']), _sai2_signed_int(jg['aDist'])
                )
                desc = '{0}:{1}->{2} (Cryptic exon 5\'ss to unannotated intronic 3\'ss)'.format(
                    chrom, jg['dPos'], jg['aPos']
                )
            elif a_is_pe and donor_idx == -1:
                feat = "Novel 5'ss to Cryptic exon ({0}->{1}):".format(
                    _sai2_signed_int(jg['dDist']), _sai2_signed_int(jg['aDist'])
                )
                desc = '{0}:{1}->{2} (unannotated intronic 5\'ss to Cryptic exon 3\'ss)'.format(
                    chrom, jg['dPos'], jg['aPos']
                )
            elif donor_idx != -1 and acceptor_idx == -1:
                ex_num = tx_exons[donor_idx]['num']
                shift_bp = (donor_shift or 0) + donor_ext_adj
                if shift_bp == 0:
                    feat = "Novel 3'ss from Exon {0}:".format(ex_num)
                    desc = '{0}:{1}->{2} (Exon {3} 5\'ss to unannotated 3\'ss)'.format(
                        chrom, jg['dPos'], jg['aPos'], ex_num
                    )
                else:
                    feat = "Novel 3'ss from Exon {0} ({1} bp 5'ss):".format(
                        ex_num, _sai2_signed_int(shift_bp)
                    )
                    desc = '{0}:{1}->{2}, {3} bp at Exon {4} 5\'ss to unannotated 3\'ss'.format(
                        chrom, jg['dPos'], jg['aPos'], _sai2_signed_int(shift_bp), ex_num
                    )
                    phase_tag = get_phase_tag(shift_bp, shift_bp > 0)
            elif acceptor_idx != -1 and donor_idx == -1:
                ex_num = tx_exons[acceptor_idx]['num']
                shift_bp = (acceptor_shift or 0) + acceptor_ext_adj
                if shift_bp == 0:
                    feat = "Novel 5'ss to Exon {0}:".format(ex_num)
                    desc = '{0}:{1}->{2} (unannotated 5\'ss to Exon {3} 3\'ss)'.format(
                        chrom, jg['dPos'], jg['aPos'], ex_num
                    )
                else:
                    feat = "Novel 5'ss to Exon {0} ({1} bp 3'ss):".format(
                        ex_num, _sai2_signed_int(shift_bp)
                    )
                    desc = '{0}:{1}->{2}, unannotated 5\'ss to {3} bp at Exon {4} 3\'ss'.format(
                        chrom, jg['dPos'], jg['aPos'], _sai2_signed_int(shift_bp), ex_num
                    )
                    phase_tag = get_phase_tag(shift_bp, shift_bp > 0)
```

![Jonctions rattachées à un seul site canonique et jonctions non annotées classées par la règle 2d](img/spliceai2/plate_rule2d_unanchored.svg)

*Figure 3.4d - Classification des jonctions à une seule extrémité connue ou purement introniques dans la règle 2d : branche rattachée à un bord de pseudo-exon (`MET -4 -> +19872`), jonction rattachée à un seul site canonique au-delà du plafond d'allongement et gain intronique sans site canonique RefSeq.*

#### Règle 3 : les jonctions perdues (`md_utilities.py:4448-4615` et `4797-4818`)

**Trois niveaux d'exigence, jamais sous `0.05`.** La perte d'une jonction canonique entre deux exons voisins touche directement la structure principale du transcrit, et elle sert au calcul de la hauteur réduite des exons dans le Sashimi (`altScale`, par exemple `JL[2] = -0.20` sur `Exon 13->Exon 14` dans *MET*). Elle s'affiche donc dès qu'elle est au premier rang avec `delta >= 0.05`, ou à n'importe quel rang avec `delta >= 0.10`. Une perte sur une jonction annotée mais non voisine (`Exon i -> Exon j`), ou sur une extrémité non annotée, est moins directement interprétable. On lui demande d'être au premier rang avec `delta >= 0.05`, ou d'atteindre `0.25`. Pour les extrémités non annotées, il faut en plus que ce ne soit pas un écho (`not is_echo_loss`). Dans tous les cas, les trois rangs bruts de `JL` restent dans `#spliceai2_full_table`.

**Expliquer une perte canonique qui n'a pas de gain en face.** Le réseau de SpliceAI2 lit `196 608 bp` de séquence mais ne produit ses prédictions que sur les **`65 536 bp` centraux** (Methods p. 21 et Fig. 1a). La fonction `in_sai2_win` vérifie qu'une position est bien dans cette fenêtre (`-32768 <= (g_coord - pos_int) <= 32767`). Quand une jonction canonique est perdue, on cherche un gain qui l'explique (`has_coupled_gain`). Seuls comptent les gains `JG >= 0.10` liés à l'intron perdu, à ses exons voisins, ou à un saut qui englobe cet intron. Un gain lointain sans rapport ne doit pas empêcher d'afficher la note explicative. S'il n'y a pas de gain associé, la règle précise la situation : exon terminal (`5' terminal exon` ou `3' terminal exon - exon skipping not possible`), site voisin hors de la fenêtre (`flanking canonical site beyond +/-32.7 kb window - skipping not assessable`), ou perte dans la fenêtre sans aucun gain 2D (`no coupled 2D junction gain >= 0.10 within +/-32.7 kb - possible intron retention or transcript loss`).

**Dessiner aussi les pertes non canoniques retenues.** Toute perte non canonique ou non annotée qui figure dans les conséquences (`l1`, `l2`...) et qui ne fait pas partie des jonctions canoniques voisines reçoit son arc sauvage (`refJxns`) et son arc mutant (`altJxns`). L'arc mutant est gris ardoise (`#64748b`) s'il reste un flux résiduel (`alt >= 0.02`), ou devient un arc fantôme (`lostGhost: True`, `#94a3b8`) sinon. Ses extrémités sont enregistrées dans `site_oids`, si bien que sélectionner `l1` dans le SVG n'affiche jamais un graphique vide.

```python
# MobiDetailsApp/md_utilities.py:4454-4522 (in_sai2_win, is_echo_loss & has_coupled_gain ciblé)
        def in_sai2_win(g_coord):
            return -32768 <= (g_coord - pos_int) <= 32767

        canon_lost_donors = set()
        canon_lost_acceptors = set()
        for jl in jxn_losses:
            if jl['delta'] < 0.05:
                continue
            c_d_idx, c_d_shift = _find_spliceai2_exon_site(
                jl['dPos'], tx_exons, strand, tx_start, tx_end, 'don'
            )
            c_a_idx, c_a_shift = _find_spliceai2_exon_site(
                jl['aPos'], tx_exons, strand, tx_start, tx_end, 'acc'
            )
            if c_d_idx != -1 and c_d_shift == 0 and c_a_idx == c_d_idx + 1 and c_a_shift == 0:
                canon_lost_donors.add(jl['dPos'])
                canon_lost_acceptors.add(jl['aPos'])
...
            is_canon = donor_idx != -1 and donor_shift == 0 and acceptor_idx == donor_idx + 1 and acceptor_shift == 0
            is_annot_pair = donor_idx != -1 and donor_shift == 0 and acceptor_idx != -1 and acceptor_shift == 0 and acceptor_idx > donor_idx + 1
            is_echo_loss = False
            if not is_canon and not is_annot_pair:
                if donor_idx == -1 and acceptor_idx != -1 and acceptor_shift == 0 and jl['aPos'] in canon_lost_acceptors:
                    if not any(
                        s['sign'] < 0 and s['delta'] >= 0.10 and s['type'] == 'don' and s['gPos'] == jl['dPos']
                        for s in active_1d
                    ):
                        is_echo_loss = True
                elif acceptor_idx == -1 and donor_idx != -1 and donor_shift == 0 and jl['dPos'] in canon_lost_donors:
                    if not any(
                        s['sign'] < 0 and s['delta'] >= 0.10 and s['type'] == 'acc' and s['gPos'] == jl['aPos']
                        for s in active_1d
                    ):
                        is_echo_loss = True

            extra_note = ''
            if is_canon:
                intr_lo = min(tx_exons[donor_idx]['end'], tx_exons[acceptor_idx]['end'])
                intr_hi = max(tx_exons[donor_idx]['start'], tx_exons[acceptor_idx]['start'])
                has_coupled_gain = False
                for jg in jxn_gains:
                    if jg['delta'] < 0.10:
                        continue
                    jg_d_idx, _ = _find_spliceai2_exon_site(
                        jg['dPos'], tx_exons, strand, tx_start, tx_end, 'don', abolished_anchors
                    )
                    jg_a_idx, _ = _find_spliceai2_exon_site(
                        jg['aPos'], tx_exons, strand, tx_start, tx_end, 'acc', abolished_anchors
                    )
                    if (
                        jg_d_idx == donor_idx
                        or jg_a_idx == acceptor_idx
                        or intr_lo < jg['dPos'] < intr_hi
                        or intr_lo < jg['aPos'] < intr_hi
                        or (jg_d_idx != -1 and jg_a_idx != -1 and jg_d_idx < donor_idx and jg_a_idx > acceptor_idx)
                    ):
                        has_coupled_gain = True
                        break
```

```python
# MobiDetailsApp/md_utilities.py:4569-4614 (trois niveaux d'exigence pour les pertes JL, jamais sous 0.05)
            if is_canon:
                feat = 'Canonical loss (Exon {0}->Exon {1}):'.format(
                    tx_exons[donor_idx]['num'], tx_exons[acceptor_idx]['num']
                )
                opt_label = 'Canonical junction loss (Exon {0}\u2192{1})'.format(
                    tx_exons[donor_idx]['num'], tx_exons[acceptor_idx]['num']
                )
                show_in_outcomes = (jl['k'] == 0 and jl['delta'] >= 0.05) or jl['delta'] >= 0.10
            elif is_annot_pair:
                feat = 'Non-canonical junction loss (Exon {0}->Exon {1}):'.format(
                    tx_exons[donor_idx]['num'], tx_exons[acceptor_idx]['num']
                )
                opt_label = 'Non-canonical junction loss (Exon {0}\u2192{1})'.format(
                    tx_exons[donor_idx]['num'], tx_exons[acceptor_idx]['num']
                )
                show_in_outcomes = (jl['k'] == 0 and jl['delta'] >= 0.05) or jl['delta'] >= 0.25
            else:
                feat = 'Unannotated junction loss ({0}->{1}):'.format(
                    _sai2_signed_int(jl['dDist']), _sai2_signed_int(jl['aDist'])
                )
                opt_label = 'Unannotated junction loss ({0}\u2192{1})'.format(
                    _sai2_signed_int(jl['dDist']), _sai2_signed_int(jl['aDist'])
                )
                show_in_outcomes = (not is_echo_loss) and (
                    (jl['k'] == 0 and jl['delta'] >= 0.05) or jl['delta'] >= 0.25
                )

            loss_id = ''
            if show_in_outcomes:
                loss_counter += 1
                loss_id = 'l{0}'.format(loss_counter)
                outcomes.append({
                    'id': loss_id,
                    'feat': feat,
                    'optLabel': opt_label,
                    'jDelta': jl['sTxt'],
                    'jColor': get_splice_predictor_color('spliceai2', jl['delta']),
                    'jSub': '(from {0:.2f} to {1:.2f})'.format(jl['ref'], jl['alt']),
                    'sDelta': site_delta, 'sColor': site_color, 'sSub': site_sub,
                    'desc': '{0}:{1}->{2}, from {3:.2f} to {4:.2f}{5}'.format(
                        chrom, jl['dPos'], jl['aPos'], jl['ref'], jl['alt'], extra_note
                    )
                })
            jl['oid'] = loss_id
            jl['shortDesc'] = feat.rstrip(':')
            loss_key_map[(jl['dPos'], jl['aPos'])] = jl
```

![Capture produit du filtre l1 montrant l'arc fantôme lostGhost sur MET:c.3028+1G>A](img/spliceai2/ui_met_ex14_filter_loss_l1.png)

*Figure 3.4e - Filtrage de `#sai2_visual_block` sur la perte canonique `l1` (`Canonical junction loss (Exon 14 → 15) [-0.87]`) via le menu `Display:` : sur la piste `Mutant (ALT)`, la jonction abolie (`alt = 0.00 < 0.02`) apparaît comme un arc fantôme pointillé `0.00` (`lostGhost: True`) face au `0.87` de la piste `Wild-Type (REF)`, accompagné du cercle vert creux à `0.0` sur la piste `1D Sites (ALT)`.*

#### Règle 4 : quand il ne reste qu'un signal 1D (`md_utilities.py:4640-4673`)

Il arrive qu'aucune des trois premières règles ne produise de conséquence, alors qu'un site 1D bouge d'au moins `0.05` (`top_1d is not None and top_1d['delta'] >= 0.05`, avec le même plancher que pour les règles 2 et 3). MobiDetails affiche alors une ligne de repli, `1D Donor gain:`, `1D Donor loss:`, `1D Acceptor gain:` ou `1D Acceptor loss:`, complétée si possible par l'exon le plus proche (`r4_ex_note`, calculée avec `_find_spliceai2_exon_site`, sauf pour un gain situé dans une insertion). Ce cas se rencontre surtout dans les très grands introns, au-delà de `32.7 kb` : le site proche du variant est bien dans la fenêtre centrale de `65 536 bp` et reçoit un score 1D net, mais son exon partenaire est hors de la fenêtre, si bien qu'aucune jonction 2D `JG`/`JL` d'au moins `0.05` ne peut être prédite.

```python
# MobiDetailsApp/md_utilities.py:4642-4673
        if not outcomes and top_1d is not None and top_1d['delta'] >= 0.05:
            label_map = {
                'DG': '1D Donor gain:', 'DL': '1D Donor loss:',
                'AG': '1D Acceptor gain:', 'AL': '1D Acceptor loss:'
            }
            r4_oid = 'o1' if top_1d['sign'] > 0 else 'l1'
            rule4_1d_bind = (top_1d['type'], top_1d['gPos'], top_1d['sign'], r4_oid)
            r4_ex_note = ''
            if not (top_1d['sign'] > 0 and is_intra_insertion(top_1d['dist'], top_1d['ref'])):
                e_idx, e_shift = _find_spliceai2_exon_site(
                    top_1d['gPos'], tx_exons, strand, tx_start, tx_end, top_1d['type'], abolished_anchors
                )
                if e_idx != -1:
                    e_num = tx_exons[e_idx]['num']
                    site_lbl = "5'ss" if top_1d['type'] == 'don' else "3'ss"
                    if e_shift == 0:
                        r4_ex_note = ' (Exon {0} canonical {1})'.format(e_num, site_lbl)
                    else:
                        r4_ex_note = ' (Exon {0} {1}, {2} bp)'.format(
                            e_num, site_lbl, _sai2_signed_int(e_shift)
                        )
            outcomes.append({
                'id': r4_oid,
                'feat': label_map.get(top_1d['short'], '1D {0}:'.format(top_1d['short'])),
                'jDelta': '-', 'jColor': None, 'jSub': '',
                'sDelta': top_1d['sTxt'],
                'sColor': get_splice_predictor_color('spliceai2', top_1d['delta']),
                'sSub': '({0}, {1})'.format(top_1d['short'], _sai2_signed_int(top_1d['dist'])),
                'desc': '{0}:{1}, from {2:.2f} to {3:.2f}{4} (no coupled 2D junction delta >= 0.05)'.format(
                    chrom, top_1d['gPos'], top_1d['ref'], top_1d['alt'], r4_ex_note
                )
            })
```

#### D'où viennent les trois seuils `0.10`, `0.25` et `0.50`

Ces trois niveaux s'appuient directement sur les résultats du preprint SpliceAI2.
* **Au-dessus de `0.10` (`spliceai2_min`, jaune `#FFA020`)** : c'est là que le signal commence à avoir une réalité biologique mesurable. Dans la cohorte combinée gnomAD, TOPMed et UK Biobank (Fig. 3a-b, p. 15), la déplétion due à la sélection purificatrice commence à augmenter au-delà de `0.10`. Dans l'analyse RNA-seq de Genomics England (Fig. 4f, p. 17), l'intervalle `[0.1, 0.25)` est la première tranche validée.
* **Au-dessus de `0.25` (`spliceai2_mid`, orange `#FF6020`)** : c'est le seuil d'un impact modéré à fort. Dans la cohorte maladies rares de Genomics England (p. 9, Fig. 4h-i et Extended Data Fig. 5, p. 56-57), c'est **`0.25`** qui a été retenu pour prioriser les variants candidats dans les panels de gènes. Il a permis d'identifier 23 variants rares, dont 17 (environ 74 %) ont été confirmés par RNA-seq sanguin. C'est pour cela que MobiDetails utilise `0.25` pour déclencher les alertes sur le brin opposé et sur les autres transcrits, et pour filtrer les pertes `JL` non canoniques de rang secondaire.
* **Au-dessus de `0.50` (`spliceai2_max`, rouge `#FF0000`)** : c'est un impact fort. À partir de `0.50`, la déplétion des variants fréquents dans les gènes contraints (`pLI > 0.8`, Fig. 3a-b, p. 15) et le taux de confirmation par RNA-seq (Fig. 4f, p. 17) atteignent les niveaux observés pour les variants des sites canoniques essentiels et pour les variants non-sens.

![Fenêtre prédite de 65 536 bp, contexte de 196 608 bp et paliers de score SpliceAI2](img/spliceai2/plate_rule4_window.svg)

*Figure 3.4f - Articulation entre le contexte lu par SpliceAI2 (`196 608 bp`), la fenêtre effectivement prédite (`65 536 bp`, `±32 768 bp`, qui explique l'absence de `JG` dans la règle 3 sur les introns géants et le repli 1D de la règle 4) et les trois paliers de couleur `0.10 / 0.25 / 0.50` issus du preprint (dont `17/23` variants rares GEL priorisés à `>= 0.25` confirmés par RNA-seq sanguin).*

### 3.5 Deux alertes : un gène sur le brin opposé, ou un autre transcrit `NM_` du même gène

Les deux alertes de l'interface partagent le même seuil d'alerte de `0.25` (`spliceai2_mid`), mais répondent à deux logiques complémentaires résumées ci-dessous : d'une part les gènes codants chevauchants sur le brin opposé (`build_spliceai2_antisense_info`), d'autre part les isoformes `NM_` du même gène présentant une géométrie d'épissage réellement distincte (`find_spliceai2_alt_transcripts`).

```mermaid
flowchart TD
    IN(["Contexte browser : ligne tabix SpliceAI2 + otherIds (avec c.strand) + result_all_genes"])

    subgraph ANTI["Alerte 1 : Brin opposé - build_spliceai2_antisense_info() (#spliceai2_antisense_alert)"]
        A_GATE{"_sai2_antisense présent (>= 0.25) ?"}
        A_L1["Niveau 1 (SQL) : filtre otherIds sur c.strand == brin opposé (+ garde mapped_canonical vérifiant gene_symbol)"]
        A_HAS_MD{"Fiches déjà en base (mdVariants) ?"}
        A_SHOW_MD["Liens directs MobiDetails (canoniques en premier) - protein_coding_genes.tsv non lu"]
        A_L2["Niveau 2 (Repli local) : _load_spliceai2_genes_index() - cache protein_coding_genes.tsv invalidé sur st_mtime (MT->chrM, ENSG sans version)"]
        A_OVL["get_spliceai2_antisense_genes() sur [pos, pos + len(ref) - 1] -> liens Ensembl (ensgGenes) + pseudoVcf GRCh38"]
    end

    subgraph ALTTX["Alerte 2 : Autre NM_ du même gène - find_spliceai2_alt_transcripts() (#spliceai2_alt_tx_alert)"]
        T_OPEN["Ouverture unique VariantValidator/genes/{GENE}.json -> vv_tx_info + alt_tx_map"]
        T_NM["Filtre md_nm_set : NM_ créables ('ok' ou 'hg19_mapping_default') ou déjà présents dans otherIds du même gène"]
        T_SIG["_build_sai2_tx_anchors() : signatures (c3, c5) invariantes aux UTR (+ sites canoniques abolis par isoforme)"]
        T_TRIG_A["Déclencheur (a) >= 0.25 (2D ou 1D hors intra-insertion) : site canonique propre à NM_alt absent de NM_curr"]
        T_TRIG_B["Déclencheurs (b1-b4) >= 0.25 (2D JG/JL signés) : (b1) exon sauté propre ; (b2) décalage 5'ss/3'ss sur exon propre ; (b3) jonction canonique propre ; (b4) jonction canonique sur exon de géométrie (c3, c5) différente"]
        T_DEDUP["Déduplication geom_sig = (matched_site_sigs, affected_exon_sigs) - priorité : MANE Select > MANE Plus Clinical > MD canonical > RefSeq Select > version NM desc > en base > max_delta (max 5)"]
    end

    IN --> A_GATE
    A_GATE -->|"Oui"| A_L1
    A_L1 --> A_HAS_MD
    A_HAS_MD -->|"Oui"| A_SHOW_MD
    A_HAS_MD -->|"Non"| A_L2
    A_L2 --> A_OVL

    IN --> T_OPEN
    T_OPEN --> T_NM
    T_NM --> T_SIG
    T_SIG --> T_TRIG_A
    T_SIG --> T_TRIG_B
    T_TRIG_A --> T_DEDUP
    T_TRIG_B --> T_DEDUP

    classDef neutral fill:#f8fafc,stroke:#475569,color:#0f172a,stroke-width:1.5px
    classDef anti fill:#fef2f2,stroke:#dc2626,color:#7f1d1d,stroke-width:1.5px
    classDef alttx fill:#fffbeb,stroke:#d97706,color:#78350f,stroke-width:1.5px
    classDef ok fill:#f0fdf4,stroke:#16a34a,color:#14532d,stroke-width:1.5px

    class IN,A_GATE,A_HAS_MD neutral
    class A_L1,A_L2,A_OVL anti
    class T_OPEN,T_NM,T_SIG,T_TRIG_A,T_TRIG_B alttx
    class A_SHOW_MD,T_DEDUP ok
```

#### Un gène chevauchant sur le brin opposé (exemple : *MUTYH* sur `-`, *TOE1* sur `+`)

SpliceAI2 calcule ses prédictions séparément pour chaque brin qui porte un gène codant. Un variant intronique, sans effet sur le gène affiché, peut donc perturber fortement l'épissage d'un gène qui chevauche le locus sur l'autre brin, comme au locus *MUTYH* (`-`) / *TOE1* (`+`). On ne voulait ni encombrer la fiche, ni passer à côté de ces effets croisés. Voici comment c'est géré.

**Côté base de données (`api.py:782-795` et `811-815`).** La requête SQL `otherIds` récupère maintenant aussi `c.strand`. Dans la foulée, la boucle qui détermine `mapped_canonical` vérifie que le transcrit canonique trouvé appartient bien au gène affiché (`res_id['gene_symbol'] == external_data['gene']['symbol']`). Sans cette précaution, une annotation canonique déjà enregistrée pour le gène d'en face masquait le bouton permettant d'annoter le transcrit canonique du gène affiché.

**Construction de l'alerte (`build_spliceai2_antisense_info`).** L'alerte n'existe que si `get_value_from_tabix_file` a repéré sur le brin opposé un score résumé d'au moins `0.25` (`spliceai2_mid`). Si MobiDetails a déjà des fiches pour ce variant sur l'autre brin, elles sont proposées directement dans `mdVariants`, les transcrits canoniques en premier. Dans ce cas, `ensgGenes` reste vide et le fichier TSV local n'est même pas lu.

**Repli sur `protein_coding_genes.tsv` (`md_utilities.py:3310-3398`).** Quand aucune fiche n'existe encore sur l'autre brin, `_load_spliceai2_genes_index` charge à la demande le fichier `{spliceai2_folder}/protein_coding_genes.tsv`, qui donne les coordonnées GENCODE des gènes en 1-based fermé (`[gene_start, gene_end]`). Le cache se recharge tout seul si la date de modification du fichier change (`os.stat(tsv_path).st_mtime`). Au chargement, on retire le numéro de version des `ENSG`, on vérifie leur format (`^ENSG\d+(?:\.\d+)?$`) et on écrit `MT` sous la forme `chrM`. Si le fichier est absent, la fonction renvoie `{}` sans enregistrer ce résultat vide dans `_SPLICEAI2_GENES_CACHE`. Ensuite, `get_spliceai2_antisense_genes` cherche les gènes du brin opposé qui chevauchent `[pos, pos + len(ref) - 1]`, pour afficher des liens Ensembl accompagnés du `pseudoVcf` GRCh38 prêt à coller dans MobiDetails.

```python
# MobiDetailsApp/api.py:782-795 et 811-815
                    curs.execute(
                        """
                        SELECT a.feature_id, b.gene_symbol, b.refseq, b.c_name, c.canonical, c.strand
                        FROM variant a, variant_feature b, gene c
                        WHERE a.feature_id = b.id
                            AND b.gene_symbol = c.gene_symbol
                            AND b.refseq = c.refseq
                            AND a.chr = %s
                            AND pos = %s
                            AND a.pos_ref = %s
                            AND a.pos_alt = %s
                            AND a.genome_version  = 'hg38'
                            AND a.feature_id <> %s
                        """,
...
                        for res_id in res_ids:
                            if mapped_canonical is False and \
                                    res_id['canonical'] is True and \
                                    res_id['gene_symbol'] == external_data['gene']['symbol']:
                                mapped_canonical = True
```

```python
# MobiDetailsApp/md_utilities.py:3329-3398 (extraits de _load_spliceai2_genes_index et get_spliceai2_antisense_genes)
def _load_spliceai2_genes_index(tsv_path):
    # lazy mtime-aware loader for SpliceAI2 protein_coding_genes.tsv (1-based closed [gene_start, gene_end])
    try:
        st = os.stat(tsv_path)
    except (IOError, OSError):
        return {}
    cached = _SPLICEAI2_GENES_CACHE.get(tsv_path)
    if cached is not None and cached[0] == st.st_mtime:
        return cached[1]
    by_chrom_strand = {}
...
                if not re.match(r'^ENSG\d+(?:\.\d+)?$', gene_id):
                    continue
                ensg_id = gene_id.split('.')[0]
                chrom_norm = _normalize_sai2_chrom(parts[1])
                strand = parts[4].strip()
...
    _SPLICEAI2_GENES_CACHE[tsv_path] = (st.st_mtime, by_chrom_strand)
    return by_chrom_strand
...
    var_end = var_start + max(1, len(str(ref or ''))) - 1
...
    for gene_start, gene_end, ensg_id in index.get((chrom_norm, strand), ()):
        if gene_start <= var_end and var_start <= gene_end:
            if ensg_id not in seen:
                seen.add(ensg_id)
                hits.append(ensg_id)
    return hits
```

```python
# MobiDetailsApp/md_utilities.py:3410-3445 (build_spliceai2_antisense_info)
    opposite_strand = opposite_record[4]
    opp_md_variants = []
    for row in (other_ids or ()):
        if row and 'strand' in row and row['strand'] == opposite_strand:
            opp_md_variants.append({
                'feature_id': row['feature_id'],
                'gene_symbol': row['gene_symbol'],
                'refseq': row['refseq'],
                'c_name': row['c_name'],
                'canonical': bool(row['canonical'])
            })
    opp_md_variants.sort(
        key=lambda item: (not item['canonical'], item['gene_symbol'] or '', item['refseq'] or '')
    )
    if opp_md_variants:
        opp_ensg_genes = []
    else:
        opp_ensg_genes = get_spliceai2_antisense_genes(
            opposite_record[0],
            opposite_record[1],
            opposite_record[2],
            opposite_strand,
            tsv_path=tsv_path
        )
    return {
        'chrom': opposite_record[0],
        'pos': opposite_record[1],
        'ref': opposite_record[2],
        'alt': opposite_record[3],
        'strand': opposite_strand,
        'score': '{0:.2f}'.format(opposite_score),
        'color': get_splice_predictor_color('spliceai2', opposite_score),
        'pseudoVcf': pseudo_vcf,
        'mdVariants': opp_md_variants,
        'ensgGenes': opp_ensg_genes
    }
```

#### Un autre transcrit `NM_` du même gène (`md_utilities.py:4984-5364`, `api.py:634` et `1716-1764`)

Comparer naïvement toutes les isoformes d'un gène produirait énormément de bruit : la plupart des transcrits RefSeq ne diffèrent que par la longueur de leurs UTR, ou par des exons éloignés que le variant ne touche pas. La fonction `find_spliceai2_alt_transcripts` ne garde que les cas qui apportent vraiment une information, en quatre temps.

**1. Ne proposer que des transcrits que MobiDetails sait traiter.** `result_all_genes` récupère `refseq`, `canonical` et `variant_creation`. L'ensemble `md_nm_set` limite ensuite `alt_tx_map` aux `NM_` sur lesquels on peut créer un variant (`variant_creation in ('ok', 'hg19_mapping_default')`) ou déjà annotés dans `otherIds` pour ce gène. On ne suggère donc jamais un transcrit inutilisable.

**2. Comparer les exons par leurs sites d'épissage canoniques, pas par leurs bornes (`_build_sai2_tx_anchors`).** Chaque exon est résumé par sa paire de sites d'épissage canoniques `(c3, c5)`. Les UTR n'interviennent pas dans cette signature : `NM_000245.3` et `NM_000245.4` sur l'exon 14 de *MET*, qui ne diffèrent que par leurs UTR, ne déclenchent rien (`[]`). En revanche, un exon cassette, une borne d'épissage alternative, ou un exon terminal `(c3, None)` qui devient interne `(c3, c5)` sur une autre isoforme (comme l'exon 21 de *USH2A*) sont immédiatement repérés.

**3. Les cinq situations qui déclenchent l'alerte sur un autre `NM_`.** Seuls les signaux forts sont examinés (`delta >= 0.25`, le seuil `spliceai2_mid`), en vérifiant le sens de l'effet (`jxn['sign'] > 0` pour un gain) et en prenant aussi en compte les gains 1D d'au moins `0.25` (`strong_1d_sites`). L'alerte se déclenche dans l'une de ces cinq situations :
* **Le variant touche un site canonique de l'autre transcrit.** Une extrémité de jonction 2D, ou un site 1D fort (`DL`/`AL`, mais aussi les gains `DG`/`AG` d'au moins `0.25`, hors gains à l'intérieur d'une insertion), ne correspond à aucune borne canonique du `NM_` affiché mais tombe exactement sur une borne canonique de l'autre `NM_`. Cela couvre aussi les variants situés hors d'une isoforme courte, ou qui activent un site canonique alternatif sans jonction 2D d'au moins `0.25`.
* **Un exon sauté n'existe que sur l'autre transcrit.** Le saut concerne au moins un exon dont la signature `(c3, c5)` est absente du `NM_` affiché (par exemple l'exon 10 de *MET*, `+54 bp`). Le test `jxn['sign'] > 0` permet de distinguer un saut qui apparaît (`Exon 2 skipping...`) d'un saut qui disparaît (`Loss of Exon 2 skipping (JL -0.45)`).
* **Une borne d'exon se déplace sur un exon propre à l'autre transcrit.** Un site cryptique ou décalé (`d_shift` ou `a_shift`) touche un exon dont la signature `(c3, c5)` diffère. Le libellé commence par `'Loss of '` si la jonction est perdue (`jxn['sign'] < 0`).
* **La jonction est canonique sur l'autre transcrit, mais pas sur celui qui est affiché.** Le libellé est `Canonical loss...` pour une perte (`sign < 0`) et `Canonical junction...` pour un gain.
* **La jonction canonique touche un exon voisin dont la géométrie diffère.** Une jonction canonique entre exons voisins de l'autre `NM_` (`>= 0.25`) implique un exon dont la signature `(c3, c5)` n'est pas la même (par exemple l'exon 21 de *USH2A*, terminal sur un transcrit et interne sur l'autre).

**4. Un seul représentant par géométrie, en privilégiant MANE (`md_utilities.py:5297-5364`).** Quand plusieurs transcrits présentent exactement la même géométrie d'impact (`geom_sig = (matched_site_sigs, affected_exon_sigs)`), un seul est affiché. L'ordre de préférence est `MANE Select > MANE Plus Clinical > MD canonical > RefSeq Select > version NM décroissante > déjà en base > max_delta`, et l'alerte ne montre jamais plus de 5 transcrits.

```python
# MobiDetailsApp/md_utilities.py:4984-5025 (_build_sai2_tx_anchors)
def _build_sai2_tx_anchors(vv_tx_info, strand):
    # build STAR 1-based closed intron anchors (c5 donor, c3 acceptor) and UTR-invariant (c3, c5) exon signatures
    raw_exons = sorted(vv_tx_info['exons'], key=lambda ex: ex['num'])
    tx_start = int(vv_tx_info.get('tx_start', min(ex['start'] for ex in raw_exons)))
    tx_end = int(vv_tx_info.get('tx_end', max(ex['end'] for ex in raw_exons)))
    exon_count = len(raw_exons)
    exons = []
    donors = {}
    acceptors = {}
    exon_sigs = set()
    for idx, ex in enumerate(raw_exons):
        c5 = None
        if idx < exon_count - 1:
            c5 = ex['end'] + 1 if strand == '+' else ex['start'] - 1
        c3 = None
        if idx > 0:
            c3 = ex['start'] - 1 if strand == '+' else ex['end'] + 1
        ex_item = {
            'num': ex['num'],
            'start': ex['start'],
            'end': ex['end'],
            'c3': c3,
            'c5': c5
        }
        exons.append(ex_item)
        if c5 is not None:
            donors[c5] = ex_item
        if c3 is not None:
            acceptors[c3] = ex_item
        exon_sigs.add((c3, c5))
    canon_jxns = set()
    for idx in range(exon_count - 1):
        canon_jxns.add((exons[idx]['c5'], exons[idx + 1]['c3']))
    return {
        'exons': exons,
        'tx_start': tx_start,
        'tx_end': tx_end,
        'donors': donors,
        'acceptors': acceptors,
        'exon_sigs': exon_sigs,
        'canon_jxns': canon_jxns
    }
```

```python
# MobiDetailsApp/md_utilities.py:5077-5084, 5145-5193 et 5269-5292 (sens de l'effet jxn['sign'] et gains 1D >= 0.25)
    strong_1d_sites = [
        site for site in active_1d
        if site['delta'] >= threshold and not (
            site['sign'] > 0 and is_intra_insertion(site['dist'], site['ref'])
        )
    ]
    if not strong_jxns and not strong_1d_sites:
        return []
...
                    if jxn['sign'] > 0:
                        ev_desc = '{0} skipping (-{1} bp, {2}; {3} {4})'.format(
                            skip_label, skip_bp, short_phase(skip_bp), jxn['short'], jxn['sTxt']
                        )
                    else:
                        ev_desc = 'Loss of {0} skipping ({1} {2})'.format(
                            skip_label, jxn['short'], jxn['sTxt']
                        )
                    events.append((
                        jxn['delta'], 2,
                        'b1_{0}_{1}'.format(skipped_exons[0]['num'], skipped_exons[-1]['num']),
                        ev_desc
                    ))

            # Trigger (b2): cryptic/shifted exon boundary on an exon with distinct (c3, c5) geometry
            if d_idx != -1 and d_shift:
                d_ex = alt_a['exons'][d_idx]
                if (d_ex['c3'], d_ex['c5']) not in curr['exon_sigs']:
                    j_had_b_event = True
                    if jxn['delta'] > max_delta:
                        max_delta = jxn['delta']
                    affected_exon_sigs.add(('shift_don', d_ex['c3'], d_ex['c5']))
                    b2_don_prefix = '' if jxn['sign'] > 0 else 'Loss of '
                    ev_desc = "{0}Exon {1} 5'ss shift ({2} bp, {3}; {4} {5})".format(
                        b2_don_prefix, d_ex['num'], _sai2_signed_int(d_shift),
                        short_phase(d_shift), jxn['short'], jxn['sTxt']
                    )
                    events.append((
                        jxn['delta'], 2,
                        'b2_don_{0}_{1}'.format(d_ex['num'], d_shift),
                        ev_desc
                    ))
            if a_idx != -1 and a_shift:
                a_ex = alt_a['exons'][a_idx]
                if (a_ex['c3'], a_ex['c5']) not in curr['exon_sigs']:
                    j_had_b_event = True
                    if jxn['delta'] > max_delta:
                        max_delta = jxn['delta']
                    affected_exon_sigs.add(('shift_acc', a_ex['c3'], a_ex['c5']))
                    b2_acc_prefix = '' if jxn['sign'] > 0 else 'Loss of '
                    ev_desc = "{0}Exon {1} 3'ss shift ({2} bp, {3}; {4} {5})".format(
                        b2_acc_prefix, a_ex['num'], _sai2_signed_int(a_shift),
                        short_phase(a_shift), jxn['short'], jxn['sTxt']
                    )
                    events.append((
                        jxn['delta'], 2,
                        'b2_acc_{0}_{1}'.format(a_ex['num'], a_shift),
                        ev_desc
                    ))
...
        # Trigger (a) on strong 1D site changes (DL / AL / DG / AG)
        for site in strong_1d_sites:
            if site['type'] == 'don' and \
                    site['gPos'] not in curr['donors'] and \
                    site['gPos'] in alt_a['donors']:
                alt_ex = alt_a['donors'][site['gPos']]
                matched_site_sigs.add(('don', site['gPos'], alt_ex['c3'], alt_ex['c5']))
                if site['delta'] > max_delta:
                    max_delta = site['delta']
                ev_desc = "Matches canonical Exon {0} 5'ss ({1} {2})".format(
                    alt_ex['num'], site['short'], site['sTxt']
                )
                events.append((site['delta'], 1, 'a1d_don_{0}'.format(alt_ex['num']), ev_desc))
            elif site['type'] == 'acc' and \
                    site['gPos'] not in curr['acceptors'] and \
                    site['gPos'] in alt_a['acceptors']:
                alt_ex = alt_a['acceptors'][site['gPos']]
                matched_site_sigs.add(('acc', site['gPos'], alt_ex['c3'], alt_ex['c5']))
                if site['delta'] > max_delta:
                    max_delta = site['delta']
                ev_desc = "Matches canonical Exon {0} 3'ss ({1} {2})".format(
                    alt_ex['num'], site['short'], site['sTxt']
                )
                events.append((site['delta'], 1, 'a1d_acc_{0}'.format(alt_ex['num']), ev_desc))
```

```python
# MobiDetailsApp/md_utilities.py:5297-5364 (un représentant par géométrie, priorité MANE)
        # Local genomic geometry signature for deduplicating identical-impact isoforms
        geom_sig = (
            tuple(sorted(matched_site_sigs, key=sig_sort_key)),
            tuple(sorted(affected_exon_sigs, key=sig_sort_key))
        )
...
        priority = (
            0 if is_mane else 1,
            0 if is_mane_plus else 1,
            0 if is_md_canon else 1,
            0 if is_refseq_sel else 1,
            -nm_ver,
            0 if in_db else 1,
            -round(max_delta, 4),
            alt_refseq
        )
...
        prev = best_by_geom.get(geom_sig)
        if prev is None or priority < prev[0]:
            best_by_geom[geom_sig] = (priority, item)

    ranked = sorted(best_by_geom.values(), key=lambda pair: pair[0])
    return [pair[1] for pair in ranked[:max_transcripts]]
```

![Rendu W3.CSS réel des bandeaux d'alerte brin opposé et autres transcrits NM_](img/spliceai2/ui_alerts_antisense_and_alt_nm.png)

*Figure 3.5 - Rendu W3.CSS réel des deux bandeaux d'alerte (seuil `>= 0.25`, sans `danger()` ni désactivation de l'auto-échappement Jinja2), produit directement à partir des sorties de `build_spliceai2_antisense_info()` et `find_spliceai2_alt_transcripts()` sur les cas de tests unitaires `tests/test_md_utilities.py:1998-2261` (d'où proviennent les scores affichés `0.78`, `0.42`, `0.62` et `0.88`) : en haut, `#spliceai2_antisense_alert` dans ses deux modes (*MUTYH*/*TOE1* déjà présent dans `otherIds` avec badge `MD canonical`, puis repli sur `protein_coding_genes.tsv` affichant `ENSG00000132773` et le pseudo-VCF GRCh38 prêt à copier) ; en bas, `#spliceai2_alt_tx_alert` pour `NM_001127500.3(MET)` (exon 10 `+54 bp`, badge `MANE Plus Clinical`) et `NM_206933.4(USH2A)` (exon 21, badges `MD canonical` et `MANE Select`, et bouton bleu `Annotate canonical`).*

---

## 4. Ce qui est affiché, où, et pourquoi le SVG ne montre que des données réelles

### 4.1 Où va chaque information

Les résultats sont répartis sur quatre emplacements. Le but est que le généticien lise tout de suite les conséquences sur l'ARNm, tout en gardant sous la main les valeurs brutes du TSV et le contexte génomique.

| Emplacement dans l'interface | Données sources | Ce qui est affiché | Pourquoi |
|---|---|---|---|
| `#splicing_table` (`variant.html:1308-1320`) | `external_data...spliceai2Summary`, `internal_data...spliceai2SummaryColor`, `spliceai2Top1D` | Le score global en couleur et le site 1D dominant (`DL, +0`), ou le message `noMatch.spliceai2` | SpliceAI2 prend simplement sa place dans le tableau habituel des prédicteurs (`dbscSNV`, `SpliceAI`, `AbSplice`). Une vérification dans `md_variant.js:1676` empêche de masquer `#splicing_table` quand une ligne SpliceAI2 est présente |
| `#spliceai2_outcomes_table` (`variant.html:1357-1379`) | `spliceai2Visual.outcomes` | 4 colonnes (`34% / 20% / 16% / 30%`) : la conséquence, le delta 2D (`from WT to MT`), le site 1D associé, puis la description avec l'effet sur le cadre en **`<strong>`** | C'est la vue d'interprétation principale. Elle est reprise dans le PDF par `convert_dt` (`md_variant.js:1703-1725, 1994-1996`), avec les seuils de couleur propres à SpliceAI2 |
| `#spliceai2_full_table` (`variant.html:1430-1445, 1577-1603`) | `spliceai2Visual.full6` | Les 3 meilleurs résultats bruts des 6 catégories (`DG`, `DL`, `AG`, `AL`, `JG`, `JL`), masqués par défaut (`Toggle full SpliceAI2 results`) | Toutes les valeurs des 84 colonnes restent accessibles sans alourdir la fiche. À l'ouverture, `toggle_spliceai2_detailed()` appelle `columns.adjust().responsive.recalc()` (`md_variant.js:2330-2337`) |
| `plotData` -> `#sai2_svg` (`variant.html:1604-1650`) | `spliceai2Visual.plotData` | `chrom`, `pos`, `ref`, `alt`, `strand`, `cName`, `coreRegion`, `autoRegion`, `fullRegion`, `exons`, `outcomes` (`optLabel`), `altJxns`, `refJxns`, `sites1D` | Un paquet de données minimal qui se suffit à lui-même. Les exons forment une suite continue (`local_exons`), et `coreRegion`/`autoRegion` encadrent toutes les jonctions actives et les exons voisins. Si `summary == 0.0` et qu'aucune jonction n'est prédite, `zeroDefault` remplace le SVG par un simple bandeau `info(...)` |

![Table complète #spliceai2_full_table dépliée et menus Display et Scale sur MET:c.3028+1G>A](img/spliceai2/ui_met_ex14_full6_and_selectors.png)

*Figure 4.1 - Détail des contrôles dépliés sur `NM_000245.4(MET):c.3028+1G>A` : après clic sur `Toggle full SpliceAI2 results`, la table `#spliceai2_full_table` expose les 18 créneaux (6 catégories `DG`, `DL`, `AG`, `AL`, `JG`, `JL` × Top-3) issus des 84 colonnes du TSV ; dessous, l'aperçu déplié des 6 choix du menu déroulant `Display:` (construits avec `optLabel` et le delta) et des 2 modes du sélecteur `Scale:` (`Compressed View` et `True Genomic Scale`).*

### 4.2 Ce que le SVG s'interdit d'inventer (`md_utilities.py:4616-4981`)

1. **Pas de score fictif (`unmeasured: True`).** Pour donner du contexte, le SVG montre les jonctions canoniques RefSeq de la zone affichée, même si elles ne figurent pas parmi les trois meilleures `JG`/`JL` du TSV. Celles-là portent `score: None, unmeasured: True` : elles sont tracées en pointillés gris (`#94a3b8`), sans aucun chiffre, et jamais avec un faux `0.95`. Sur la piste 1D, les bornes canoniques non mesurées sont marquées de la même façon et n'apparaissent que comme une petite encoche grise sous `0.0`.
2. **L'arc fantôme d'une jonction disparue (`lostGhost: True`).** Quand une perte canonique fait tomber la jonction sous `alt < 0.02`, elle est représentée par un arc à `score: 0.0` marqué `lostGhost: True`. Cet arc n'apparaît qu'au survol, ou quand on sélectionne l'événement `l1`, `l2`... correspondant, avec un cercle vide à `0.0` sur la piste 1D. Les pertes non canoniques (par exemple `Exon 1->Exon 3`) ou non annotées retenues dans les conséquences ont, elles aussi, leurs arcs `refJxns` et `altJxns` (gris ardoise `#64748b` si `alt >= 0.02`, arc fantôme sinon). Leurs extrémités sont reliées dans `site_oids`, ce qui évite un graphique vide quand on filtre sur ces pertes.
3. **Ne rétrécir que les exons réellement touchés (`altScale`).** Seuls les exons effectivement sautés (`skipDeltas`), ou qui perdent leurs deux jonctions voisines (`delta >= 0.10`), sont dessinés moins hauts. La hauteur `altScale` est calculée directement à partir des rapports de scores du TSV, entre `0.25` et `1.0`. Les exons voisins qui servent d'ancrage restent à `1.0` et la clé `altScale` n'est pas envoyée pour eux.
4. **Une suite d'exons continue et un cadrage qui montre tout l'événement.** La zone à montrer (`outcome_coords`) inclut le variant `[var_start, var_end]`, **toutes** les jonctions actives qui ont un `oid` (même si l'un des côtés d'un pseudo-exon est sous `0.10`, comme le `+0.09` de *MET* `c.-15+3300A>G`), les pertes `jxn_losses` qui ont un `oid`, les pseudo-exons (`pseudo_exons`) et le site retenu par la règle 4 (`rule4_1d_bind`). Les listes `enclosing_indices` et `neighbor_req` garantissent que les deux exons qui encadrent ou portent le variant sont toujours inclus, même séparés par un intron de plus de `45 kb`, sur le brin `+` comme sur le brin `-`. On découpe ensuite une tranche continue d'exons, sans trou, avec `local_exons = tx_exons[min_req:max_req + 1]`. Le paquet expose `coreRegion` (les bornes exactes, sans marge) et `autoRegion` (avec une marge `pad_bp = max(450, 6 %)`). Enfin, la liste interne `oids` des boîtes fusionnées est retirée avant l'envoi au navigateur, qui ne reçoit que la chaîne `'oid'` séparée par des virgules.
5. **Des libellés courts (`optLabel`).** Ce sont de petits résumés générés automatiquement pour le menu `Display:`, par exemple `Exon 14 skipping (-141 bp, in-frame)`.

```python
# MobiDetailsApp/md_utilities.py:4618-4637 (calcul de altScale), 4787-4818 (jonctions non mesurées et arcs des pertes non canoniques retenues)
        for idx, exon in enumerate(tx_exons):
            in_jl = loss_key_map.get((tx_exons[idx - 1]['c5'], exon['c3'])) if idx > 0 else None
            out_jl = loss_key_map.get((exon['c5'], tx_exons[idx + 1]['c3'])) if idx + 1 < exon_count else None
            both_flanks_lost = bool(
                in_jl and out_jl and in_jl['delta'] >= 0.10 and out_jl['delta'] >= 0.10
            )
            if not exon['skipDeltas'] and not both_flanks_lost:
                continue
            side_retentions = []
            if in_jl and in_jl['ref'] >= 0.05:
                in_ratio = max(in_jl['alt'], exon['maxInGain']) / in_jl['ref']
                side_retentions.append(min(1.0, in_ratio))
            if out_jl and out_jl['ref'] >= 0.05:
                out_ratio = max(out_jl['alt'], exon['maxOutGain']) / out_jl['ref']
                side_retentions.append(min(1.0, out_ratio))
            if side_retentions:
                raw_scale = max(side_retentions)
            else:
                raw_scale = 1.0 - sum(exon['skipDeltas'])
            exon['altScale'] = round(max(0.25, min(1.0, raw_scale)), 3)
...
            elif not already_gained:
                ref_jxns.append({
                    'd': donor_canon, 'a': acceptor_canon, 'score': None, 'oid': '',
                    'unmeasured': True, 'desc': 'Annotated RefSeq junction ({0})'.format(canon_label)
                })
                alt_jxns.append({
                    'd': donor_canon, 'a': acceptor_canon, 'score': None, 'oid': '',
                    'unmeasured': True, 'desc': 'Annotated RefSeq junction ({0})'.format(canon_label)
                })

    # emit WT + residual/ghost arcs for retained non-canonical or unannotated losses so SVG filtering never blanks
    for jl in jxn_losses:
        loss_id = jl.get('oid')
        if loss_id and loss_id not in emitted_loss_oids:
            loss_desc = jl.get('shortDesc', 'Junction')
            ref_jxns.append({
                'd': jl['dPos'], 'a': jl['aPos'], 'score': jl['ref'], 'oid': loss_id,
                'tPref': 0.58, 'desc': 'WT {0}'.format(loss_desc)
            })
            if jl['alt'] >= 0.02:
                alt_jxns.append({
                    'd': jl['dPos'], 'a': jl['aPos'], 'score': jl['alt'], 'ref': jl['ref'],
                    'delta': -jl['delta'], 'oid': loss_id, 'col': '#64748b',
                    'tPref': 0.58, 'desc': loss_desc
                })
            else:
                alt_jxns.append({
                    'd': jl['dPos'], 'a': jl['aPos'], 'score': 0.0, 'ref': jl['ref'],
                    'delta': -jl['delta'], 'oid': loss_id, 'col': '#94a3b8',
                    'lostGhost': True, 'tPref': 0.58, 'desc': loss_desc
                })
            emitted_loss_oids.add(loss_id)
```

![Filtre Display sur o1 (Exon 14 skipping) dans #sai2_visual_block](img/spliceai2/ui_met_ex14_filter_skip_o1.png)

*Figure 4.2a - Sélection de l'événement `o1` (`Exon 14 skipping (-141 bp, in-frame) [+0.56]`) dans le menu `Display:` : seul l'arc rouge `0.64` (`Exon 13 → Exon 15`) est mis en valeur, l'exon 14 réduit sa hauteur à `altScale = 0.77` calculé directement depuis le TSV, les jonctions RefSeq non mesurées restent en pointillés gris sans score inventé, et la ligne de lecture résume l'événement filtré.*

![Filtre Display sur o2 (troncature -79 bp) avec infobulle interactive #sai2_hover_tip](img/spliceai2/ui_met_ex14_filter_trunc_o2_tooltip.png)

*Figure 4.2b - Sélection de `o2` (`Exon 14 truncation (-79 bp, cryptic 5'ss, frameshift) [+0.42]`) dans `Display:` avec survol actif : la portion retranchée de l'exon 14 (`-79 bp`) est matérialisée en pointillés, l'arc `0.48` se raccorde au site donneur cryptique, et le survol déclenche l'infobulle native `#sai2_hover_tip` affichant les coordonnées génomiques, le passage `from WT to MT` et le delta.*

### 4.3 Sécurité des templates, alertes W3.CSS et export PDF

* **L'auto-échappement Jinja2 reste actif (`variant.html:1217-1256` et `1380-1406`).** La macro existante `danger()` (`macros.html:64-74`) enveloppe son contenu dans `{% autoescape false %}`. Pour ne prendre aucun risque d'injection XSS, les panneaux `#spliceai2_antisense_alert` (`w3-pale-red`) et `#spliceai2_alt_tx_alert` (`w3-sand`) sont donc écrits directement en `<div>` W3.CSS, sans passer par elle.
* **`hgvs_prefix(refseq)|trim` (`variant.html:1231`, `1388`).** La macro `hgvs_prefix` (`macros.html:422-424`) laisse un retour à la ligne derrière elle. Sans le filtre `|trim`, on obtenait un espace parasite au milieu du nom (`c .3028+1G>A`).
* **Réutiliser `#annnotation_launcher` sans double clic (`variant.html:1397`).** Quand le transcrit canonique n'existe pas encore dans MobiDetails, le bouton `Annotate canonical` vérifie d'abord que `$('#annnotation_launcher').is(':visible')`. L'identifiant s'écrit bien avec trois `n`, comme dans `variant.html:231`. Le bouton se désactive ensuite pour éviter un double clic, puis la page défile jusqu'à `#result_display`. Le script `md_variant.js` est chargé avec le cache-buster `?20261211f` (`variant.html:22`).

```html
<!-- MobiDetailsApp/templates/md/variant.html:1380-1406 -->
{% if internal_data.splicingPredictions.spliceai2AltTranscripts %}
<div id="spliceai2_alt_tx_alert" class="w3-margin w3-panel w3-sand w3-leftbar w3-display-container">
	<span class="w3-button w3-ripple w3-display-topright w3-large" onclick="this.parentElement.style.display='none';">X</span>
	<p><strong>Other <em>{{ external_data.gene.symbol }}</em> RefSeq transcript(s) with distinct strong SpliceAI2 impact (&ge; {{ thresholds.spliceai2_mid }}):</strong></p>
	<ul style="margin:0 0 8px 0;">
		{% for alt in internal_data.splicingPredictions.spliceai2AltTranscripts %}
		<li style="margin-bottom:4px;">
			{% if alt.inDb %}
				<a href="{{ url_for('api.variant', variant_id=alt.featureId, caller='browser') }}" onclick="show_loader();">{{ alt.refseq }}(<em>{{ external_data.gene.symbol }}</em>):{{ hgvs_prefix(alt.refseq)|trim }}.{{ alt.cName }}</a>
			{% else %}
				<strong>{{ alt.refseq }}</strong>
			{% endif %}
			{% if alt.isCanonical %}{{ signal_tag('w3-green', 'MD canonical') }}{% endif %}
			{% if alt.maneSelect %}{{ signal_tag('w3-green', 'MANE Select') }}{% elif alt.manePlusClinical %}{{ signal_tag('w3-green', 'MANE Plus Clinical') }}{% elif alt.refseqSelect %}{{ signal_tag('w3-green', 'RefSeq Select') }}{% endif %}
			- max |&Delta;| = <span style="color:{{ alt.color }};font-weight:700;">{{ alt.maxDelta }}</span>: <em>{{ alt.summary }}</em>
			{% if not alt.inDb %}
				{% if alt.isCanonical and internal_data.admin.mappedCanonical == alt.refseq %}
					<button type="button" class="w3-button w3-tiny w3-blue w3-round" style="margin-left:4px;padding:2px 8px;" onclick="if ($('#annnotation_launcher').is(':visible')) { this.disabled = true; $('#annnotation_launcher').trigger('click'); } if ($('#result_display').length) { $('html, body').animate({scrollTop: Math.max(0, $('#result_display').offset().top - 120)}, 300); }">Annotate canonical</button>
				{% else %}
					<a href="{{ url_for('md.gene', gene_symbol=external_data.gene.symbol) }}" target="_blank" rel="noopener noreferrer" class="w3-small" style="margin-left:4px;" title="Open {{ external_data.gene.symbol }} gene page to annotate on {{ alt.refseq }}">(Annotate via MD {{ external_data.gene.symbol }} page)</a>
				{% endif %}
			{% endif %}
		</li>
		{% endfor %}
	</ul>
</div>
{% endif %}
```

```js
// MobiDetailsApp/static/javascript/md_variant.js:1703-1725, 1994-1996 (export PDF) et 2330-2337 (ouverture du tableau complet)
      var row_feat = (data.body[i] && data.body[i][0]) ? String(data.body[i][0]) : '';
      var is_sai2_row = row_feat.indexOf('spliceAI2') !== -1;
...
        else if (table_title === 'dbscSNV, SpliceAI and AbSplice' || table_title === 'SpliceAI2 predicted outcomes'){
          // we need to split str to get actual spliceAI values
          var split_str = d.split(" ");
          var re_sai2 = /^[+-]?\d(\.\d+)?$/;
          var re = /^\d\.\d{2}$/;
          var totest = Math.abs(parseFloat(split_str[0]));
          if (is_sai2_row) {
            if (!isNaN(totest) && re_sai2.test(split_str[0])) {
              if (totest <= 0.1) {color_style = '#00A020'}
              else if (totest > 0.5) {color_style = '#FF0000'}
              else if (totest > 0.25) {color_style = '#FF6020'}
              else if (totest > 0.1) {color_style = '#FFA020'}
            }
          }
...
    if ($.fn.DataTable.isDataTable('#spliceai2_outcomes_table')) {
      doc = convert_dt(config, "spliceai2_outcomes_table", "SpliceAI2 predicted outcomes", "table_subtitle", doc);
    }
...
function toggle_spliceai2_detailed() {
  var panel = $('#spliceai2_detailed');
  panel.toggle();
  // recalculate DataTables Responsive column widths when revealed from display:none
  if (panel.is(':visible') && $.fn.DataTable.isDataTable('#spliceai2_full_table')) {
    $('#spliceai2_full_table').DataTable().columns.adjust().responsive.recalc();
  }
}
```

---

## 5. Le visualiseur Sashimi SVG, la piste `A C G T` et les ressources serveur

Tout le JavaScript propre à SpliceAI2 se trouve dans `MobiDetailsApp/static/javascript/md_variant.js:2156-4077`, chargé avec le cache-buster `?20261211f` depuis `MobiDetailsApp/templates/md/variant.html:22`. Il est écrit en **ES5 strict** : uniquement `var` et `function`, sans `let`, `const`, fonction fléchée `=>` ni template literal. Un test statique le vérifie (`tests/test_spliceai2_acgt_js.js:23-25`). Les dimensions du canevas sont fixées par quelques constantes : `SAI2_VB_W = 980`, `SAI2_VB_H = 386`, `SAI2_EXPORT_H = 400`, `SAI2_CLIP_H = 368`, `SAI2_X_LEFT = 64`, `SAI2_X_RIGHT = 956` et `SAI2_PLOT_W = 892`.

### 5.1 Compresser les introns sans que l'image se déforme pendant le déplacement

Si l'on recalculait la compression à partir de la seule zone visible, l'image se mettrait à « respirer » à chaque fois qu'un exon entre ou sort du cadre pendant un glisser-déposer. Pour l'éviter, `build_sai2_coord_map` construit **une seule fois, au chargement**, une correspondance entre position génomique et position d'affichage (`u(g) <-> g(u)`), qui conserve l'ordre des positions. Le déplacement horizontal suit ensuite exactement la souris.

**Ce qui reste à l'échelle 1:1 (segments `uncomp`).** Les exons de `400 bp` ou moins, avec une marge de `55 bp` de chaque côté (`[start-55, end+55]`). Pour les exons plus grands, seulement leurs extrémités (`-55/+150` et `-150/+55`). Les zones d'allongement ou de raccourcissement (`+/-25 bp`). Une **bulle autour du variant, `[pos-55, var_end+55]`**, qui garantit que le zoom `±45 bp` reste entièrement à l'échelle réelle, même au fond d'un intron ou sur une délétion de 30 bp. Enfin, les sites 1D mesurés (`+/-40 bp`) et les extrémités des jonctions 2D mesurées (`+/-30 bp`).

**Comment le reste est compressé.** Les portions d'intron sans événement (`intron_comp`) prennent une largeur `min(bp, base + 40 * log10(max(10, bp)))`, avec `base = 145` quand plus de 8 exons sont affichés, et `200` sinon. L'intérieur des très grands exons (`exon_comp`) prend `min(bp, 220 + 60 * log10(max(10, bp)))`. La largeur croît donc comme un logarithme : un intron de 50 kb ne prend guère plus de place qu'un intron de 5 kb.

**Le cadrage initial et le bouton `Reset` s'adaptent à l'échelle choisie (`get_sai2_auto_range`, `is_auto_view`).** En `Compressed View`, la marge génomique de `autoRegion` serait beaucoup trop large une fois compressée. `get_sai2_auto_range` projette donc `data.coreRegion` dans l'espace d'affichage `u`, puis ajoute une marge proportionnelle, `Math.max(40, (u_hi - u_lo) * 0.05)`, sans sortir de `[0, coord_map.u_total]`. En `True Genomic Scale`, la vue utilise directement `data.autoRegion`. Tant que l'utilisateur n'a ni zoomé ni déplacé la vue (`is_auto_view === true`), changer d'échelle refait le cadrage automatiquement. La moindre interaction manuelle passe `is_auto_view` à `false`, et `Reset` le remet à `true`. C'est ce mécanisme, associé à `coreRegion`, qui garantit par exemple sur `MET:c.-15+3300A>G` que le cadrage initial et `Reset` montrent ensemble l'exon 1, le pseudo-exon et l'exon 2, alors que la jonction `Ex1->PE` n'est qu'à `+0.09`.

**Les gènes du brin `-` se lisent de gauche à droite en `Compressed View`.** On pose `is_flipped = is_compressed && data.strand === '-'`, et la position affichée devient `map_fn(g) = x_left + x_right - forward_map(g)`. La transcription se lit ainsi de 5' vers 3', de gauche à droite. En `True Genomic Scale`, on garde l'orientation GRCh38 `+`, comme dans un navigateur génomique.

**Un glisser-déposer fluide.** Les mises à jour sont synchronisées avec `requestAnimationFrame`, et la classe CSS `.sai2-dragging` (`pointer-events: none !important`, `md.css:230-235`) coupe la détection du survol pendant le déplacement.

![Compression logarithmique u(L), géométrie des arcs Sashimi et épaisseur de trait sw(score)](img/spliceai2/plate_sashimi_geometry.svg)

*Figure 5.1a - Modèle géométrique du visualiseur `SpliceAI2-visual` : compression logarithmique `u(L)` des grands introns (avec préservation 1:1 autour des exons, sites mesurés et bulle du variant), tracé cubique des arcs et loi non linéaire d'épaisseur de trait `sw(score)`.*

```js
// MobiDetailsApp/static/javascript/md_variant.js:2462-2484 et 2531-2549 (build_sai2_coord_map)
  for (var e_idx = 0; e_idx < exons.length; e_idx++) {
    var exon = exons[e_idx];
    if (exon.end - exon.start <= 400) {
      push_iv(exon.start - 55, exon.end + 55);
    }
    else {
      // keep both boundaries of very large exons at 1:1 while letting featureless interiors compress
      push_iv(exon.start - 55, exon.start + 150);
      push_iv(exon.end - 150, exon.end + 55);
    }
...
  }
  push_iv(data.pos - 55, var_end + 55);
...
  var intron_weight_base = exons.length > 8 ? 145 : 200;
  var u_acc = 0;
  for (var p = 0; p < segs.length; p++) {
    var seg = segs[p];
    seg.bp = Math.max(1, seg.e - seg.s);
    if (seg.kind === 'intron_comp') {
      seg.w = Math.min(seg.bp, intron_weight_base + 40 * Math.log10(Math.max(10, seg.bp)));
    }
    else if (seg.kind === 'exon_comp') {
      seg.w = Math.min(seg.bp, 220 + 60 * Math.log10(Math.max(10, seg.bp)));
    }
    else {
      seg.w = seg.bp;
    }
    seg.u0 = u_acc;
    seg.u1 = u_acc + seg.w;
    seg.slope = seg.w / seg.bp;
    u_acc = seg.u1;
  }
```

```js
// MobiDetailsApp/static/javascript/md_variant.js:2612-2631 (cadrage automatique get_sai2_auto_range)
function get_sai2_auto_range(data, coord_map, is_comp) {
  if (is_comp && data.coreRegion && data.coreRegion.length === 2) {
    var u_lo = coord_map.g_to_u(data.coreRegion[0]);
    var u_hi = coord_map.g_to_u(data.coreRegion[1]);
    if (u_hi < u_lo) {
      var tmp_u = u_lo;
      u_lo = u_hi;
      u_hi = tmp_u;
    }
    var u_pad = Math.max(40, (u_hi - u_lo) * 0.05);
    var lo_u = Math.max(0, u_lo - u_pad);
    var hi_u = Math.min(coord_map.u_total, u_hi + u_pad);
    if (hi_u <= lo_u) {
      lo_u = 0;
      hi_u = coord_map.u_total;
    }
    return [coord_map.u_to_g(lo_u), coord_map.u_to_g(hi_u)];
  }
  return [data.autoRegion[0], data.autoRegion[1]];
}
```

```js
// MobiDetailsApp/static/javascript/md_variant.js:3009-3037 (build_spliceai2_scale)
function build_spliceai2_scale(state, g_min, g_max, x_left, x_right, is_compressed) {
  var data = state.data;
  var cm = state.coord_map;
  var plot_w = x_right - x_left;
  var is_flipped = is_compressed && data.strand === '-';
  var forward_map;

  if (!is_compressed) {
    var g_span = Math.max(1e-6, g_max - g_min);
    forward_map = function(g_pos) {
      return x_left + ((g_pos - g_min) / g_span) * plot_w;
    };
  }
  else {
    var u_min = cm.g_to_u(g_min);
    var u_max = cm.g_to_u(g_max);
    var u_span = Math.max(1e-6, u_max - u_min);
    forward_map = function(g_pos) {
      return x_left + ((cm.g_to_u(g_pos) - u_min) / u_span) * plot_w;
    };
  }

  var map_fn = function(g_pos) {
    return is_flipped ? (x_left + x_right - forward_map(g_pos)) : forward_map(g_pos);
  };
  map_fn.flipped = is_flipped;
  map_fn.segs = cm.segs;
  return map_fn;
}
```

```js
// MobiDetailsApp/static/javascript/md_variant.js:2773-2801 (déplacement 1:1) et 2905-2919 (zoom ±45 bp)
    window.addEventListener('mousemove', function(ev) {
      if (!sai2_state || !sai2_state.dragging) {
        return;
      }
      if ((ev.buttons & 1) === 0) {
        end_sai2_drag();
        return;
      }
      var rect = svg.getBoundingClientRect();
      var dx_svg = (ev.clientX - sai2_state.drag_start_x) * (SAI2_VB_W / Math.max(200, rect.width));
      var dx_frac = dx_svg / SAI2_PLOT_W;
      var start_lo = sai2_state.drag_start_range[0];
      var start_hi = sai2_state.drag_start_range[1];
      var span = start_hi - start_lo;
      var sign = (sai2_state.drag_is_compressed && sai2_state.data.strand === '-') ? 1 : -1;
      var shift = sign * dx_frac * span;
      var cm = sai2_state.coord_map;
      if (sai2_state.drag_is_compressed) {
        var clamped_u = clamp_sai2_range(start_lo + shift, start_hi + shift, 0, cm.u_total);
        sai2_state.view_min = cm.u_to_g(clamped_u[0]);
        sai2_state.view_max = cm.u_to_g(clamped_u[1]);
      }
      else {
        var clamped_g = clamp_sai2_range(start_lo + shift, start_hi + shift, cm.dom_min, cm.dom_max);
        sai2_state.view_min = clamped_g[0];
        sai2_state.view_max = clamped_g[1];
      }
      schedule_sai2_render();
    });
...
function zoom_spliceai2_base() {
  if (!sai2_state) {
    return;
  }
  clear_sai2_hover();
  sai2_state.is_auto_view = false;
  var data = sai2_state.data;
  var cm = sai2_state.coord_map;
  var ref_len = Math.max(1, (data.ref || '').length);
  var center = data.pos + Math.floor((ref_len - 1) / 2);
  var clamped = clamp_sai2_range(center - 45, center + 45, Math.max(1, cm.dom_min), cm.dom_max);
  sai2_state.view_min = clamped[0];
  sai2_state.view_max = clamped[1];
  render_spliceai2_sashimi();
}
```

![Capture produit sur brin moins pour NM_206933.4(USH2A):c.15520-1G>T](img/spliceai2/ui_ush2a_minus_strand.png)

*Figure 5.1b - Rendu réel sur un gène du brin `-` (`NM_206933.4(USH2A):c.15520-1G>T`) : en `Compressed View`, l'axe est retourné pour se lire de `5' → 3'` de gauche à droite (`Exon 70` → `Exon 71` → `Exon 72`), mettant en évidence la compétition des accepteurs cryptiques `-13 bp` et `-15 bp` ainsi que le saut combiné `Exon 71 skipping + cryptic 3'ss (-13 bp)`.*

### 5.2 Dessiner les arcs : courbes de Bézier, épaisseur et couleurs (`render_spliceai2_sashimi`, `resolve_corner_anchor`)

**La zone de tracé.** Un `<clipPath id="sai2_plot_clip">` délimite la partie visible (`x=64..956`, `y=18..386`). Toutes les positions d'exons et d'arcs sont calculées sans être rognées, même quand un exon sort de l'écran. Un arc qui part vers un exon hors champ reste ainsi accroché au vrai coin de cet exon, et c'est seulement le dessin final qui est coupé au bord.

**L'étiquette du variant.** Le nom `cName`, placé au sommet du trait pointillé rouge, utilise la même police que les autres titres du SVG : `font-family="Arial,sans-serif"`, `font-size="9.5"`, `fill="#991b1b"`, sans le gras `700` qui la rendait trop lourde. Sa position horizontale est bornée grâce à `est_half_w` (`x_left + est_half_w .. x_right - 135 - est_half_w`), pour qu'elle ne chevauche jamais l'indication d'orientation `GRCh38 (+ strand)`.

#### La forme des arcs : des courbes de Bézier cubiques (`sai2_bezier_pt`, `sai2_solve_bezier_t`, `assign_sai2_tiers`)

**Rappel rapide (courbes de Bézier et polynômes de Bernstein).** En dessin vectoriel (SVG), une **courbe de Bézier cubique** permet de tracer un arc lisse entre un point de départ `P0` et un point d'arrivée `P3` en utilisant deux points de contrôle intermédiaires `P1` et `P2` qui attirent la courbe vers le haut et fixent sa pente au départ et à l'arrivée (la courbe ne passe pas par `P1` ni `P2`, ils servent simplement de poignées de courbure). Pour calculer la position exacte d'un point sur l'arc quand on avance de `t = 0` (départ) à `t = 1` (arrivée), on fait une moyenne pondérée des quatre points dont les poids sont donnés par les quatre **polynômes de Bernstein de degré 3** : `B_0(t) = (1-t)^3`, `B_1(t) = 3(1-t)^2*t`, `B_2(t) = 3(1-t)*t^2` et `B_3(t) = t^3`. Ces quatre poids sont toujours positifs et leur somme vaut toujours `1`, ce qui garantit un tracé continu et prévisible : `B(t) = (1-t)^3 P0 + 3(1-t)^2 t P1 + 3(1-t) t^2 P2 + t^3 P3`, calculé directement par `sai2_bezier_pt` avec `u = 1 - t`.

**Où partent et arrivent les arcs (`resolve_corner_anchor`).** `P0 = (px1, y1)` et `P3 = (px2, y2)` sont posés sur le coin supérieur (`yTop`) de la boîte d'exon concernée. La fonction cherche la bonne boîte dans cet ordre :
1. la boîte d'extension qui appartient à cette conséquence précise (`ext_boxes[a].oid.split(',').indexOf(j_oid) !== -1`, à `1 bp` près). Grâce au `split(',')`, une boîte fusionnée dont l'`oid` vaut `'o1,o2'` accroche correctement l'arc `o1` comme l'arc `o2`, sans qu'une extension voisine `o3` ne vienne les capter ;
2. sinon, une borne d'exon canonique ou de pseudo-exon, à `1 bp` près, puisque les sites d'épissage canoniques en convention STAR sont décalés d'une base hors de l'exon ;
3. sinon, une autre extension, toujours à `1 bp` près ;
4. et en dernier recours, un site cryptique à l'intérieur d'un exon.

Le choix du bord gauche ou droit de la boîte se fait en coordonnées génomiques, puis s'inverse si l'axe est retourné (`x_of.flipped`, brin `-` en vue compressée). On rentre enfin d'un demi-trait (`inset = Math.min(sw_num * 0.5, box_w * 0.5)`) pour que le bord extérieur du trait affleure exactement le flanc du rectangle.

**Pourquoi l'arc décolle bien à la verticale.** Les deux points de contrôle sont placés exactement au-dessus des pieds de l'arc, `P1 = (px1, cy)` et `P2 = (px2, cy)`, ce qui donne la commande SVG `M px1,y1 C px1,cy px2,cy px2,y2`. Avec ce choix, la vitesse horizontale de la courbe est nulle aux deux extrémités (`x'(0) = x'(1) = 0`) : l'arc monte d'abord tout droit, dans le prolongement du coin de l'exon, avant de s'incurver.

Ce choix simplifie aussi le calcul horizontal. En regroupant les poids de Bernstein, on a `(1 - t)^3 + 3(1 - t)^2 t = 1 - 3t^2 + 2t^3` et `3(1 - t)t^2 + t^3 = 3t^2 - 2t^3`. L'abscisse s'écrit donc simplement `x(t) = px1 + (px2 - px1) * (3t^2 - 2t^3)`. Quand un arc est coupé par le bord du graphique, `sai2_solve_bezier_t` inverse cette formule par dichotomie, en 8 itérations, pour retrouver le `t` qui correspond au milieu de la partie visible. On peut alors y centrer le badge chiffré, en vérifiant avec `sai2_boxes_overlap` qu'il ne chevauche pas un autre badge.

**Comment on obtient la hauteur voulue.** Au milieu de la courbe (`t = 0.5`), les poids de Bernstein valent `1/8`, `3/8`, `3/8` et `1/8`. La hauteur du sommet est donc `B_y(0.5) = 0.125 * (y1 + y2) + 0.75 * cy`. Pour que le sommet atteigne exactement la hauteur souhaitée `apex_y`, il suffit de prendre `cy = (apex_y - 0.125 * (y1 + y2)) / 0.75`. Cela reste vrai quand les deux exons n'ont pas la même hauteur (`y1 != y2`). La hauteur souhaitée dépend de l'étage attribué à l'arc par `assign_sai2_tiers` : `56 %`, `72 %` ou `86 %` de la hauteur de piste `lane_h`, pour que des arcs qui se chevauchent ne se superposent pas. Ces étages sont calculés une seule fois au chargement, et les jonctions non mesurées (`unmeasured`) restent toujours à l'étage `0`.

#### L'épaisseur du trait suit l'usage de la jonction (`sw_num`)

* Pour une jonction mesurée, l'épaisseur vaut `sw_num = 1.3 + 2.6 * Math.pow(Math.max(0.05, score_val), 2.1)`, appliquée au score d'usage : le score `ALT` sur la piste `Mutant (ALT)`, le score `WT` sur la piste `Wild-Type (REF)`. L'exposant `2.1` compense à l'œil la racine cubique du TSV (`usage^(1/3)`), qui tasse les scores élevés, et fait nettement ressortir les jonctions dominantes. Le trait passe ainsi d'environ `1.30 px` (score `0.05`) à environ `1.91 px` (`0.50`), puis `3.90 px` (`1.00`). Chaque arc est doublé d'un `<path>` invisible de `10 px` (`stroke="transparent" stroke-width="10"`) pour qu'il soit facile à survoler à la souris.
* Les arcs en pointillés (`stroke-dasharray="4,3"`) ont une épaisseur fixe : `1.20 px` avec une opacité de `0.55`, et sans badge chiffré, pour les jonctions RefSeq de contexte (`unmeasured: true`) ; `1.50 px` pour les arcs fantômes (`lostGhost: true`, `alt < 0.02`), qui n'apparaissent qu'au survol ou quand on sélectionne l'événement.

#### Six couleurs, une par type de jonction (`col`, `md_utilities.py:3986, 4142-4145, 4777, 4784, 4809, 4815`, `md_variant.js:3156, 3348`)

* **`#c53030`** (rouge brique) : le gain de jonction **principal**, `o1` (un gain d'au moins `0.10` traité par la règle 2, ou un pseudo-exon de la règle 1) ;
* **`#0f766e`** (sarcelle) : les gains **secondaires** (`o2`, `o3`... quand il y a plusieurs effets), ou un gain faible (`0.05 <= delta < 0.10`) ;
* **`#2b6cb0`** (bleu MobiDetails) : une jonction canonique entre exons voisins, conservée ou résiduelle (`alt >= 0.02`), sur la piste `Mutant (ALT)` ;
* **`#64748b`** (gris ardoise) : le flux résiduel (`alt >= 0.02`) d'une perte non canonique ou non annotée retenue par la règle 3, sur la piste `Mutant (ALT)` ;
* **`#718096`** (gris bleuté) : toutes les jonctions mesurées de la piste `Wild-Type (REF)` (`base_col`) ;
* **`#94a3b8`** (gris clair, en pointillés) : les jonctions RefSeq non mesurées (`unmeasured: true`) et les arcs fantômes des pertes totales (`lostGhost: true`).

**L'export SVG (`download_spliceai2_svg`).** Le bouton d'export clone le SVG affiché, agrandit le `viewBox` à `0 0 980 400`, ajoute un fond blanc `#ffffff` et place le filigrane `MobiDetails - SpliceAI2 Visual` en `x="956" y="393"`. Le fond et le filigrane n'existent que dans le fichier téléchargé, pas à l'écran.

![Polynômes de Bernstein de degré 3, tangentes verticales et placement des étiquettes d'arc](img/spliceai2/plate_bezier_bernstein.svg)

*Figure 5.2 - Construction analytique des courbes de Bézier cubiques de `md_variant.js` : décomposition sur les polynômes de Bernstein de degré 3, décollage vertical imposé par `P1`/`P2`, hauteur exacte au sommet `B(0.5)` et résolution de l'abscisse d'étiquette par `sai2_solve_bezier_t`.*

```js
// MobiDetailsApp/static/javascript/md_variant.js:3039-3062 (sai2_bezier_pt et sai2_solve_bezier_t) et 3069-3098 (assign_sai2_tiers)
function sai2_bezier_pt(x1, y1, cx1, cy1, cx2, cy2, x2, y2, t) {
  var u = 1 - t;
  return {
    x: u * u * u * x1 + 3 * u * u * t * cx1 + 3 * u * t * t * cx2 + t * t * t * x2,
    y: u * u * u * y1 + 3 * u * u * t * cy1 + 3 * u * t * t * cy2 + t * t * t * y2
  };
}

// Invert x(t) = 3t^2 - 2t^3 on [0, 1] to find the Bezier parameter matching a visible screen x
function sai2_solve_bezier_t(frac) {
  var f = Math.max(0, Math.min(1, frac));
  var lo = 0;
  var hi = 1;
  for (var iter = 0; iter < 8; iter++) {
    var mid = (lo + hi) * 0.5;
    if (mid * mid * (3 - 2 * mid) < f) {
      lo = mid;
    }
    else {
      hi = mid;
    }
  }
  return (lo + hi) * 0.5;
}
...
function assign_sai2_tiers(junctions) {
  var sorted = junctions.slice().sort(function(a, b) {
    var ua = a.unmeasured ? 0 : 1;
    var ub = b.unmeasured ? 0 : 1;
    if (ua !== ub) {
      return ua - ub;
    }
    return Math.abs(a.d - a.a) - Math.abs(b.d - b.a);
  });

  var placed = [];
  for (var i = 0; i < sorted.length; i++) {
    var jxn = sorted[i];
    if (jxn.unmeasured) {
      jxn._tier = 0;
      continue;
    }
    var lo = Math.min(jxn.d, jxn.a);
    var hi = Math.max(jxn.d, jxn.a);
    var level = 0;
    for (var p = 0; p < placed.length; p++) {
      if (!(hi <= placed[p].lo + 5 || lo >= placed[p].hi - 5)) {
        level = Math.max(level, placed[p].lvl + 1);
      }
    }
    jxn._tier = Math.min(2, level);
    placed.push({ lo: lo, hi: hi, lvl: jxn._tier });
  }
  return sorted;
}
```

```js
// MobiDetailsApp/static/javascript/md_variant.js:3270-3292 (resolve_corner_anchor) et 3319-3371 (épaisseur sw_num, point de contrôle cy, couleur col et tracé SVG)
    function resolve_corner_anchor(g_pos, sw_num, j_oid) {
      var raw_x = x_of(g_pos);
      function snap_box(box) {
        var box_w = Math.max(1, box.pxR - box.pxL);
        var inset = Math.min(sw_num * 0.5, box_w * 0.5);
        var is_g_end = Math.abs(g_pos - box.gEnd) <= Math.abs(g_pos - box.gStart);
        var use_right = x_of.flipped ? !is_g_end : is_g_end;
        return { x: use_right ? (box.pxR - inset) : (box.pxL + inset), y: box.yTop };
      }
      // 1) prefer extension box owned by this exact outcome ID (supports merged comma-joined oids, distance <= 1 bp)
      if (j_oid) {
        for (var a = 0; a < ext_boxes.length; a++) {
          if (ext_boxes[a].oid && ext_boxes[a].oid.split(',').indexOf(j_oid) !== -1 && (Math.abs(g_pos - ext_boxes[a].gStart) <= 1 || Math.abs(g_pos - ext_boxes[a].gEnd) <= 1)) {
            return snap_box(ext_boxes[a]);
          }
        }
      }
      // 2) canonical or pseudo-exon boundary (STAR intron anchor is always 1 bp outside exon edge)
      for (var b = 0; b < exon_boxes.length; b++) {
        if (Math.abs(g_pos - exon_boxes[b].gStart) <= 1 || Math.abs(g_pos - exon_boxes[b].gEnd) <= 1) {
          return snap_box(exon_boxes[b]);
        }
      }
...
      var is_unm = Boolean(jxn.unmeasured);
      var is_ghost = Boolean(jxn.lostGhost);
      var score_val = is_unm ? 0.10 : (jxn.score || 0);
      var sw_num = is_unm ? 1.2 : (is_ghost ? 1.5 : (1.3 + 2.6 * Math.pow(Math.max(0.05, score_val), 2.1)));
      var sw_str = sw_num.toFixed(2);
      var anc_d = resolve_corner_anchor(jxn.d, sw_num, jxn.oid);
      var anc_a = resolve_corner_anchor(jxn.a, sw_num, jxn.oid);
      var p_left = anc_d.x <= anc_a.x ? anc_d : anc_a;
      var p_right = anc_d.x <= anc_a.x ? anc_a : anc_d;
      var px1 = p_left.x;
      var y1 = p_left.y;
      var px2 = p_right.x;
      var y2 = p_right.y;
      if (px2 - px1 < 4 || px2 < x_left || px1 > x_right) {
        continue;
      }

      // cubic Bezier control y solved so midpoint B(0.5) hits apex_y exactly: cy = (apex_y - 0.125*(y1+y2)) / 0.75
      var tier = jxn._tier || 0;
      var tier_heights = [lane_h * 0.56, lane_h * 0.72, lane_h * 0.86];
      var apex_y;
      if (is_unm) {
        apex_y = Math.min(Math.min(y1, y2) - 11, y_base - lane_h * 0.46);
      }
      else {
        apex_y = Math.min(Math.min(y1, y2) - (14 + tier * 13), y_base - tier_heights[tier]);
      }
      apex_y = Math.max(y_top + 4, apex_y);
      var cy = (apex_y - 0.125 * (y1 + y2)) / 0.75;
      var col = is_unm ? '#94a3b8' : (is_alt ? (jxn.col || base_col) : base_col);

      var delta_txt;
      if (is_unm) {
        delta_txt = ' - Not in Top-3 \u0394 (unscored in TSV)';
      }
      else if (is_alt && jxn.delta !== undefined) {
        delta_txt = ' (\u0394 ' + (jxn.delta >= 0 ? '+' : '') + jxn.delta.toFixed(2) + ', from ' + jxn.ref.toFixed(2) + ' to ' + score_val.toFixed(2) + ')';
      }
      else {
        delta_txt = ' (WT ' + score_val.toFixed(2) + ')';
      }
      var tip = sai2_esc_html(jxn.desc + ': ' + data.chrom + ':' + jxn.d.toLocaleString() + ' \u2192 ' + jxn.a.toLocaleString() + delta_txt);
      var oid_attr = sai2_esc_html(jxn.oid || '');
      var path_d = 'M ' + px1.toFixed(2) + ',' + y1.toFixed(2) + ' C ' + px1.toFixed(2) + ',' + cy.toFixed(2) + ' ' + px2.toFixed(2) + ',' + cy.toFixed(2) + ' ' + px2.toFixed(2) + ',' + y2.toFixed(2);
      var grp_cls = is_ghost ? 'sai2-only-active sai2-interactive' : 'sai2-arc-grp sai2-interactive';
      var dash_attr = (is_unm || is_ghost) ? ' stroke-dasharray="4,3"' : '';
      var op_attr = is_unm ? ' stroke-opacity="0.55"' : '';
      var style_attr = is_ghost ? ' style="display:none;"' : '';

      svg_parts.push('<g class="' + grp_cls + '"' + style_attr + ' data-oids="' + oid_attr + '" data-tip="' + tip + '">');
      svg_parts.push('<path d="' + path_d + '" fill="none" stroke="transparent" stroke-width="10"/>');
      svg_parts.push('<path d="' + path_d + '" fill="none" stroke="' + col + '" stroke-width="' + sw_str + '"' + dash_attr + op_attr + '/>');
      svg_parts.push('</g>');
```

```js
// MobiDetailsApp/static/javascript/md_variant.js:2951-2977 (download_spliceai2_svg)
  var clone = svg.cloneNode(true);
  clone.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
  clone.setAttribute('viewBox', '0 0 ' + SAI2_VB_W + ' ' + SAI2_EXPORT_H);
  clone.setAttribute('width', String(SAI2_VB_W));
  clone.setAttribute('height', String(SAI2_EXPORT_H));
  clone.removeAttribute('style');
  clone.classList.remove('sai2-dragging');

  // prepend a crisp white background so standalone viewers do not render transparency as dark
  var bg_rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
  bg_rect.setAttribute('x', '0');
  bg_rect.setAttribute('y', '0');
  bg_rect.setAttribute('width', String(SAI2_VB_W));
  bg_rect.setAttribute('height', String(SAI2_EXPORT_H));
  bg_rect.setAttribute('fill', '#ffffff');
  clone.insertBefore(bg_rect, clone.firstChild);

  // append subtle watermark only on exported SVG files
  var wm_text = document.createElementNS('http://www.w3.org/2000/svg', 'text');
  wm_text.setAttribute('x', '956');
  wm_text.setAttribute('y', '393');
  wm_text.setAttribute('text-anchor', 'end');
  wm_text.setAttribute('font-family', 'Arial,sans-serif');
  wm_text.setAttribute('font-size', '9.5');
  wm_text.setAttribute('fill', '#94a3b8');
  wm_text.textContent = 'MobiDetails - SpliceAI2 Visual';
  clone.appendChild(wm_text);
```

### 5.3 L'endpoint Flask `POST /spliceai2_seq` (`MobiDetailsApp/ajax.py:3196-3248`)

C'est un endpoint volontairement léger. Il ne fait aucune requête PostgreSQL et profite automatiquement de la protection CSRF globale (`csrf.init_app(app)`) ; une requête `GET` reçoit un HTTP `405`. Il vérifie `chrom`, `start` et `end` par expressions régulières et refuse toute fenêtre de plus de `600 bp`. Il lit ensuite la séquence dans `hg38.2bit` avec `twobitreader`, en convertissant les coordonnées 1-based en indices 0-based (`current_chrom[start_int - 1:clamped_end].upper()`). Le fichier est toujours refermé dans le bloc `finally`, et si `hg38.2bit` est absent ou illisible, l'endpoint répond proprement par un HTTP `503`.

```python
# MobiDetailsApp/ajax.py:3196-3248
@bp.route('/spliceai2_seq', methods=['POST'])
def spliceai2_seq():
    chrom_raw = request.form.get('chrom', '').strip()
    start_raw = request.form.get('start', '').strip()
    end_raw = request.form.get('end', '').strip()
    if not (
        re.match(r'^(?:[1-9]|1[0-9]|2[0-2]|X|Y|M)\Z', chrom_raw) and
        re.match(r'^[1-9]\d{0,9}\Z', start_raw) and
        re.match(r'^[1-9]\d{0,9}\Z', end_raw)
    ):
        return jsonify({'error': 'Invalid chromosome or coordinate parameters'}), 400
    start_int = int(start_raw)
    end_int = int(end_raw)
    if start_int < 1 or end_int < start_int:
        return jsonify({'error': 'Invalid coordinate range'}), 400
    if (end_int - start_int + 1) > 600:
        return jsonify({'error': 'Requested window exceeds 600 bp limit'}), 400
    two_bit_path = '{0}.2bit'.format(
        md_utilities.local_files['human_genome_hg38']['abs_path']
    )
    if not os.path.isfile(two_bit_path):
        return jsonify({'error': 'GRCh38 2bit reference genome unavailable'}), 503
    genome = None
    try:
        genome = twobitreader.TwoBitFile(two_bit_path)
        chr_key = 'chr{0}'.format(chrom_raw)
        if chr_key not in genome:
            return jsonify({'error': 'Chromosome not found in GRCh38 2bit'}), 404
        current_chrom = genome[chr_key]
        chrom_len = len(current_chrom)
        if start_int > chrom_len:
            return jsonify({'error': 'Start coordinate exceeds chromosome length'}), 400
        clamped_end = min(end_int, chrom_len)
        seq = current_chrom[start_int - 1:clamped_end].upper()
        if len(seq) != (clamped_end - start_int + 1):
            return jsonify({'error': 'Unexpected sequence length returned'}), 500
        return jsonify({
            'chrom': chrom_raw,
            'start': start_int,
            'end': clamped_end,
            'seq': seq
        })
    except Exception:
        return jsonify({'error': 'GRCh38 2bit reference genome unavailable'}), 503
    finally:
        if genome is not None:
            try:
                if hasattr(genome, 'close'):
                    genome.close()
                elif getattr(genome, '_file_handle', None) is not None:
                    genome._file_handle.close()
            except Exception:
                pass
```

### 5.4 La piste de séquence `A C G T`, à la demande (`md_variant.js:2168-2328` et `3637-4041`)

**1. Afficher les bases dans le bon sens, y compris pour les indels.**
* Quand l'axe n'est pas retourné (gène sur le brin `+`, ou mode `True Genomic Scale`), la piste porte l'étiquette `GRCh38 (+)` et montre les bases telles que `hg38.2bit` les renvoie. Sur un gène du brin `-` en `True Genomic Scale`, un donneur canonique se lit donc `AC` et un accepteur `CT`, de gauche à droite, exactement comme dans IGV ou UCSC.
* En `Compressed View` sur un gène du brin `-` (`x_of.flipped === true`), la piste porte l'étiquette `5'->3' (-)`. L'axe inverse l'ordre des positions (`g+1` se retrouve à gauche de `g`) et `sai2_complement_base` remplace chaque base par sa complémentaire. Le donneur, qui s'écrit `AC` sur le brin `+` (`g`=`A`, `g+1`=`C`), apparaît alors **`GT`** de gauche à droite, et l'accepteur `CT` apparaît **`AG`**, comme on a l'habitude de les lire.
* **Pour les indels** (`sai2_format_variant_alt` et `render_sai2_seq_track`), la base d'ancrage du VCF est retirée, et la séquence est passée en complément inverse avec `sai2_revcomp_seq` si l'axe est retourné. Les bases délétées sont barrées d'un trait horizontal (`y=363`). Le repère d'insertion est placé en `x_of(pos + 0.5)`, c'est-à-dire entre `pos` et `pos+1`, ce qui le met automatiquement à gauche de la base d'ancrage quand le brin `-` est retourné.

**2. N'afficher les lettres que là où elles sont lisibles (au moins `7.5 px/bp`, `sai2_compute_seq_segments`).** Comme certaines zones sont compressées et d'autres non, la résolution varie d'un segment à l'autre. Le moteur la calcule donc segment par segment (`seg_px_per_bp = px_per_u * seg.slope`). Seuls les segments assez zoomés, à au moins `7.5 px/bp`, affichent les lettres `A C G T` avec les couleurs d'IGV. Les segments d'intron compressés à côté sont représentés par une bande discrète `#f1f5f9`, ponctuée de `···`.

**3. Charger la séquence par blocs de 500 bp, sans requêtes inutiles.** Les requêtes portent sur des blocs alignés `[c_idx*500 + 1, (c_idx+1)*500]`, donc toujours sous la limite de `600 bp`. On attend `90 ms` pendant un déplacement et `30 ms` au repos avant d'envoyer une requête. Un même bloc n'est jamais demandé deux fois en parallèle (`seq_inflight`), et une réponse arrivée en retard, alors que la vue a changé entre-temps, est ignorée (`seq_epoch`). Le jeton CSRF est envoyé dans l'en-tête `X-CSRFToken` de chaque appel, sans toucher à `$.ajaxSetup`. Un HTTP `503` désactive la piste pour de bon (`seq_unavailable = true`), alors qu'une erreur passagère est simplement retentée après `10 s`. Si le serveur n'a pas le génome, la page continue donc de fonctionner normalement, simplement sans la piste.

**4. Vérifier que la séquence correspond bien au variant avant d'afficher quoi que ce soit (`sai2_required_ref_chunks`, `sai2_verify_ref_against_cache`).** Avant de dessiner la moindre lettre, le navigateur vérifie que chaque base de `data.ref` (jusqu'à 500 bp, même si elle chevauche deux blocs, de part et d'autre de la frontière `500/501`) correspond exactement à la séquence lue dans `hg38.2bit`. En cas de désaccord (`mismatch`) ou de `REF` invalide (`invalid_ref`), la piste est entièrement désactivée et un message explique pourquoi.

Le diagramme de séquence ci-dessous retrace le dialogue complet entre le visualiseur SVG (`md_variant.js`), le cache mémoire par blocs de `500 bp`, l'endpoint `POST /spliceai2_seq` (`ajax.py`) et `hg38.2bit`, y compris le contrôle bloquant de cohérence `REF` et l'orientation des bases sur le brin `-`.

```mermaid
sequenceDiagram
    participant User as Utilisateur (SVG)
    participant JS as md_variant.js
    participant Cache as seq_cache (blocs 500 bp)
    participant Flask as ajax.py (POST /spliceai2_seq)
    participant TwoBit as hg38.2bit (twobitreader)

    User->>JS: Zoom (±45 bp, Ctrl+molette) ou déplacement horizontal
    JS->>JS: sai2_compute_seq_segments() - calcule seg_px_per_bp par segment

    alt Aucun segment >= 7.5 px/bp
        JS-->>User: Affiche invite Zoom in (±45 bp) - zéro requête réseau
    else Au moins un segment >= 7.5 px/bp
        JS->>Cache: Cherche blocs visibles + sai2_required_ref_chunks(pos, ref)

        opt Blocs manquants (hors seq_inflight et cooldown 10 s)
            JS->>JS: Débounce (90 ms en drag, 30 ms au repos) + enregistre seq_epoch
            JS->>Flask: POST /spliceai2_seq (X-CSRFToken, chrom, start, end <= 500 bp)
            Flask->>Flask: Contrôle CSRF + regex chrom/start/end + fenêtre <= 600 bp (sinon 400/405)
            Flask->>TwoBit: Ouvre hg38.2bit, lit current_chrom[start-1:clamped_end].upper(), ferme dans finally

            alt hg38.2bit absent ou illisible (HTTP 503)
                Flask-->>JS: HTTP 503 (GRCh38 2bit reference genome unavailable)
                JS-->>User: seq_unavailable = true - piste A C G T désactivée proprement
            else Lecture réussie (HTTP 200)
                TwoBit-->>Flask: Séquence GRCh38 (+) en majuscules
                Flask-->>JS: JSON {chrom, start, end, seq}
                JS->>Cache: Si seq_epoch inchangé, stocke dans seq_cache[c_idx]
            end
        end

        JS->>Cache: sai2_verify_ref_against_cache(pos, ref, seq_cache) (jusqu'à 500 bp)

        alt mismatch ou invalid_ref
            JS-->>User: seq_ref_verified = false - piste bloquée avec message d'erreur
        else ok (REF vérifié base par base)
            JS->>JS: Si Compressed View et brin - (flipped) : axe inversé + sai2_complement_base() / sai2_revcomp_seq() (5'→3' -, GT/AG), sinon GRCh38 (+)
            JS-->>User: Rendu SVG : lettres IGV (>= 7.5 px/bp), repères d'indels, bandes grises compressées
        end
    end
```

```js
// MobiDetailsApp/static/javascript/md_variant.js:2175-2207 (couleurs IGV, complément et complément inverse) et 2294-2317 (indels)
var SAI2_BASE_COLORS = {
  A: '#009600',
  C: '#0000cc',
  G: '#d17105',
  T: '#cc0000',
  N: '#777777'
};

function sai2_complement_base(base_ch) {
  var u = String(base_ch || '').toUpperCase();
  if (u === 'A') {
    return 'T';
  }
  if (u === 'T') {
    return 'A';
  }
  if (u === 'C') {
    return 'G';
  }
  if (u === 'G') {
    return 'C';
  }
  return 'N';
}

function sai2_revcomp_seq(seq_str) {
  var s = String(seq_str || '');
  var out = [];
  for (var i = s.length - 1; i >= 0; i--) {
    out.push(sai2_complement_base(s.charAt(i)));
  }
  return out.join('');
}
...
  if (ref_u.length > 1 && alt_u.length === 1 && ref_u.charAt(0) === alt_u.charAt(0)) {
    var del_plus = ref_u.slice(1);
    var del_disp = is_flipped ? sai2_revcomp_seq(del_plus) : del_plus;
    var del_lbl = del_disp.length <= 4 ? ('del ' + del_disp) : ('del ' + del_disp.length + ' bp');
    return {
      kind: 'del',
      delStartOffset: 1,
      delEndOffset: ref_u.length - 1,
      delDisp: del_disp,
      label: del_lbl,
      color: '#c53030'
    };
  }
  if (ref_u.length === 1 && alt_u.length > 1 && ref_u.charAt(0) === alt_u.charAt(0)) {
    var ins_plus = alt_u.slice(1);
    var ins_disp = is_flipped ? sai2_revcomp_seq(ins_plus) : ins_plus;
    var ins_lbl = ins_disp.length <= 4 ? ('+' + ins_disp) : ('+' + ins_disp.length + ' bp');
    return {
      kind: 'ins',
      insDisp: ins_disp,
      label: ins_lbl,
      color: '#c53030'
    };
  }
```

```js
// MobiDetailsApp/static/javascript/md_variant.js:2244-2275 (vérification de REF, y compris à cheval sur deux blocs)
function sai2_required_ref_chunks(pos, ref_str) {
  var expected = String(ref_str || '').toUpperCase().replace(/\s+/g, '');
  if (!expected || typeof pos !== 'number' || isNaN(pos) || pos < 1) {
    return [];
  }
  var check_len = Math.min(expected.length, SAI2_SEQ_CHUNK_SIZE);
  var c_lo = sai2_chunk_index(pos);
  var c_hi = sai2_chunk_index(pos + check_len - 1);
  var out = [];
  for (var c = c_lo; c <= c_hi; c++) {
    out.push(c);
  }
  return out;
}

function sai2_verify_ref_against_cache(pos, ref_str, cache) {
  var expected = String(ref_str || '').toUpperCase().replace(/\s+/g, '');
  if (!expected || typeof pos !== 'number' || isNaN(pos) || pos < 1) {
    return 'invalid_ref';
  }
  var check_len = Math.min(expected.length, SAI2_SEQ_CHUNK_SIZE);
  for (var k = 0; k < check_len; k++) {
    var base = sai2_lookup_cached_base(pos + k, cache);
    if (base === undefined) {
      return 'pending';
    }
    if (base === null || base.toUpperCase() !== expected.charAt(k)) {
      return 'mismatch';
    }
  }
  return 'ok';
}
```

```js
// MobiDetailsApp/static/javascript/md_variant.js:3649-3679 (sélection des segments à au moins 7.5 px/bp)
  var cm = state.coord_map;
  var u_min = cm.g_to_u(g_min);
  var u_max = cm.g_to_u(g_max);
  var px_per_u = SAI2_PLOT_W / Math.max(1e-6, u_max - u_min);
  var segs = cm.segs || [];
  for (var i = 0; i < segs.length; i++) {
    var seg = segs[i];
    if (seg.e < g_min || seg.s > g_max) {
      continue;
    }
    var vis_s = Math.max(g_min, seg.s);
    var vis_e = Math.min(g_max, seg.e);
    if (vis_e <= vis_s) {
      continue;
    }
    var seg_px_per_bp = px_per_u * seg.slope;
    if (seg_px_per_bp >= SAI2_SEQ_MIN_PX_PER_BP) {
      var g_lo = Math.max(1, Math.ceil(vis_s));
      var g_hi = Math.floor(vis_e);
      if (eligible.length && g_lo <= eligible[eligible.length - 1].e) {
        g_lo = eligible[eligible.length - 1].e + 1;
      }
      if (g_hi >= g_lo) {
        eligible.push({ s: g_lo, e: g_hi, pxPerBp: seg_px_per_bp });
      }
    }
    else {
      compressed.push({ s: vis_s, e: vis_e, pxPerBp: seg_px_per_bp });
    }
  }
  return { eligible: eligible, compressed: compressed, hasEligible: eligible.length > 0 };
```

```js
// MobiDetailsApp/static/javascript/md_variant.js:3745-3805 (chargement par blocs de 500 bp, CSRF, seq_epoch, arrêt définitif sur 503)
      if (state.seq_cache[c_idx] || state.seq_inflight[c_idx]) {
        return;
      }
      state.seq_inflight[c_idx] = true;
      var bounds = sai2_chunk_bounds(c_idx);
      var req_epoch = state.seq_epoch;
      var req_headers = {};
      if (state.csrf_token) {
        req_headers['X-CSRFToken'] = state.csrf_token;
      }
      $.ajax({
        url: state.seq_url,
        type: 'POST',
        dataType: 'json',
        headers: req_headers,
        data: {
          chrom: state.seq_chrom,
          start: bounds.start,
          end: bounds.end
        }
      }).done(function(resp) {
        if (sai2_state !== state || state.seq_epoch !== req_epoch) {
          return;
        }
        if (resp && typeof resp.seq === 'string' && typeof resp.start === 'number' && typeof resp.end === 'number') {
          state.seq_cache[c_idx] = {
            start: resp.start,
            end: resp.end,
            seq: resp.seq.toUpperCase()
          };
          delete state.seq_failed_chunks[c_idx];
          if (state.seq_ref_verified === null) {
            var v_res = sai2_verify_ref_against_cache(state.data.pos, state.data.ref, state.seq_cache);
            if (v_res === 'ok') {
              state.seq_ref_verified = true;
            }
            else if (v_res === 'mismatch' || v_res === 'invalid_ref') {
              state.seq_ref_verified = false;
              state.seq_ref_error = v_res;
            }
          }
        }
        else {
          state.seq_failed_chunks[c_idx] = Date.now();
        }
      }).fail(function(xhr) {
        if (sai2_state !== state || state.seq_epoch !== req_epoch) {
          return;
        }
        if (xhr && xhr.status === 503) {
          state.seq_unavailable = true;
        }
        else {
          state.seq_failed_chunks[c_idx] = Date.now();
        }
      }).always(function() {
        delete state.seq_inflight[c_idx];
        if (sai2_state === state && state.seq_epoch === req_epoch) {
          schedule_sai2_render();
        }
      });
```

```js
// MobiDetailsApp/static/javascript/md_variant.js:3986-4024 (render_sai2_seq_track : complément et repères des indels)
  for (var ei = 0; ei < eligible.length; ei++) {
    var eseg = eligible[ei];
    var fsize = eseg.pxPerBp < 9.0 ? '9.5' : '10.5';
    for (var g = eseg.s; g <= eseg.e; g++) {
      var raw_base = sai2_lookup_cached_base(g, state.seq_cache);
      if (raw_base === undefined) {
        var mc = sai2_chunk_index(g);
        if (vis_missing_chunks.indexOf(mc) === -1) {
          vis_missing_chunks.push(mc);
        }
        continue;
      }
      if (raw_base === null) {
        continue;
      }
      var disp_base = x_of.flipped ? sai2_complement_base(raw_base) : raw_base.toUpperCase();
      var base_col = sai2_base_color(disp_base);
      var bx = x_of(g);
      svg_parts.push('<text class="sai2-seq-base" x="' + bx.toFixed(1) + '" y="' + SAI2_SEQ_TEXT_Y + '" text-anchor="middle" font-family="\'SFMono-Regular\',Consolas,\'Liberation Mono\',Menlo,monospace" font-size="' + fsize + '" font-weight="700" fill="' + base_col + '">' + disp_base + '</text>');
      drawn_bases++;
    }
  }

  // draw deletion strikethrough, insertion caret, and oriented ALT indicator row (y=383, inside clipPath)
  if (var_info && var_overlay) {
    if (var_overlay.kind === 'del') {
      svg_parts.push('<line x1="' + (var_overlay.l + 1).toFixed(1) + '" y1="363" x2="' + (var_overlay.r - 1).toFixed(1) + '" y2="363" stroke="#c53030" stroke-width="1.2" class="sai2-seq-base"/>');
    }
    else if (var_overlay.kind === 'ins') {
      svg_parts.push('<g class="sai2-interactive" data-tip="' + var_tip + '">');
      svg_parts.push('<rect x="' + (var_overlay.ax - 4).toFixed(1) + '" y="' + SAI2_SEQ_Y_TOP + '" width="8" height="18" fill="transparent"/>');
      svg_parts.push('<line x1="' + var_overlay.ax.toFixed(1) + '" y1="354.5" x2="' + var_overlay.ax.toFixed(1) + '" y2="371.5" stroke="#c53030" stroke-width="1.6"/>');
      svg_parts.push('<line x1="' + (var_overlay.ax - 2.5).toFixed(1) + '" y1="354.5" x2="' + (var_overlay.ax + 2.5).toFixed(1) + '" y2="354.5" stroke="#c53030" stroke-width="1.4"/>');
      svg_parts.push('<line x1="' + (var_overlay.ax - 2.5).toFixed(1) + '" y1="371.5" x2="' + (var_overlay.ax + 2.5).toFixed(1) + '" y2="371.5" stroke="#c53030" stroke-width="1.4"/>');
      svg_parts.push('</g>');
    }
    var alt_x = Math.max(x_left + 22, Math.min(x_right - 22, var_overlay.ax));
    svg_parts.push('<g class="sai2-interactive" data-tip="' + var_tip + '"><text x="' + alt_x.toFixed(1) + '" y="' + SAI2_SEQ_ALT_Y + '" text-anchor="middle" font-family="\'SFMono-Regular\',Consolas,\'Liberation Mono\',Menlo,monospace" font-size="9.5" font-weight="700" fill="' + var_info.color + '">' + sai2_esc_html(var_info.label) + '</text></g>');
  }
```

![Capture produit de la piste A C G T après clic sur le bouton ±45 bp](img/spliceai2/ui_met_ex14_acgt_zoom.png)

*Figure 5.4 - Vue de `#sai2_visual_block` sur `NM_000245.4(MET):c.3028+1G>A` après clic sur le bouton `±45 bp` de la barre d'outils : les 91 bases GRCh38 réelles (`...CCAGAAG [G] TATATTTC...`) sont affichées en couleurs IGV à l'échelle 1:1 (au-dessus du seuil de `7.5 px/bp`), avec l'indicateur mutant `▲A` aligné juste sous le cercle creux de perte 1D du site donneur canonique `GT`.*

### 5.5 Données nécessaires sur le serveur (rien de nouveau à installer)

Toutes les ressources utilisées sont déjà présentes dans l'arborescence habituelle `/data/MobiDetails/resources/` :
1. **Les fichiers SpliceAI2, avec leurs index et le BED** (`local_files['spliceai2_folder']` = `/static/resources/spliceai/v2/GRCh38/`) :
   * `snv/chr{1..22,X,Y}.filtered.tsv.bgz` (+ `.tbi`) et `snv/spliceai2_covered.bed.gz` (+ `.tbi`)
   * `indel/chr{1..22,X,Y}.filtered.tsv.bgz` (+ `.tbi`)
   * `protein_coding_genes.tsv` *(facultatif : s'il manque, l'alerte sur le brin opposé n'affiche simplement pas de gène `ENSG` et garde les fiches déjà en base et le pseudo-VCF)*
2. **Les exons RefSeq** (`local_files['variant_validator']`) : `{GENE}.json`.
3. **Le génome de référence GRCh38** (`local_files['human_genome_hg38'] + '.2bit'`) : `hg38.2bit` *(déjà requis par MobiDetails ; s'il manque, l'endpoint répond `503` et seule la piste de séquence disparaît)*.

---

## 6. Tests automatisés et vérifications (43/43)

Les **43 nouveaux tests consacrés à SpliceAI2** sont répartis en trois suites, qui tournent sans base PostgreSQL et sans monter `/data/MobiDetails`. Ils s'ajoutent aux 11 tests tabix déjà présents dans `tests/test_md_utilities.py` et aux vérifications statiques (syntaxe ES5 et arbre syntaxique Python 3.6.8).

```bash
# 1. Vérification syntaxique ES5 & compilation / AST Python 3.6.8 strict
node --check MobiDetailsApp/static/javascript/md_variant.js tests/test_spliceai2_acgt_js.js
python3 -m py_compile MobiDetailsApp/md_utilities.py tests/test_md_utilities.py

# 2. Tests unitaires JS (piste A C G T, brins +/- GT/AG, indels revcomp, cache 500 bp, contrôle REF, export SVG, cadrage auto/Reset, oid fusionné) - 12/12
node tests/test_spliceai2_acgt_js.js

# 3. Tests unitaires Flask POST /spliceai2_seq (CSRF, validation, 0-based 2bit, 400/404/405/503) - 22/22
pytest --noconftest tests/test_spliceai2_seq.py -v

# 4. Tests unitaires Python SpliceAI2 (sur mddev avec le venv MobiDetails) - inclut les 11 tests tabix existants + 9 nouveaux tests purs
PYTHONPATH=. ./venv/bin/pytest tests/test_md_utilities.py -k "SpliceAI2 or spliceai2 or vv_json" -v
```

### Détail des 43 tests

1. **`tests/test_md_utilities.py` (9 tests Python)** :
   * `test_parse_spliceai2_record_minus_strand_and_skipping` (`L1681`) : brin `-`, saut de l'exon 2, site 3'ss cryptique à `+12 bp`, perte canonique, `altScale` appliqué au seul exon sauté, plusieurs `oids` sur un même élément, jonctions `unmeasured` sans faux score, et sentinelles `-0.0` bien ignorées.
   * `test_parse_spliceai2_record_pseudo_exon_and_guards` (`L1748`) : appariement d'un pseudo-exon de `+96 bp`, variant hors du transcrit affiché, gains à l'intérieur d'une insertion (`ref == 0.0`), correction de longueur pour une délétion VCF (`+4 - 1 = +3 bp`) et limite de la fenêtre `+/-32.7 kb`.
   * `test_parse_spliceai2_record_met_exon14_real_tsv` (`L1817`) : rejoue la vraie ligne tabix GRCh38 de `NM_000245.4(MET):c.3028+1G>A` et vérifie `altScale = 0.77`, `optLabel`, l'effet sur le cadre, l'affichage `from WT to MT` et la présence de `plotData.ref/alt`.
   * `test_parse_spliceai2_record_auto_region_enclosing_exons` (`L1870`) : vérifie le cadrage initial et `Reset` sur deux situations. D'abord un pseudo-exon de l'intron 1 de *MET* (`c.-15+3300A>G`), dont la jonction `Ex1->PE` vaut `+0.09`, sous `0.10`, et la jonction `PE->Ex2` `+0.22`. Ensuite des variants introniques d'un seul côté, dans un intron géant de `60 kb`, sur les brins `+` et `-` (avec `local_exons` continu, `coreRegion`, `autoRegion` et la jonction canonique de contexte).
   * `test_spliceai2_antisense_genes_and_builder` (`L1952`) : bornes 1-based fermées de `protein_coding_genes.tsv`, conversion `MT -> chrM`, chevauchement par une indel, retrait de la version des `ENSG`, rechargement du cache sur `mtime`, et les trois scénarios `MUTYH`/`TOE1` (fiche déjà en base, gène `ENSG`, fichier TSV manquant).
   * `test_get_gene_exons_from_vv_json_single_open` (`L2029`) : vérifie qu'un seul `open()` de `{GENE}.json` suffit pour obtenir `current_tx` et `alt_tx_map`, et que `get_exons_from_vv_json` se comporte comme avant.
   * `test_find_spliceai2_alt_transcripts_anti_noise_and_clinical_cases` (`L2137`) : vérifie qu'aucune alerte n'est levée pour une simple différence d'UTR ou un exon éloigné (`MET:c.3028+1G>A`), puis teste les cinq situations de déclenchement (exon 10 de *MET*, *USH2A*) et la préférence donnée à MANE.
   * `test_parse_spliceai2_record_rules_p0_p1_audit` (`L2463`) : six cas de non-régression sur les règles d'interprétation.
     1. `MET:c.-14-17T>A`, avec l'écho non RefSeq placé au premier rang : le repérage préalable ne dépend pas de l'ordre, les échos `JG`/`JL` sont écartés, la boîte fusionnée vaut `oid == 'o1,o2'` sans exposer la clé `oids`, et tout reste dans `full6`.
     2. Le contre-exemple de l'intron géant (`> 32.7 kb`), où `-3254->+1` reste bien parmi les conséquences.
     3. `MET:c.-15+3300A>G`, avec deux sites associés par `match_1d_site` (`DG, -4; AG +0.18, -101`) et la jonction rattachée au pseudo-exon `Novel 3'ss from Cryptic exon (-4->+19872):`.
     4. Un intron court (`100 bp`) qui vérifie `in_bounds` exon par exon, une troncature dans l'exon au-delà de `300 bp` (`-1251 bp`), un exitron de `-301 bp` (`Internal exon deletion`) et une insertion sur la borne `seg_lo`.
     5. Une perte non canonique d'au moins `0.25` (`Exon 1->Exon 3`), qui produit bien `refJxns` et un arc `lostGhost` et relie `sites1D`.
     6. `find_spliceai2_alt_transcripts`, qui distingue les pertes `JL` (`Loss of ...`) et prend en compte les gains 1D d'au moins `0.25` hors insertion.
   * `test_parse_spliceai2_record_biology_guided_extension_cap` (`L2679-2844`) : vérifie sur les deux brins (`+` et `-`) le plafond d'allongement d'exon `300 bp / 1 000 bp` guidé par l'abolition du site canonique, ainsi que la transmission de `abolished_anchors` à la règle 4 et à `find_spliceai2_alt_transcripts`.
     1. Brin `+` (dernière base de l'exon 1, `DL = -0.39` sur `Ex1 c5` + `Canonical loss Ex1->Ex2` + `JG` à `+650 bp`) débloqué en `Cryptic 5'ss (Exon 1, +650 bp):` (`exts` `+650 bp`, cadre renseigné), et cas symétrique brin `-` (`+540 bp` sur `Ex2 c3` avec `AL = -0.52` -> `Cryptic 3'ss (Exon 2, +540 bp):`).
     2. Même jonction à `+650 bp` sans `DL`/`AL` ni perte canonique : reste plafonnée à `300 bp` et classée `Novel 5'ss to Exon 2:` (aucune boîte `exts`).
     3. Extension à `+1150 bp` (`> 1 000 bp`) même avec `DL = -0.45` sur `Ex1 c5` : dépasse le plafond de `1 000 bp` et reste classée `Novel 5'ss to Exon 2:`.
     4. Contrôle intronique profond (`+600 bp`, à plus de `300 bp` des deux exons) avec `Canonical loss = -0.30` mais `DL = 0` et `AL = 0` : `_get_spliceai2_abolished_anchors` reste vide (`set()`) et la jonction reste `Novel 5'ss to Exon 2:`.
     5. Repli en l'absence de signal 1D (variant dans l'exon 1, `Canonical loss = -0.45`, `DL = 0`, `AL = 0`) : débloque uniquement `Ex1 c5` (`Cryptic 5'ss (Exon 1, +480 bp):`) sans débloquer `Ex2 c3` situé à `20 kb` (qui reste `Novel 3'ss from Exon 1:`).
2. **`tests/test_spliceai2_seq.py` (22 tests pytest autonomes)** :
   * `test_get_method_rejected_405` (1) : une requête `GET` est refusée avec un HTTP `405`.
   * `test_csrf_protection_enforced` (1) : l'endpoint n'a pas de `@csrf.exempt`, et une requête sans jeton CSRF reçoit un HTTP `400`.
   * `test_invalid_params_return_400` (17 cas paramétrés, `payload0..payload16`) : refus des chromosomes invalides (`chr1`, `MT`, `23`, tentatives d'injection), des coordonnées `start`/`end` nulles, négatives, inversées ou non numériques, et de toute fenêtre de plus de `600 bp`.
   * `test_exact_zero_based_slice_and_clamping` (1) : découpage 0-based exact (`start-1:end`), arrêt propre en fin de chromosome, passage en majuscules.
   * `test_file_handle_fallback_closed_and_error_degradation` (1) : fermeture de `_file_handle`, HTTP `404` pour un chromosome inconnu et HTTP `503` si le fichier `.2bit` est absent ou illisible.
   * `test_parse_spliceai2_record_exposes_ref_alt_in_plot_data` (1) : `plotData['ref']` et `plotData['alt']` sont bien présents, en majuscules.
3. **`tests/test_spliceai2_acgt_js.js` (12 tests Node.js, plus la vérification statique ES5)** :
   * `IGV colors, complement, and revcomp helpers`
   * `Plus-strand Compressed View renders GT donor, AG acceptor, GRCh38 (+)`
   * `Minus-strand Compressed View (flipped) renders GT donor & AG acceptor`
   * `Minus-strand True Genomic Scale renders uncomplemented GRCh38 (+) AC & CT`
   * `Per-segment >= 7.5 px/bp gating renders only uncomp bases and muted compressed band`
   * `zoom_spliceai2_base keeps ±45 bp 100% uncomp for deep intronic SNV & 30 bp deletion`
   * `REF verification across 500 bp boundary, mismatch total block, and invalid_ref guard`
   * `Oriented ALT formatting & rendering for flipped deletion, insertion, and complex indel`
   * `Chunk cache dedup, out-of-order responses, CSRF header, transient fail, and 503 latch`
   * `download_spliceai2_svg exports 980x400 with watermark at y=393`
   * `init_spliceai2_visual & reset_spliceai2_zoom frame Exon 1..2 in both scales with clean Arial 9.5px variant label` (`L683-762`)
   * `resolve_corner_anchor snaps both o1 and o2 arcs to comma-joined ext.oid` (`L764-817`) : une boîte d'extension fusionnée (`oid: 'o1,o2'`) accroche bien les deux arcs `o1` et `o2` à son coin supérieur (`y = 113.00`), tandis qu'une boîte voisine `o3` garde son propre ancrage (`y = 95.00`).

---

## 7. Deux modifications propres à `mddev`, à ne pas envoyer en production

La branche `spliceai2-visual` contient deux commits qui ne servent qu'à contourner des problèmes de droits Unix sur le serveur de développement `mddev`. Certains fichiers y appartiennent à `mobidetails:mobidetails` avec des droits `700`, et l'utilisateur `hakim` ne peut pas les lire.

| Commit SHA | Fichier et fonction | Modification (uniquement pour `mddev`) | Pourquoi c'était nécessaire sur `mddev` |
|---|---|---|---|
| **`0cd3b58`** | `MobiDetailsApp/md_utilities.py` -> `check_position_in_bed` (`L6482-6484`) | `except FileNotFoundError:` devient `except (FileNotFoundError, PermissionError):` | `/data/MobiDetails/resources/exons_enhancers/hg38_EE.bed` est en `-rwx------` (propriétaire `mobidetails`), ce qui faisait planter la page variant sous l'utilisateur `hakim`. |
| **`28ad8ee`** | `MobiDetailsApp/md_utilities.py` -> `get_value_from_tabix_file` (`L800-803`) | `tb = tabix.open(tabix_file)` est entouré d'un `try / except tabix.TabixError:` | L'index `AlphaGenome` n'est pas lisible sur `mddev`, et `tabix.TabixError` était levée avant même d'arriver au bloc SpliceAI2. |

**Les deux morceaux de code à retirer avant la PR :**

```python
# MobiDetailsApp/md_utilities.py:800-803 (commit 28ad8ee - mddev-only)
    try:
        tb = tabix.open(tabix_file)
    except tabix.TabixError:
        return 'Match failed in {}'.format(text)
```

```python
# MobiDetailsApp/md_utilities.py:6482-6484 (commit 0cd3b58 - mddev-only)
    except (FileNotFoundError, PermissionError):
        print("Fichier {0} inaccessible.".format(bed_file_path))
        return False
```

> **À faire avant toute PR vers `vidboda/MobiDetails` (`master`)** :
> repartir de `origin/master` (`d38ec39`) pour créer une branche propre **sans** ces deux modifications (ou les annuler explicitement par un revert), puis découper la PR en **trois commits** faciles à relire :
> 1. **Commit 1, le backend SpliceAI2 et les alertes** : `md_resources.yaml`, `md_utilities.py` (sans `0cd3b58` ni `28ad8ee`), `api.py`, `tests/test_md_utilities.py`.
> 2. **Commit 2, les tableaux, les alertes et le Sashimi SVG côté navigateur** : `variant.html`, `base.html`, `md.css`, `md_variant.js` (sans la piste ACGT).
> 3. **Commit 3, la piste de séquence `A C G T` (option B)** : `ajax.py`, l'ajout de `ref`/`alt` dans `plotData`, la partie `A C G T` de `md_variant.js`, `variant.html` et `md.css`, ainsi que `tests/test_spliceai2_seq.py` et `tests/test_spliceai2_acgt_js.js`.

---

## 8. Pour la suite : un serveur pour calculer SpliceAI2 à la volée sur les indels absentes (les 2 modèles Hugging Face)

### 8.1 Ce qui manque aujourd'hui pour les indels absentes du jeu précalculé

D'après la section *Data and code availability* du preprint SpliceAI2 (p. 48), les fichiers TSV distribués (`illumina-ai/SpliceAI2-data`) couvrent la totalité des **quelque 4 milliards de SNV possibles** dans les gènes codants, avec le fichier de couverture `snv/spliceai2_covered.bed.gz`. Pour les indels, en revanche, ils ne contiennent que les **quelque 150 millions d'indels observées dans les populations humaines** dont la prédiction est non nulle (`indel/chr{chr}.filtered.tsv.bgz`).

Aujourd'hui, toute indel absente de ce jeu précalculé d'environ 150 millions d'indels affiche `'Indel not present in SpliceAI2 precomputed non-zero dataset'` (`MobiDetailsApp/api.py:1788-1790`). On évite ainsi d'afficher un faux `0.0`, mais faute de calcul à la volée, l'utilisateur n'a alors ni score ni diagramme Sashimi.

### 8.2 Comment Illumina calcule une prédiction avec son ensemble de deux modèles (`illumina-ai/SpliceAI2`)

Les poids officiels sont publiés sur Hugging Face (`illumina-ai/SpliceAI2`, accès soumis à validation, *gated*, sous licence non commerciale), avec le code d'inférence PyTorch `github.com/Illumina/SpliceAI2`. Je l'ai déjà testé sur un notebook Google Colab avec une carte GPU T4 (16 Go) : ça tourne vite et sans difficulté, parce que les deux réseaux sont très légers.

**Quelques notions d'apprentissage profond utiles pour lire la suite :**

* **Ensemble de deux modèles indépendants :** Illumina fournit deux réseaux de même architecture (`spliceai2_multispecies_13M_01` et `spliceai2_multispecies_13M_02`, `13,22 M` de paramètres chacun, soit `13,15 M` hors couches de normalisation et biais) entraînés indépendamment. En inférence, on moyenne leurs probabilités pour stabiliser la prédiction (technique d'*ensembling*).
* **Codage *one-hot* :** un réseau de neurones ne lit pas directement les lettres `A, C, G, T`. Chaque nucléotide est converti en un petit vecteur binaire contenant un `1` dans le canal de sa base et des `0` ailleurs (ici `4` canaux de bases + `10` canaux indiquant l'espèce, dont `GRCh38`).
* **Précision flottante (`fp32`, `fp16` / `bf16`) :** les poids et calculs intermédiaires peuvent être stockés sur 32 bits (`fp32`, précision standard : `~52,9 Mo` par modèle, `~105,8 Mo` pour l'ensemble) ou sur 16 bits (`fp16` / `bf16`, deux fois moins de mémoire, `~52,9 Mo` au total, conçu surtout pour les GPU récents).

D'après les sections *SpliceAI2 model* et *Variant effect prediction* (Methods p. 20-26 et Extended Data Fig. 1, p. 50), la prédiction d'un variant combine ces deux modèles de 20 blocs `MetaFormer` chacun en cinq étapes :

1. **Préparer les séquences REF et ALT de `196 608 bp` (matrices `14 x 196 608`).** On extrait de GRCh38 deux fenêtres de `196 608 bp` centrées sur le variant, une pour chaque allèle, dans le sens du gène (en complément inverse si le gène est sur le brin `-`). Chaque séquence devient une matrice `14 x 196 608` par codage *one-hot*.
2. **Prédire les sites d'épissage 1D sur les `65 536 bp` centraux (`+/-32 768 bp`).** Chaque modèle (`_01` et `_02`) traite REF et ALT, garde les sorties des 20 blocs `MetaFormer` sur les **65 536 positions centrales**, en fait la moyenne entre blocs, puis applique une sigmoïde. On obtient des probabilités de donneur et d'accepteur (`2 x 65 536` pour REF et autant pour ALT), que l'on moyenne ensuite entre les deux modèles.
3. **Choisir un seul jeu commun de 1 024 sites candidats.** Si l'on choisissait les 1 024 sites séparément pour REF et pour ALT, on obtiendrait deux listes incompatibles dès qu'un variant crée ou détruit un site fort. On retient donc un **jeu unique de 1 024 positions** : celles qui ont la plus forte probabilité 1D, en prenant le maximum entre donneur et accepteur et entre REF et ALT moyennés. Pour les indels, les positions ALT sont ramenées sur les coordonnées de la référence. C'est ce qui replie les bases internes d'une insertion sur `dist == len(ref) - 1` dans `SpliceAI2/spliceai2/model.py`, un comportement que MobiDetails gère déjà avec `is_intra_insertion`.
4. **Calculer et moyenner les matrices de jonctions `1 024 x 1 024` (attention 2D).** Une couche d'attention croisée compare par paires ces 1 024 positions (triangle supérieur strict, orientation `5' -> 3'`) pour prédire la probabilité d'usage de chaque jonction donneur-accepteur en REF et en ALT. Les matrices des deux modèles sont ensuite moyennées.
5. **Extraire les 3 meilleurs effets et écrire une ligne TSV de 84 colonnes.** On calcule les deltas (`ALT - REF`) case par case et on garde les 3 plus forts effets par catégorie (`DG`, `DL`, `AG`, `AL`, `JG`, `JL`). Le preprint en garde jusqu'à 10 en interne, mais n'en publie que 3 dans le TSV. On calcule aussi le score résumé, `summary_score = max(DG, DL, AG, AL)`. D'après les Methods (p. 26), les jonctions 2D ne comptent pas dans ce score résumé, mais elles sont conservées pour l'analyse et la visualisation. Le résultat s'écrit directement au format des **84 colonnes** décrit en [Section 2.1](#21-organisation-des-84-colonnes-index-0-based-083).

Le schéma suivant synthétise le flux d'inférence complet sur une indel à partir de l'ensemble de deux modèles Hugging Face `illumina-ai/SpliceAI2`, en intégrant leur évaluation séquentielle qui ramène le pic mémoire CPU d'environ `5,4 Go` à `~1,4 Go` en `fp32`.

```mermaid
flowchart TD
    subgraph PREP["1. Extraction GRCh38 et codage one-hot NumPy"]
        IN(["Entrée : une indel (chrom, pos, ref, alt, strand) + hg38.2bit"])
        WIN["Extraction de 2 fenêtres de 196 608 bp centrées sur le variant : REF et ALT (revcomp si brin '-')"]
        ENC["Codage one-hot vectorisé (table uint8 256 x 14) -> tenseurs 14 x 196 608 (4 canaux A,C,G,T + 10 canaux espèce GRCh38)"]
    end

    subgraph SEQ_INF["2. Passage séquentiel des 2 modèles indépendants (pic RAM ~5,4 Go -> ~1,4 Go en fp32)"]
        M1["Modèle 1 : spliceai2_multispecies_13M_01 (13,22 M params, ~52,9 Mo fp32) - 20 blocs MetaFormer, AvgPool1d 2^(b//4) (196 608 -> 12 288 bp)"]
        FREE["Libération des activations de _01 avant de lancer _02 (sans gradient checkpointing)"]
        M2["Modèle 2 : spliceai2_multispecies_13M_02 (20 blocs MetaFormer, AvgPool1d 2^(b//4) de 196 608 à 12 288 bp)"]
    end

    subgraph HEADS["3. Prédictions 1D, sélection commune et matrices 2D"]
        CROP["Rognage aux 65 536 bp centraux (+/-32 768 bp), moyenne sur les 20 blocs + sigmoïde -> probabilités 1D (2 x 65 536) moyennées (_01 et _02)"]
        TOP1024["Sélection d'un jeu unique commun de 1 024 sites candidats : max(donneur, accepteur, REF_moy, ALT_moy) ; alignement ALT sur REF (insertions repliées sur dist == len(ref) - 1)"]
        MAT2D["Matrices 2D d'attention 1 024 x 1 024 (triangle supérieur strict) pour REF et ALT, moyennées entre _01 et _02"]
    end

    subgraph OUT["4. Sortie TSV standard MobiDetails"]
        DELTAS["Calcul des deltas (ALT - REF) -> extraction Top-3 (DG, DL, AG, AL, JG, JL) + summary_score = max(1D)"]
        TSV(["Ligne TSV standard de 84 colonnes (compatible directement avec parse_spliceai2_record)"])
    end

    IN --> WIN
    WIN --> ENC
    ENC --> M1
    M1 --> FREE
    FREE --> M2
    M2 --> CROP
    CROP --> TOP1024
    TOP1024 --> MAT2D
    MAT2D --> DELTAS
    DELTAS --> TSV

    classDef prep fill:#f1f5f9,stroke:#475569,color:#0f172a,stroke-width:1.5px
    classDef model fill:#eff6ff,stroke:#2563eb,color:#1e3a8a,stroke-width:1.5px
    classDef mem fill:#fffbeb,stroke:#d97706,color:#78350f,stroke-width:1.5px
    classDef ok fill:#f0fdf4,stroke:#16a34a,color:#14532d,stroke-width:1.5px

    class IN,WIN,ENC prep
    class M1,M2,CROP,TOP1024,MAT2D model
    class FREE mem
    class DELTAS,TSV ok
```

### 8.3 Piste envisagée dans `mobidic/spliceai` (`SpliceAIApp`)

Pour cette prochaine étape de la feuille de route, plutôt que de monter un service séparé ou d'alourdir le Python 3.6.8 de MobiDetails, on pourrait se brancher directement sur `mobidic/spliceai` (`SpliceAIApp`, `urls['spliceai_internal_server']`) :

* **Côté `mobidic/spliceai` :** je pourrais prototyper une route `POST /spliceai2` (`api.add_resource(SpliceAi2, "/spliceai2")`) adossée à Redis **`db=4`** et à un conteneur Apptainer **`spliceai2_mobidetails.sif`** (Python `>= 3.10`, PyTorch CPU ou ONNX Runtime, poids `_01` / `_02` et lecture de `/hidden/hg38.2bit`), soumis sur CPU via `srun` sur SLURM pour renvoyer une ligne TSV standard de **84 colonnes**.
* **Côté MobiDetails :** sur le modèle de *Run SpliceAI 500*, quand une indel affiche `'Indel not present in SpliceAI2 precomputed non-zero dataset'`, un bouton protégé par CSRF appellerait une route `ajax.py` vers `/spliceai2` avec un timeout explicite, puis passerait les 84 colonnes reçues directement dans `parse_spliceai2_record()` et `find_spliceai2_alt_transcripts()`, sans rien réécrire côté règles ni côté SVG (avec possibilité d'archiver aussi les lignes calculées en base ou dans un tabix local).

Le diagramme de séquence ci-dessous illustre le dialogue envisagé entre le navigateur, MobiDetails (Python 3.6.8) et le serveur `mobidic/spliceai` (`SpliceAIApp`) adossé à Redis `db=4`, SLURM et au conteneur Apptainer `spliceai2_mobidetails.sif`.

```mermaid
sequenceDiagram
    participant Nav as Navigateur (variant.html)
    participant MD as MobiDetails (ajax.py, Py 3.6.8)
    participant API as mobidic/spliceai (SpliceAIApp)
    participant Redis as Redis db=4
    participant SLURM as SLURM CPU (srun -N 1 -c 8)
    participant SIF as Apptainer spliceai2_mobidetails.sif

    Note over Nav: Une indel absente du TSV précalculé (utilisateur académique)
    Nav->>MD: Clic sur Run SpliceAI2 (AJAX + X-CSRFToken)
    MD->>API: POST /spliceai2 ({chrom, pos, ref, alt, strand}, timeout explicite)
    API->>Redis: Recherche clé (chrom, pos, ref, alt, strand)

    alt Cache hit (< 5 ms)
        Redis-->>API: Retourne la ligne TSV 84 colonnes en cache
    else Cache miss (calcul CPU à la volée, ~5 à 15 s cible)
        API->>SLURM: Soumet srun -N 1 -c 8 sur nœud CPU
        SLURM->>SIF: apptainer run spliceai2_mobidetails.sif (poids HF _01/_02 + /hidden/hg38.2bit)
        SIF-->>SLURM: Ligne TSV standard de 84 colonnes
        SLURM-->>API: Retourne la ligne TSV 84 colonnes
        API->>Redis: Stocke la ligne TSV 84 colonnes dans Redis db=4
    end

    API-->>MD: Réponse HTTP 200 avec la ligne TSV 84 colonnes
    MD->>MD: parse_spliceai2_record() + find_spliceai2_alt_transcripts() (réutilisation directe)
    MD-->>Nav: JSON outcomes, full6, altTranscripts et plotData
    Note over Nav: Rendu immédiat des tables (spliceai2_outcomes_table, spliceai2_full_table) et du Sashimi SVG (sai2_svg)
```

### 8.4 Piste d'exécution sur CPU : adaptations à tester dans `Illumina/SpliceAI2` et plan de validation

**Pourquoi quelques notions d'exécution ML interviennent ici :** le script publié par Illumina (`score.py` et `model.py`) a été écrit pour des GPU NVIDIA (CUDA) et conserve deux outils d'entraînement qui ralentissent ou bloquent une exécution sur CPU : la précision mixte GPU (`16-mixed`, qui bascule certains calculs en 16 bits sur carte graphique) et le **gradient checkpointing** (un mécanisme d'entraînement qui recalcule certaines couches pour économiser la mémoire GPU lors du calcul des gradients, alors qu'en simple prédiction aucun gradient n'est calculé). Par ailleurs, **ONNX** (*Open Neural Network Exchange*) est un standard ouvert qui permet d'exporter un modèle déjà entraîné hors de PyTorch pour l'exécuter avec **ONNX Runtime**, un moteur léger optimisé pour les CPU qui évite de recharger PyTorch et PyTorch Lightning à chaque appel `srun`.

Comme on n'a pas de GPU dédié en production et qu'on viserait un calcul sur CPU via SLURM, j'ai regardé dans le code source (`SpliceAI2/spliceai2/model.py`, `score.py`, `dataset.py`) si l'approche est réaliste sur le papier :

1. **Un ensemble léger en paramètres.** Avec `C = 256` canaux et `20` blocs `MetaFormer`, chacun des deux modèles compte **`13,22 M` de paramètres** (`13,15 M` hors couches de normalisation et biais), soit **`~52,9 Mo` en `fp32`** (`~26,4 Mo` en `bf16`), donc `~105,8 Mo` au total pour les deux modèles.
2. **Un volume d'opérations réduit par le sous-échantillonnage (`AvgPool1d`).** Au lieu de garder toute la séquence de `196 608 bp` à pleine résolution dans chaque couche, le réseau regroupe les positions par moyennes locales (`AvgPool1d`, `pool = tuple(2 ** (b // 4))`, `SpliceAI2/spliceai2/model.py:79`). La longueur interne tombe ainsi de `196 608 bp` (`b=0..3`) à `98 304` (`b=4..7`), `49 152` (`b=8..11`), `24 576` (`b=12..15`) puis `12 288 bp` (`b=16..19`), ce qui divise par **`2,58x`** (`20 / 7.75`) le coût des blocs. L'attention 2D (`1 024 x 1 024`) reste limitée aux `1 024` meilleurs sites candidats (`~64 GFLOPs` sur 4 passes, soit moins de 1 % des `~6,48 TFLOPs` / `~3,24 TMACs` cumulés pour `REF + ALT x 2 modèles`).

Pour adapter le code officiel d'Illumina dans un premier prototype `spliceai2_mobidetails.sif`, quatre modifications ciblées sont à tester :

1. **Retirer PyTorch Lightning `16-mixed` et `torch.compile`, et comparer PyTorch CPU pur vs ONNX Runtime.** Remplacer `Trainer(precision="16-mixed")` (`SpliceAI2/spliceai2/score.py:34`, spécifique aux GPU CUDA) et `torch.compile` (`score.py:36`) par un chargement direct sur CPU (`map_location="cpu"`, `.eval()`, `torch.inference_mode()`) en `fp32` (ou `bfloat16` si le processeur le supporte), puis comparer avec un export **ONNX Runtime** pour supprimer le temps de chargement de PyTorch/Lightning à chaque appel `srun` et fusionner les couches de normalisation (`BatchNorm1d`).
2. **Désactiver le gradient checkpointing dans `SpliceAI2.forward()`.** Remplacer `x = checkpoint.checkpoint(self._blocks[b], x, use_reentrant=False)` (`SpliceAI2/spliceai2/model.py:112`, utile uniquement pendant l'entraînement) par un appel direct `x = self._blocks[b](x)`.
3. **Évaluer les deux modèles l'un après l'autre pour alléger la mémoire.** Dans `VariantAnnotator.forward()` (`SpliceAI2/spliceai2/model.py:214-215`), `ftrs_ref` et `ftrs_alt` conservent simultanément les `4 x 20` cartes `(256 x 65 536)` (~`5,4 Go` théoriques en `fp32`). Exécuter `_01` puis libérer sa mémoire avant de lancer `_02` (ou accumuler la sortie 1D au fil des blocs) devrait ramener le pic d'activations autour de **`~1,4 Go` en `fp32` (`~700 Mo` en `bf16`)**, ce qu'il faudra mesurer en conditions réelles.
4. **Vectoriser `_one_hot_encode` sur `/hidden/hg38.2bit`.** Remplacer la boucle Python caractère par caractère de `_one_hot_encode` (`SpliceAI2/spliceai2/dataset.py:25`) par une table de correspondance NumPy `uint8` (`256 x 14`) branchée directement sur `twobitreader`.

#### Ce qu'on devra mesurer et valider avant toute mise en service

* **Banc d'essai latence et RAM sur SLURM :** l'ordre de grandeur théorique serait autour de **`~5 à 15 s` par indel** sur un job CPU multi-cœurs (`srun -N 1 -c 8` ou `-c 16`, puis `< 5 ms` via Redis `db=4` en cas de nouvel appel), mais il faudra mesurer les temps réels à froid et la consommation mémoire exacte sur les nœuds du cluster.
* **Concordance des prédictions CPU contre le TSV précalculé d'Illumina :** comme Illumina a généré son jeu officiel en `bfloat16` sur GPU H100 (Methods p. 24 ; `train.py:86`), on devra vérifier que notre exécution sur CPU (`fp32` / `bf16` ou ONNX) donne bien des résultats comparables. Concrètement, on tirera un échantillon d'indels déjà présentes dans `indel/chr*.filtered.tsv.bgz` (couvrant les différentes tranches de score et des insertions/délétions complexes) pour mesurer l'écart absolu sur les scores 1D/2D et la concordance par classes de seuils (`0.10 / 0.25 / 0.50`, par exemple avec un **kappa de Cohen** et une corrélation sur les deltas).
* **Licence académique non commerciale :** les poids `illumina-ai/SpliceAI2` étant soumis à validation pour un usage non commercial, le jeton Hugging Face ne servirait qu'au build de l'image `.sif`, en gardant le filtre `g.user['academic']` côté interface.
