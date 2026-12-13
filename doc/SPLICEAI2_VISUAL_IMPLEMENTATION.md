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
3. [Le backend pas à pas : extraits de code, alertes, limites structurelles et benchmark GEL](#3-le-backend-pas-à-pas--extraits-de-code-alertes-limites-structurelles-et-benchmark-gel)
    * [3.5 Alertes brin opposé et autres `NM_`, création directe 1-clic et variants testés](#35-deux-alertes--un-gène-sur-le-brin-opposé-ou-un-autre-transcrit-nm_-du-même-gène)
    * [3.6 Limites structurelles : TSV précalculé Top-3 face au modèle complet et au décodage de Viterbi (`decode_topk_tx`)](#36-limites-structurelles--tsv-précalculé-top-3-face-au-modèle-complet-et-au-décodage-de-viterbi-decode_topk_tx)
    * [3.7 Validation empirique sur les 17 variants GEL RNA-seq du preprint (17/17 concordants)](#37-validation-empirique-sur-les-17-variants-gel-rna-seq-du-preprint-1717-concordants)
4. [Ce qui est affiché, où, et pourquoi le SVG ne montre que des données réelles](#4-ce-qui-est-affiché-où-et-pourquoi-le-svg-ne-montre-que-des-données-réelles)
5. [Le visualiseur Sashimi SVG, le cercle d'abolition 1D, la piste `A C G T` et les ressources serveur](#5-le-visualiseur-sashimi-svg-le-cercle-dabolition-1d-la-piste-a-c-g-t-et-les-ressources-serveur)
6. [Tests automatisés et vérifications (97/97)](#6-tests-automatisés-et-vérifications-9797)
7. [Deux modifications propres à `mddev`, à ne pas envoyer en production](#7-deux-modifications-propres-à-mddev-à-ne-pas-envoyer-en-production)
8. [Pour la suite : un serveur pour calculer SpliceAI2 à la volée sur les indels absentes (les 2 modèles Hugging Face)](#8-pour-la-suite--un-serveur-pour-calculer-spliceai2-à-la-volée-sur-les-indels-absentes-les-2-modèles-hugging-face)

---

## 1. Vue d'ensemble : ce que la branche apporte et ce qu'elle laisse intact

### 1.1 Ce que la branche apporte

1. **Lecture du TSV précalculé SpliceAI2 en tenant compte du brin.** Le fichier fait 84 colonnes, en GRCh38, avec un jeu pour les SNV et un autre pour les indels. MobiDetails interroge le bon fichier tabix selon le type de variant, puis garde la ligne qui correspond au brin du transcrit affiché. Au passage, si un gène codant chevauchant sur le **brin opposé** reçoit un score fort (`score >= 0.25`), on le note pour pouvoir prévenir l'utilisateur.

2. **Une interprétation calibrée sur l'échelle `u^0.33`, qui ne montre que ce que le TSV contient.** Les jonctions prédites (`JG`/`JL`, la partie 2D du modèle) et les sites prédits (`DG`/`DL`/`AG`/`AL`, la partie 1D) sont replacés sur les bornes d'exons RefSeq du transcrit affiché, lues dans `VariantValidator/genes/{GENE}.json`. L'admission autonome est uniformisée à `>= 0.10`, la hauteur des exons altérés (`altScale`) repose sur une estimation linéaire d'usage `(max(alt, maxGain) / ref)^3` dès `ref >= 0.30`, et la règle 4 remonte aussi tout site 1D dominant non couvert (comme dans un intron géant `> 32.7 kb`). Aucun score n'est inventé ni extrapolé.

3. **Deux niveaux de lecture harmonisés dans l'interface.** Le tableau `#spliceai2_outcomes_table` résume les conséquences prédites sur l'ARNm avec des cellules empilées et colorées ligne par ligne (`jLines` pour les deux jonctions d'un pseudo-exon `ExM->PE` / `PE->ExN`, `sLines` pour les 1 ou 2 sites 1D couplés au format `Δ (TYPE, ±N bp)`, sans jamais afficher les identifiants internes `o1`/`o2`). Il s'affiche dès qu'un impact est prédit et il est repris tel quel dans le rapport PDF de MobiDetails (cellules multi-lignes colorées selon le score dominant de la ligne 1). Pour qui veut les chiffres bruts, le tableau complet `#spliceai2_full_table` (les trois meilleurs résultats de chaque catégorie, soit les 84 colonnes) reste disponible dans le panneau repliable `Toggle full SpliceAI2 results`.

4. **Deux alertes, réglées pour ne pas crier au loup, avec action directe en un clic.**
    * **Gène sur le brin opposé (`#spliceai2_antisense_alert`)** : quand le brin opposé porte un impact `>= 0.25`, l'alerte propose un lien direct vers la fiche MobiDetails de ce variant si elle existe déjà en base (on a ajouté `c.strand` à `otherIds` pour le savoir). Sinon, elle affiche les identifiants `ENSG...` des gènes chevauchants, lus localement dans `protein_coding_genes.tsv` avec un lien Ensembl, ainsi qu'un pseudo-VCF GRCh38 prêt à copier.
    * **Autre transcrit `NM_` du même gène (`#spliceai2_alt_tx_alert`, `|Δ| >= 0.25`)** : l'alerte ne s'affiche que si un autre `NM_` géré par MobiDetails apporte vraiment une information nouvelle (site canonique ou jonction absents du `NM_` affiché, ou exon de géométrie `(c3, c5)` distincte). Si le variant existe déjà sur ce transcrit, un lien direct ouvre sa fiche ; sinon, un bouton bleu `Annotate on NM_...` appelle `POST /spliceai2_create_alt_tx` (protégé par CSRF, VariantValidator `/auth_all`) pour créer et ouvrir la fiche cible en un seul clic, sans repasser par la page du gène.

5. **Le visualiseur interactif `SpliceAI2-visual`, en SVG natif et sans aucune bibliothèque JavaScript supplémentaire.**
    * Il empile les pistes `Mutant (ALT)` (intitulée `Predicted junction usage (0-1)`), `Wild-Type (REF)` et `1D Sites (ALT)`, cette dernière graduée de `0.0` à `1.0`, alimentée uniquement par les scores réels du TSV et dotée d'une règle claire d'affichage du **cercle creux d'abolition** dès qu'un site chute sous `0.03` ou qu'un site fort (`WT >= 0.50`) s'effondre à `ALT <= 0.05` (`>= 99,9 %` de perte linéaire). Les exons canoniques dont la hauteur est réduite portent une infobulle explicative, et le panneau `Show More...` rassemble des repères concrets `u^0.33`, les taux de validation GEL RNA-seq (Fig. 4f) et les limites Top-3 / rétention d'intron. En dessous viennent le modèle de gène RefSeq et, sur demande, une **piste de séquence `A C G T`** (servie par `POST /spliceai2_seq` à partir de `hg38.2bit`).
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
        MDU_PARSE["md_utilities.py : parse_spliceai2_record() (règles 1-4 >= 0.10, jLines/sLines, plotData)"]
        MDU_ALERTS["md_utilities.py : build_spliceai2_antisense_info() & find_spliceai2_alt_transcripts()"]
        AJAX["ajax.py : POST /spliceai2_seq (hg38.2bit) & POST /spliceai2_create_alt_tx (CSRF, VV /auth_all)"]
    end

    subgraph CONTRACT["3. Structures de données Jinja2 / API"]
        EXT["external_data['splicingPredictions'] : uniquement spliceai2Summary (format API inchangé)"]
        INT["internal_data['splicingPredictions'] : spliceai2SummaryColor, spliceai2Top1D, spliceai2Visual, spliceai2Antisense, spliceai2AltTranscripts (+ noMatch.spliceai2)"]
    end

    subgraph FRONT["4. Interface variant.html et moteur client md_variant.js (ES5)"]
        UI_BANNERS["2 bandeaux W3.CSS : #spliceai2_antisense_alert & #spliceai2_alt_tx_alert (bouton 1-clic NM_)"]
        UI_TABLES["3 tables : #splicing_table, #spliceai2_outcomes_table (cellules empilées + PDF), #spliceai2_full_table (84 cols)"]
        UI_SVG["Bloc SVG #sai2_visual_block (#sai2_svg) : ALT, REF, 1D Sites (cercle d'abolition), RefSeq, piste A C G T"]
        JS["md_variant.js : carte u(g), zoom/pan, export SVG, cache 500 bp + REF, annotate_spliceai2_alt_tx()"]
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
    UI_BANNERS <--> JS
    JS -->|"POST X-CSRFToken"| AJAX
    AJAX -->|"JSON {seq} ou {mobidetails_id, url}"| JS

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

* **Aucune nouvelle dépendance.** Côté Python, `requirements.txt` n'a pas bougé : tout repose sur `tabix`, `twobitreader`, `Flask-WTF`, `PyYAML`, `urllib3` et `psycopg2`, déjà présents. Côté navigateur, le code est écrit en JavaScript ES5 strict (ni `let`, ni `const`, ni `=>`, ni backticks) et s'appuie uniquement sur W3.CSS et sur l'instance DataTables 1.11.5 déjà en place.
* **Compatibilité stricte avec Python 3.6.8.** Tous les fichiers `.py` modifiés ou ajoutés pour SpliceAI2 passent `ast.parse(..., feature_version=(3, 6))` : pas d'opérateur `:=`, pas de f-strings dans le code SpliceAI2, pas d'annotations PEP 604/585, et le formatage se fait avec `.format()`.
* **Le format JSON `external_data` est inchangé.** La seule clé SpliceAI2 qui y figure est l'historique `external_data['splicingPredictions']['spliceai2Summary']`, ce qui ne casse aucun client de l'API. Toutes les nouvelles structures sont rangées dans `internal_data['splicingPredictions']` : `spliceai2SummaryColor`, `spliceai2Top1D`, `spliceai2Visual`, `spliceai2Antisense` et `spliceai2AltTranscripts`.
* **Les routes publiques de création et l'ancien `SpliceAI-visual` sont intacts.** Rien n'a été modifié dans `api_variant_g_create`, `api_create_vcf_str`, le bedGraph SpliceAI v1.3, IGV.js ou AbSplice. La création directe d'un autre transcrit `NM_` passe par une route dédiée protégée par CSRF dans `ajax.py` (`POST /spliceai2_create_alt_tx`), sans modifier l'API REST publique.
* **Style et sécurité.** Les nouveaux panneaux d'alerte sont de simples blocs W3.CSS qui laissent l'auto-échappement Jinja2 actif (sans passer par `danger()`, qui utilise `{% autoescape false %}`). Les endpoints `POST /spliceai2_seq` et `POST /spliceai2_create_alt_tx` valident leurs paramètres par expressions régulières strictes (`re.ASCII` + `\Z`) et profitent de la protection CSRF déjà configurée dans l'application.

### 1.3 Fichiers modifiés ou ajoutés par rapport à `origin/master`

Mesure exacte obtenue avec `git diff --numstat origin/master..9b4fa7a -- MobiDetailsApp tests` :

| Fichier | Type | Ce qui change | Diff exact (`--numstat`) |
|---|---|---|---|
| `MobiDetailsApp/sql/md_resources.yaml` | Modifié | Ajout de `urls.ensembl_g`, pour les liens Ensembl Gene de l'alerte sur le brin opposé | `+1 / -0` |
| `MobiDetailsApp/md_utilities.py` | Modifié | Lecture tabix SpliceAI2 selon le brin, cache `protein_coding_genes.tsv`, lecture unique de `{GENE}.json`, décodage des 84 colonnes et règles calibrées (`>= 0.10` autonome, toujours `Cryptic` + `, basal WT usage`/`, basal WT skipping` à `ref >= 0.40`, `altScale = (max(alt, maxGain)/ref)^3` dès `ref >= 0.30`, liaison 1D `DL`/`AL` causale sur saut d'exon, règle 4 sur `top_1d` non couvert et intron géant `> 32.7 kb`, cellules empilées `jLines`/`sLines` avec `_sai2_bp_offset`, filtre anti-écho, plafond `300 / 1 000 bp`, `local_exons`/`coreRegion`, autres `NM_`). Contient aussi les 2 contournements `mddev` à retirer avant production | `+2239 / -6` |
| `MobiDetailsApp/api.py` | Modifié | Remplissage de `internal_data`, ajout de `c.strand` dans `otherIds`, correction du test `mapped_canonical`, sélection de `canonical`/`variant_creation` dans `result_all_genes`, et bloc `# SpliceAI2` dans `variant()` (inchangé depuis `fc1c422`, `external_data` intact) | `+111 / -31` |
| `MobiDetailsApp/ajax.py` | Modifié | Deux endpoints AJAX protégés par CSRF : `POST /spliceai2_seq` (`<= 600 bp` depuis `hg38.2bit` via `twobitreader`) et `POST /spliceai2_create_alt_tx` (création directe en un clic d'un autre transcrit `NM_` via DB short-circuit, VariantValidator `/auth_all` et `create_var_vv(..., caller='cli')`) | `+336 / -1` |
| `MobiDetailsApp/templates/md/variant.html` | Modifié | Alertes brin opposé et autres `NM_` (bouton bleu `Annotate on {{ alt.refseq }}`), ligne `#splicing_table`, tableau `#spliceai2_outcomes_table` (`31%/23%/16%/30%`, cellules empilées `.sai2-cell-line`), `#spliceai2_full_table` (`cube-root score in [0-1]`), panneau `Show More...` enrichi (exemples `u^0.33`, GEL Fig. 4f, cercle d'abolition 1D, limites Top-3/IR), conteneur `#sai2_visual_block`, cache-buster `?20261213c` | `+191 / -18` |
| `MobiDetailsApp/templates/base.html` | Modifié | Cache-buster `?20261211` sur `md.css` | `+1 / -1` |
| `MobiDetailsApp/static/javascript/md_variant.js` | Modifié | Export PDF multi-lignes de `#spliceai2_outcomes_table` (`convert_dt`), moteur Sashimi SVG (`Predicted junction usage (0-1)`, carte `u(g)`, infobulles d'exons réduits, règle A du cercle creux d'abolition 1D, `resolve_corner_anchor`, `<clipPath>`, zoom/pan, export SVG, piste `A C G T` par blocs de `500 bp` + vérification `REF`) et helper DOM ES5 `annotate_spliceai2_alt_tx()` | `+2143 / -10` |
| `MobiDetailsApp/static/styles/md.css` | Modifié | Styles W3.CSS pour `#sai2_toolbar`, `#sai2_plot_wrap`, `#sai2_hover_tip`, `.sai2-dragging`, `#spliceai2_outcomes_table`, `.sai2-cell-line` et `.sai2-seq-base` | `+149 / -0` |
| `tests/test_md_utilities.py` | Modifié | 14 tests Python purs pour SpliceAI2 (brin `-`, pseudo-exon, `MET` exon 14 réel, cadrage `coreRegion`, `MUTYH`/`TOE1`, ouverture unique JSON, autres `NM_`, série non-régression, plafond `300/1 000 bp`, calibration scientifique `u^0.33`, règle 4 `top_1d` non couvert, cellules `jLines`/`sLines`, cas réels `MUTYH`/`TOE1` et `MET` exons 13/14/10) + 11 tests tabix existants | `+2117 / -0` |
| `tests/test_spliceai2_seq.py` | **Nouveau** | 22 tests pytest isolés pour `POST /spliceai2_seq` (CSRF, validation regex, 0-based `twobitreader`, HTTP 400/404/405/503, `plotData.ref/alt`) | `+445 / -0` |
| `tests/test_spliceai2_alt_tx.py` | **Nouveau** | 45 tests pytest isolés pour `POST /spliceai2_create_alt_tx` (CSRF, maintenance 503, regex `re.ASCII`, DB short-circuit, VV `/auth_all` HTTP `>= 400` / non-dict / version exacte, contexte utilisateur sans mutation de `g.user`, garde `id > 0`, rollback + `close_db()`, parité d'URL avec le JS) | `+1088 / -0` |
| `tests/test_spliceai2_acgt_js.js` | **Nouveau** | 16 tests Node.js (`vm.runInNewContext`) + contrôle ES5 : piste `A C G T`, cadrages, `resolve_corner_anchor`, en-tête `Predicted junction usage (0-1)`, `convert_dt` multi-lignes, `annotate_spliceai2_alt_tx` (sécurité DOM/XSS/allowlist) et règle A du cercle creux d'abolition 1D | `+1537 / -0` |

> **Total `git diff --numstat origin/master..9b4fa7a -- MobiDetailsApp tests`** : les **12 fichiers d'application et de tests** ci-dessus totalisent **`+10 358 / -67`** (`+5 171 / -67` sur les 8 fichiers applicatifs et `+5 187 / -0` sur les 4 suites de tests, soit **97 tests automatisés dédiés**). Le dossier `doc/` rassemble ce guide illustré (`doc/SPLICEAI2_VISUAL_IMPLEMENTATION.md`), la présentation HTML interactive (`doc/spliceai2_presentation_david.html`) et les 18 illustrations de `doc/img/spliceai2/`.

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

Les trois seuils configurés sont `spliceai2_min = 0.1`, `spliceai2_mid = 0.25` et `spliceai2_max = 0.5`. Ils ne sortent pas de nulle part : ils reprennent les paliers que le preprint SpliceAI2 utilise dans ses Figures 3 et 4, à partir de la sélection purificatrice dans les grandes cohortes, de la protéomique plasmatique de l'UK Biobank et des maladies rares de Genomics England. Le détail (y compris les taux de validation RNA-seq de la Figure 4f) est donné à la fin de la [Section 3.4](#34-traduire-les-prédictions-en-conséquences-dépissage-parse_spliceai2_record-md_utilitiespy3766-5118).

La fonction `get_splice_predictor_color('spliceai2', val)` utilise des inégalités strictes : au-dessus de `0.5` le score est rouge (`#FF0000`), au-dessus de `0.25` orange (`#FF6020`), au-dessus de `0.1` jaune (`#FFA020`), et vert (`#00A020`) pour tout ce qui reste à `0.1` ou moins.

### 2.2 Exemple réel décodé : `NM_000245.4(MET):c.3028+1G>A`

Cet exemple est une vraie ligne du fichier tabix GRCh38, reprise telle quelle dans le test unitaire `tests/test_md_utilities.py:1819-1878`. Il montre bien comment une seule mutation, qui détruit le site donneur canonique de l'exon 14 de *MET*, produit à la fois un saut d'exon et deux sites donneurs cryptiques qui entrent en compétition.

* **Le variant** : `chr7:116771990 G>A`, brin `+`, score résumé `0.9` (colonne `83`).
* **Les exons RefSeq voisins sur `NM_000245.4`** :
    * **Exon 13** : `116771500..116771654`. Son site donneur, au sens de STAR, est `c5 = 116771655`, à `-335 bp` du variant.
    * **Exon 14** : `116771849..116771989`, soit `141 bp`. Son accepteur est `c3 = 116771848` (`-142 bp`) et son donneur `c5 = 116771990` (`0 bp`), c'est-à-dire exactement la base mutée.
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

| ID interne | Signal lu dans le TSV | Coordonnées `gPos = pos + dist` | Conséquence (`feat`) | Delta 2D (`jLines`) | Site(s) 1D associé(s) (`sLines`) | Effet sur l'ARNm et sur le cadre de lecture |
|---|---|---|---|---|---|---|
| `o1` | `JG[1]` + `DL[1]`/`AL[1]` | `116771655` (Ex13 `c5`) -> `116774880` (Ex15 `c3`) | `Exon 14 skipping:` | `+0.56 (from 0.08 to 0.64)` | `-0.90 (DL, 0 bp)` / `-0.12 (AL, -142 bp)` | `-141 bp deletion of Exon 14` (**`multiple of 3 bp, frame-preserving length`**) ; les pertes 1D causales de l'exon sauté sont reliées en `sLines` |
| `o2` | `JG[2]` + `DG[1]` | `116771911` (Ex14 `-79`) -> `116774880` (Ex15 `c3`) | `Cryptic 5'ss (Exon 14, -79 bp):` | `+0.42 (from 0.07 to 0.48)` | `+0.40 (DG, -79 bp)` | `-79 bp exon truncation at Exon 14 5'ss` (**`not a multiple of 3 bp, frameshift if coding`**) |
| `o3` | `JG[3]` + `DG[2]` | `116772119` (Ex14 `+129`) -> `116774880` (Ex15 `c3`) | `Cryptic 5'ss (Exon 14, +129 bp):` | `+0.27 (from 0.02 to 0.28)` | `+0.25 (DG, +129 bp)` | `+129 bp exon extension at Exon 14 5'ss` (**`multiple of 3 bp, frame-preserving length; check PTC`**) |
| `l1` | `JL[1]` + `DL[1]` | `116771990` (Ex14 `c5`) -> `116774880` (Ex15 `c3`) | `Canonical loss (Exon 14->Exon 15):` | `-0.87 (from 0.87 to 0.00)` | `-0.90 (DL, 0 bp)` | Perte complète : comme `alt < 0.02`, la jonction devient un arc fantôme (`lostGhost: True`) dans `altJxns` |
| `l2` | `JL[2]` + `AL[1]` | `116771655` (Ex13 `c5`) -> `116771848` (Ex14 `c3`) | `Canonical loss (Exon 13->Exon 14):` | `-0.20 (from 0.87 to 0.67)` | `-0.12 (AL, -142 bp)` | Sert à calculer la hauteur linéaire estimée de l'exon 14, `altScale = round((0.67 / 0.87) ** 3, 3) = 0.457` (`ref >= 0.30`). Les exons 13 et 15 restent à `1.0` |

Les identifiants `o1..o3`, `l1..l2` ne servent qu'au filtrage interne du SVG et n'apparaissent jamais dans le texte affiché à l'écran. Deux libellés complètent l'affichage :

* `top1DTag`, montré dans `#splicing_table`, vaut ici `'DL, +0'`.
* `optLabel`, qui alimente le menu `Display:`, donne par exemple `Exon 14 skipping (-141 bp, in-frame)`.

![Vue produit complète de MobiDetails pour NM_000245.4(MET):c.3028+1G>A](img/spliceai2/ui_met_ex14_full_product.png)

*Figure 2.2 - Rendu complet de l'interface MobiDetails pour `NM_000245.4(MET):c.3028+1G>A` : en haut, la ligne SpliceAI2 insérée dans `#splicing_table` (`0.90 (DL, +0)`) ; au centre, les 4 colonnes harmonisées de `#spliceai2_outcomes_table` (`31% / 23% / 16% / 30%`, dont les deux sites 1D causaux empilés `-0.90 (DL, 0 bp)` et `-0.12 (AL, -142 bp)` sur le saut d'exon 14) suivies du bouton `Toggle full SpliceAI2 results` ; en bas, `#sai2_visual_block` avec l'intitulé `Predicted junction usage (0-1)`, la hauteur réduite `altScale = 0.457` de l'exon 14 et la ligne de lecture `#sai2_readout_line`.*

---

## 3. Le backend pas à pas : extraits de code, alertes, limites structurelles et benchmark GEL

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
| `0.016` (1,6 %) | `0.25` | `0.25` |
| `0.064` (6,4 %) | `0.40` | `0.40` |
| `0.125` (12,5 %) | `0.50` | `0.50` |
| `0.66` (66 %) | `0.87` | `0.87` |

En sens inverse, cela aide à se représenter les seuils : un score de `0.10` correspond à environ 0,1 % de l'usage maximal du gène, `0.25` à environ 1,6 %, `0.40` à environ 6,4 % et `0.50` à environ 12,5 %. Le gain est mesurable. Les études d'ablation du preprint (Extended Data Fig. 2, p. 52, modèle humain évalué sur le benchmark GTEx GT/AG, avec `n_cryptic = 4 545` contre `n_null = 573 967`) montrent qu'avec la racine cubique (`Cbrt`), l'auPRC sur les variants **introniques profonds (à `>= 500 bp` des exons)** passe de **`0.56`** sans transformation (`None`) à **`0.64`** (`0.68` pour l'ensemble SpliceAI2 contre `0.52` pour SpliceAI v1.3), et l'auPRC globale de `0.66` à `0.74` (`0.77` pour l'ensemble). Le texte principal du preprint (p. 4-5) insiste d'ailleurs sur ce point.

*Pourquoi MobiDetails n'élève pas les scores au cube pour les convertir en pourcentage de lectures.* Il y a deux raisons. La première est que `u` mesure une abondance relative, tous tissus confondus, rapportée au site le plus utilisé du gène. Ce n'est ni un PSI ni un pourcentage de lectures dans un tissu donné. Afficher `0.50` sous la forme « 12,5 % » ferait croire à l'utilisateur qu'il lit un taux de lectures RNA-seq, ce qui serait trompeur. La seconde est que les seuils de SpliceAI2 (`0.10`, `0.25`, `0.50`) et les deltas (`delta = alt - ref`) sont tous définis sur l'échelle en racine cubique. En affichant `from 0.08 to 0.64`, les deux nombres se soustraient directement pour donner le delta, et ils se lisent avec le même code couleur.

![Échelle racine cubique SpliceAI2 et correspondance usage relatif vers score](img/spliceai2/plate_cuberoot.svg)

*Figure 3.2 - Effet de la transformation en racine cubique (`score ≈ u^(1/3)`) sur la lisibilité des sites alternatifs ou cryptiques faibles, et lecture directe `from WT to MT` appliquée aux jonctions réelles de `NM_000245.4(MET):c.3028+1G>A`.*

```python
# MobiDetailsApp/md_utilities.py:3543-3624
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
# MobiDetailsApp/md_utilities.py:3798-3820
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
    * **Raccourcissement (`shift < 0`)** : jamais plafonné, car `in_bounds` empêche déjà de sortir de l'exon. Le 4e cas de `test_parse_spliceai2_record_rules_p0_p1_audit` ([Section 6](#6-tests-automatisés-et-vérifications-9797)) le vérifie avec une troncature de `-1251 bp` sur un exon de `1300 bp`.
    * **Allongement (`shift > 0`)** : **`300 bp` par défaut**. Au-delà de `300 bp`, une jonction vers un site intronique est en général un pseudo-exon ou un site distant plutôt qu'un glissement de borne. Toutefois, quand un variant détruit directement le site canonique d'un exon, l'épissage peut recruter un site cryptique plus loin dans l'intron et allonger l'exon au-delà de `300 bp` (comme sur *MET* `7-116672577-G-A`, situé sur la dernière base de l'Exon 1). `_get_spliceai2_abolished_anchors` (`md_utilities.py:3689-3728`) repère alors les sites d'épissage canoniques `('c5'/'c3', g_coord)` abolis et autorise l'allongement jusqu'à **`1 000 bp`** (cohérent avec la limite haute d'un exon cryptique en règle 1) **uniquement sur la borne de cet exon**, selon deux critères :
        1. **perte 1D directe** (`DL` sur `c5` ou `AL` sur `c3`) avec `delta >= 0.10`, ou
        2. **repli si la perte 1D est absente du Top-3 (`not in lost_1d`)** : une perte 2D canonique adjacente `JL` (`delta >= 0.10`) et un variant situé dans ou à moins de `300 bp` de cet exon (`exon['start'] - 300 <= var_end and var_start <= exon['end'] + 300`), ce qui évite de débloquer l'exon voisin à 20 kb ou sur un variant intronique profond.
    * `abolished_anchors` est calculé au début de `parse_spliceai2_record` et transmis uniquement au pré-filtrage des échos, à la règle 2, à `has_coupled_gain` en règle 3, à la règle 4 ainsi qu'à `find_spliceai2_alt_transcripts`. Il reste volontairement absent de la règle 1 et de la détection des pertes canoniques en règle 3, qui exigent `shift == 0`.

![Sites d'épissage canoniques STAR c3/c5 sur brins plus et moins et plafond d'extension 300 bp / 1 000 bp](img/spliceai2/plate_star_extension.svg)

*Figure 3.3 - Convention des sites d'épissage canoniques introniques STAR (`c3` et `c5`, décalés d'une base hors de l'exon sur les brins `+` et `-`) et mécanisme du plafond conditionnel d'extension d'exon (`300 bp` par défaut, relevé à `1 000 bp` uniquement sur un site canonique aboli).*

```python
# MobiDetailsApp/md_utilities.py:3627-3686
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
# MobiDetailsApp/md_utilities.py:3689-3728
def _get_spliceai2_abolished_anchors(tx_exons, active_1d, jxn_losses, var_start, var_end):
    # collect canonical exon boundaries ('c5'/'c3', g_coord) abolished by 1D loss or nearby canonical 2D loss
    lost_1d = set()
    for site in active_1d:
        if site['sign'] < 0 and site['delta'] >= 0.10:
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
        if jl['delta'] >= 0.10:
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

La fonction retire donc d'abord le préfixe et le suffixe communs à `ref_seq` et `alt_seq`, puis calcule la correction à apporter à `mrna_bp` ou à `shift_bp`. Par exemple, une extension de `+4 bp` qui contient une délétion de `1 bp` donne un gain net de `+3 bp`, un multiple de 3 (vérifié dans `tests/test_md_utilities.py:1750`). Pour une insertion pure, une fois la base de référence commune retirée, la borne gauche du segment est incluse (`seg_lo <= mut_start <= seg_hi`). Une insertion placée exactement au début d'un pseudo-exon ou d'une extension (`pe_start` ou `ext_start`) est ainsi bien comptée dans le segment, comme le confirme `_vcf_indel_seg_adj(100, 'G', 'GTT', 101, 120) == 2`.

```python
# MobiDetailsApp/md_utilities.py:3731-3763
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

### 3.4 Traduire les prédictions en conséquences d'épissage (`parse_spliceai2_record`, `md_utilities.py:3766-5118`)

Le TSV ne décrit pas des transcrits complets. Il donne des sites d'épissage isolés (1D) et des paires donneur-accepteur isolées (2D). Le rôle de `parse_spliceai2_record` est de reconstruire, à partir de ces paires et des exons RefSeq du transcrit affiché, des événements biologiques directement lisibles : un saut d'exon, un exon allongé ou raccourci, l'inclusion d'un pseudo-exon, la perte d'une jonction canonique ou un site 1D isolé dans un intron géant.

> **Point de discussion et de validation avant mise en production :** les règles ci-dessous (admission uniforme à `>= 0.10`, qualification `Cryptic` + usage basal sauvage à `ref >= 0.40`, liaison 1D causale sur saut d'exon, filtre des échos hors RefSeq, plafond d'allongement `300 bp` / `1 000 bp`, règle 4 sur `top_1d` non couvert) ont été calibrées sur l'échelle en racine cubique `u^0.33` du preprint et confrontées empiriquement aux **17 variants GEL validés par RNA-seq sanguin** du preprint (`17/17` concordants, voir [Section 3.7](#37-validation-empirique-sur-les-17-variants-gel-rna-seq-du-preprint-1717-concordants)). Elles restent bien sûr ouvertes à discussion pour confrontation sur des données RNA-seq locales (CHU de Montpellier / réseau Mobidic).

La fonction procède dans cet ordre : contrôles préalables, règle 1 (pseudo-exons), pré-passe et filtre anti-écho, règle 2 (autres `JG >= 0.10`), règle 3 (pertes `JL >= 0.10`), calcul de `altScale`, règle 4 (site 1D dominant non couvert `>= 0.10`), puis assemblage de `plotData`. Le schéma ci-dessous résume cet enchaînement exact.

```mermaid
flowchart TD
    subgraph PREP["0. Décodage, contrôle hors transcrit et sites d'épissage canoniques abolis"]
        DEC["Décodage 84 colonnes : _decode_spliceai2_blocks() (active_1d, jxn_gains, jxn_losses, top_1d) + exons RefSeq (c3, c5)"]
        OOB_Q{"Contrôle 0 : var_outside_tx ?"}
        OOB_OUT["Résultat unique id = 'oob' (Outside transcript bounds) avec jLines/sLines - les règles 1-4 ne sont pas appliquées"]
        ABOL["_get_spliceai2_abolished_anchors() : perte 1D sur c5/c3 ou perte 2D canonique si variant <= 300 bp -> plafond 300 bp ou 1 000 bp"]
    end

    subgraph R1["Règle 1 : Pseudo-exon (couplage de 2 JG)"]
        R1_STEP["Coupler 2 JG entre exons voisins i et i+1 : 15..1000 bp, flancs >= 20 bp, dans l'intron, min >= 0.05, max >= 0.10, hors intra-insertion"]
        R1_RES["Produit 'Cryptic exon' (PE) avec jLines 2 lignes (ExM->PE / PE->ExN, strongest-first) et sLines ; alimente used_gain_idx, covered_1d_sites et pe_*"]
    end

    subgraph ECHO["Pré-passe et filtre des échos (4 conditions simultanées)"]
        PRE["Pré-passe indépendante de l'ordre : collecte covered_nm_donors et covered_nm_acceptors (Règle 1 + JG >= 0.10 ayant 2 extrémités sur le NM_ affiché)"]
        LOCK_DEF["Évaluation des 4 conditions sur chaque JG restant : (1) 1 bout inconnu u_pos hors pe_* ; (2) bout connu dans covered_nm_* ; (3) aucun gain 1D >= 0.05 en u_pos ; (4) preuve WT (JL ref >= 0.05 ou perte 1D ref >= 0.20)"]
        LOCK{"4 conditions réunies ?"}
        DROP_ECHO["Écho hors RefSeq écarté de outcomes/SVG (conservé dans full6) - protège vrai gain 1D >= 0.05 et intron géant > 32.7 kb"]
    end

    subgraph R2["Règle 2 : Classement des JG restants (seuil uniforme >= 0.10) - premier cas vérifié"]
        R2_HUB["Classement prioritaire de chaque JG >= 0.10 (+ match_1d_site >= 0.05 par extrémité -> sLines <= 2 lignes)"]
        R2_C["2c - Cas structuraux : Out-of-bounds / Boundary-crossing -> Intra-insertion ('at/within inserted sequence') -> De novo intron -> Canonical reinforcement (+ hidden_loss >= 0.10) -> Exitron"]
        R2_A["2a - Saut d'exon (acceptor_idx > donor_idx + 1) : Exon(s) skipping + liaison DL/AL causaux (skip_targets / loss_site_oids) + ', basal WT skipping' si ref >= 0.40"]
        R2_B["2b - Décalage de borne : toujours Cryptic (+ ', basal WT usage' si ref >= 0.40), exts/truncs, compensation 0 bp, Dual cryptic, phase (+ '; check PTC')"]
        R2_D["2d - 1 ou 0 site canonique annoté : Novel 3'ss/5'ss from/to Cryptic exon (bord pe_*), Novel 3'ss/5'ss from/to Exon X, ou Junction gain (dDist->aDist)"]
    end

    subgraph R3["Règle 3 : Jonctions perdues JL (seuil uniforme >= 0.10)"]
        R3_TIERS["Paliers JL : canonique voisine >= 0.10 ; annotée non voisine ou non annotée hors is_echo_loss (k=0 >= 0.10 ou >= 0.25)"]
        R3_DIAG["Perte canonique : diagnostic has_coupled_gain (Top-3 JG >= 0.10 ciblé) dans in_sai2_win (+/-32 768 bp) ; arcs #64748b ou lostGhost (#94a3b8 si alt < 0.02)"]
    end

    subgraph R4_FIN["Règle 4 (repli 1D non couvert) et finalisation SVG"]
        R4_Q{"top_1d >= 0.10 et (outcomes vide ou hors covered_1d_sites) ?"}
        R4_OUT["Règle 4 : 1D Donor/Acceptor gain/loss + diagnostic partenaire > 32.7 kb (ex. LRBA), tri selon max_2d_delta et liaison sign-isolated rule4_1d_bind"]
        FIN["Finalisation plotData : altScale = (max(alt, maxGain)/ref)^3 si ref >= 0.30 (0.25..1.0), exts/truncs fusionnés ('o1,o2'), local_exons continu, coreRegion et autoRegion"]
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

#### Avant les règles : contrôles préalables, harmonisation `jLines`/`sLines` et outils communs (`md_utilities.py:3766-3965`)

**Ligne incomplète ou JSON absent.** Une ligne de moins de 84 colonnes est rejetée (`None`). Si le fichier `{GENE}.json` est introuvable (`vv_tx_info is None`), le parseur ne plante pas : il se contente des coordonnées génomiques brutes et de la vue 1D.

**Cas 1 : le variant tombe hors du transcrit affiché (Guard 0).** SpliceAI2 prédit sur tout le locus du gène, sans savoir quelle isoforme RefSeq l'utilisateur a choisie dans MobiDetails. Il arrive donc qu'un variant ait un score non nul tout en étant entièrement en dehors de `[tx_start, tx_end]` pour le transcrit affiché (`var_outside_tx`). Projeter ses jonctions sur ce transcrit inventerait de faux sauts d'exons. Dans ce cas (`is_oob_guard`), le parseur produit un seul résultat, d'identifiant `oob`, renseigné avec les listes structurées `jLines` et `sLines` (et `_sai2_bp_offset`), et laisse l'alerte sur les autres `NM_` indiquer le transcrit pertinent.

**Cas 2 : un gain prédit au niveau ou à l'intérieur d'une insertion.** Dans `SpliceAI2/model.py`, les bases insérées n'ont pas de coordonnée de référence propre. Elles sont toutes ramenées sur la base d'ancrage, avec `dist == len(ref) - 1` et `ref == 0.0`. Comme le TSV ne fournit pas la séquence ALT base par base, on ne peut savoir ni quelle base insérée porte le site, ni de combien le cadre est décalé. Ces gains sont donc annoncés comme `Intra-insertion junction gain:`, avec la mention précise `at/within inserted sequence (exact bp and frame unresolved in TSV)` (et `(at/within insertion; exact bp unresolved in TSV)` en règle 4).

**Associer et empiler les sites 1D (`match_1d_site` et `_sai2_bp_offset`, `md_utilities.py:3520-3524, 3850-3887`).** Pour qu'un site 1D soit rattaché à une jonction, il faut qu'il tombe exactement sur l'une de ses extrémités (`0 bp` d'écart), qu'il soit du bon type (donneur ou accepteur), qu'il ait le même signe, et que son delta atteigne au moins `0.05` (ce seuil de couplage reste volontairement à `0.05` pour ne pas perdre les effets secondaires réels tout en filtrant les micro-fluctuations à `-0.02`). La fonction retient le meilleur site **pour chaque extrémité** (`best_by_target`), trie les sites retenus du plus fort au plus faible (`(-delta, k, abs(dist), short, dist)`), plafonne l'affichage à **2 lignes au plus** (`[:2]`, ce qui évite d'allonger démesurément une ligne lors d'un saut de 3 ou 4 exons), et formate chaque distance relative via `_sai2_bp_offset(val)` (`0 bp`, `+N bp`, `-N bp`, sans modifier `_sai2_signed_int` utilisé dans `top1DTag` et `full6`). Elle renvoie désormais un quadruplet `(best_site['sTxt'], site_color, site_sub, site_lines)` où chaque entrée de `sLines` possède sa propre couleur `get_splice_predictor_color('spliceai2', site['delta'])` et son libellé harmonisé `(TYPE, ±N bp)`, par exemple `+0.27 (DG, -4 bp)` sur la première ligne et `+0.10 (AG, -101 bp)` sur la seconde (ou `-0.90 (DL, 0 bp)` et `-0.12 (AL, -142 bp)` sur le saut d'exon 14 de *MET*). Les champs scalaires (`sDelta`, `sColor`, `sSub`) sont conservés en parallèle pour la rétrocompatibilité et le bandeau de lecture.

**Fusionner les boîtes d'extension ou de troncature en double (`add_exon_ext`, `add_exon_trunc`, `md_utilities.py:3889-3917`).** Quand deux conséquences partagent exactement la même zone d'exon allongée ou raccourcie, on n'en garde qu'une. Elle prend le score le plus élevé et ses identifiants internes sont réunis dans `oid` séparés par une virgule (`'o1,o2'`). La liste interne `oids` n'est pas envoyée au navigateur, et côté JavaScript `resolve_corner_anchor` découpe `oid` avec `split(',')`.

```python
# MobiDetailsApp/md_utilities.py:3520-3524 et 3850-3887 (_sai2_bp_offset et match_1d_site harmonisé)
def _sai2_bp_offset(val):
    if val > 0:
        return '+{0} bp'.format(val)
    return '{0} bp'.format(val)
...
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
            return '-', None, '', []
        matched = sorted(
            best_by_target.values(),
            key=lambda s: (-s['delta'], s['k'], abs(s['dist']), s['short'], s['dist'])
        )[:2]
        site_lines = []
        for site in matched:
            site_lines.append({
                'delta': site['sTxt'],
                'color': get_splice_predictor_color('spliceai2', site['delta']),
                'sub': '({0}, {1})'.format(site['short'], _sai2_bp_offset(site['dist']))
            })
        best_site = matched[0]
        site_color = site_lines[0]['color']
        if len(matched) == 1:
            site_sub = site_lines[0]['sub']
        else:
            sec = matched[1]
            site_sub = '({0}, {1}; {2} {3}, {4})'.format(
                best_site['short'], _sai2_bp_offset(best_site['dist']),
                sec['short'], sec['sTxt'], _sai2_bp_offset(sec['dist'])
            )
        return best_site['sTxt'], site_color, site_sub, site_lines
```

#### Règle 1 : reconstituer un pseudo-exon et empiler ses deux jonctions (`md_utilities.py:3972-4068`)

**Pourquoi apparier deux `JG`.** L'inclusion d'un pseudo-exon dans un intron se traduit par **deux nouvelles jonctions** entre deux exons voisins `i` et `i+1` : la jonction amont (`Ex{i}->PE`, du donneur de l'exon `i` vers l'accepteur intronique) et la jonction aval (`PE->Ex{i+1}`, du donneur intronique vers l'accepteur de l'exon `i+1`). En les réunissant, on reconstitue `Cryptic exon (Exon i-Exon i+1):`, on calcule la longueur exacte ajoutée à l'ARNm (`mrna_bp = ref_span + _vcf_indel_seg_adj(...)`), on en déduit l'effet sur le cadre (`get_phase_tag`) et on dessine la boîte `PE` dans le Sashimi.

**Critères biologiques et seuil asymétrique maintenu.** La longueur de référence reste bornée à `15..1 000 bp`, chaque intron flanquant doit mesurer au moins `20 bp` (`flank_ok`), et le seuil de couplage reste volontairement asymétrique : **`min(delta) >= 0.05` et `max(delta) >= 0.10`**. Un variant intronique profond active en effet souvent fortement une extrémité du pseudo-exon (`>= 0.10`) pendant que l'autre extrémité, déjà présente à bas bruit, ne progresse que de `0.05` à `0.09` (par exemple `Ex1->PE +0.10` sur `MET:c.-15+3300A>G`).

**Cellule `2D Junction Δ` harmonisée sur 2 lignes (`jLines`, commit `cb6f209`).** Au lieu de condenser les deux jonctions sur une ligne unique `(+0.09 / +0.22)` sans valeurs WT/MT, la règle 1 construit `pe_j_lines` avec les numéros d'exons réels du gène (`Ex{donor_num}->PE` et `PE->Ex{acceptor_num}`), triés **du delta le plus fort au plus faible** (`(-item[1]['delta'], item[1]['k'], item[0])`). Chaque ligne dispose de sa propre couleur et affiche son passage complet `(from WT to MT, ExM->PE)` :

* ligne 1 (plus fort delta, qui pilote aussi la coloration de la cellule lors de l'export PDF `convert_dt`) : `+0.22 (from 0.00 to 0.22, PE->Ex2)` (orange) ;
* ligne 2 : `+0.10 (from 0.09 to 0.19, Ex1->PE)` (vert).

Aucun identifiant interne (`o1`, `o2`) n'apparaît dans le texte. Les quatre sites couplés (`j_up['dPos']`, `j_up['aPos']`, `j_dn['dPos']`, `j_dn['aPos']`) sont enregistrés dans `covered_1d_sites` afin que la règle 4 ne duplique pas un site déjà expliqué par le pseudo-exon.

```python
# MobiDetailsApp/md_utilities.py:4010-4056 (Règle 1 : jLines 2 lignes généralisées + sLines + covered_1d_sites)
                        arc_color = '#c53030' if out_counter == 1 else '#0f766e'
                        donor_num = tx_exons[donor_idx]['num']
                        acceptor_num = tx_exons[acceptor_idx]['num']
                        pe_legs = [
                            (0, j_up, 'Ex{0}->PE'.format(donor_num)),
                            (1, j_dn, 'PE->Ex{0}'.format(acceptor_num))
                        ]
                        pe_legs.sort(key=lambda item: (-item[1]['delta'], item[1]['k'], item[0]))
                        pe_j_lines = []
                        for _, leg_jx, leg_lbl in pe_legs:
                            pe_j_lines.append({
                                'delta': leg_jx['sTxt'],
                                'color': get_splice_predictor_color('spliceai2', leg_jx['delta']),
                                'sub': '(from {0:.2f} to {1:.2f}, {2})'.format(
                                    leg_jx['ref'], leg_jx['alt'], leg_lbl
                                )
                            })
                        pe_j_sub = '({0} {1} from {2:.2f} to {3:.2f}; {4} {5} from {6:.2f} to {7:.2f})'.format(
                            pe_legs[0][2], pe_legs[0][1]['sTxt'], pe_legs[0][1]['ref'], pe_legs[0][1]['alt'],
                            pe_legs[1][2], pe_legs[1][1]['sTxt'], pe_legs[1][1]['ref'], pe_legs[1][1]['alt']
                        )
                        site_delta, site_color, site_sub, site_lines = match_1d_site(
                            [(j_up['aPos'], 'acc'), (j_dn['dPos'], 'don')], 1
                        )
                        covered_1d_sites.add(('don', j_up['dPos'], 1))
                        covered_1d_sites.add(('acc', j_up['aPos'], 1))
                        covered_1d_sites.add(('don', j_dn['dPos'], 1))
                        covered_1d_sites.add(('acc', j_dn['aPos'], 1))
                        outcomes.append({
                            'id': outcome_id,
                            'feat': 'Cryptic exon (Exon {0}-Exon {1}):'.format(
                                tx_exons[donor_idx]['num'], tx_exons[acceptor_idx]['num']
                            ),
                            'optLabel': 'Pseudo-exon Exon {0}\u2013{1} (+{2} bp, {3})'.format(
                                tx_exons[donor_idx]['num'], tx_exons[acceptor_idx]['num'],
                                mrna_bp, get_short_phase(mrna_bp)
                            ),
                            'jDelta': pe_j_lines[0]['delta'],
                            'jColor': pe_j_lines[0]['color'],
                            'jSub': pe_j_sub,
                            'jLines': pe_j_lines,
                            'sDelta': site_delta, 'sColor': site_color, 'sSub': site_sub, 'sLines': site_lines,
                            'desc': '{0}:{1}-{2}, +{3} bp intronic inclusion'.format(
                                chrom, pe_start, pe_end, mrna_bp
                            ),
                            'phase': get_phase_tag(mrna_bp, True)
                        })
```

![Capture produit MobiDetails pour le pseudo-exon MET:c.-15+3300A>G](img/spliceai2/ui_met_pseudoexon_rule1.png)

*Figure 3.4a - Scénario réel de la règle 1 sur `NM_000245.4(MET):c.-15+3300A>G` : `#spliceai2_outcomes_table` affiche désormais sur deux lignes colorées indépendantes les deux jonctions du pseudo-exon (`+0.22 (from 0.00 to 0.22, PE->Ex2)` puis `+0.10 (from 0.09 to 0.19, Ex1->PE)`) ainsi que les deux sites 1D couplés (`+0.27 (DG, -4 bp)` puis `+0.10 (AG, -101 bp)`), tandis que `#sai2_visual_block` porte l'intitulé `Predicted junction usage (0-1)` et cadre `Exon 1`, le pseudo-exon `+96 bp` et `Exon 2`.*

#### Un cas réel qui a guidé le filtre des échos : `NM_000245.4(MET):c.-14-17T>A` (`md_utilities.py:4070-4176`)

**Ce que fait le variant.** Il s'agit de `chr7:116699054 T>A`, sur le brin `+`, situé `17 bp` avant l'exon 2 de `NM_000245.4` (`116699071..116700284`, accepteur canonique `c3 = 116699070`, soit `+16` par rapport au variant). Il crée un accepteur cryptique fort en `+1` (`chr7:116699055`, `AG +0.59`), allongeant l'exon 2 de `+15 bp`, et abolit presque entièrement l'accepteur canonique (`AL -0.62`, de `0.66` à `0.04`, désormais marqué par un cercle rouge creux sur la piste 1D grâce à la règle A décrite en [Section 5.2](#52-dessiner-les-arcs--courbes-de-bézier-épaisseur-couleurs-et-cercle-dabolition-1d-render_spliceai2_sashimi-resolve_corner_anchor)). Les trois jonctions gagnées du TSV valent `JG +0.54 / +0.42 / +0.22`, et les deux jonctions perdues `JL -0.71 / -0.35`.

**D'où sortent les deux autres jonctions.** La jonction gagnée `+0.42` et la jonction perdue `-0.35` partent toutes deux de `-3254` (`chr7:116695800`), qui correspond au **donneur canonique `c5` de l'exon 2 de l'isoforme Ensembl/GENCODE `ENST00000456159.1`**, absente de RefSeq. Lorsque le variant déplace l'accepteur de l'exon 2 de `+16` vers `+1`, ce donneur préexistant suit passivement le mouvement (`JL -3254->+16` puis `JG -3254->+1`).

**Le filtre à 4 conditions (seuils de détection conservés à `0.05`).** Avant d'examiner les jonctions en règle 2, une pré-passe indépendante de l'ordre recense les extrémités déjà expliquées (`pe_donors`, `pe_acceptors`, `covered_nm_donors`, `covered_nm_acceptors` pour les `JG >= 0.10` ayant leurs deux bouts sur le `NM_` affiché). Une jonction `JG` résiduelle n'est écartée des conséquences et du SVG (tout en restant dans `#spliceai2_full_table`) que si les **quatre** conditions sont réunies :

1. une seule extrémité `u_pos` est inconnue du transcrit affiché (et n'est pas un bord de pseudo-exon) ;
2. l'extrémité connue est déjà expliquée par une jonction interne au transcrit (`s_covered`), ce qui protège les introns géants `> 32.7 kb` ;
3. aucun gain 1D `>= 0.05` n'est prédit en `u_pos` (`not has_1d_gain_at_u`) ;
4. une activité sauvage préexistante est prouvée (`JL ref >= 0.05` vers le site canonique `s_canon`, ou perte 1D `ref >= 0.20` en `u_pos`).

La règle 3 applique la même logique (`is_echo_loss`) sur les pertes `JL` non annotées qui pointent vers un site canonique déjà expliqué par une perte canonique (`canon_lost_donors` / `canon_lost_acceptors`), sans perte 1D `>= 0.10` sur le bout inconnu.

![Capture produit MobiDetails du filtre anti-écho sur MET:c.-14-17T>A](img/spliceai2/ui_met_echo_filter.png)

*Figure 3.4b - Effet concret du filtre anti-écho sur `NM_000245.4(MET):c.-14-17T>A` : le tableau interprété `#spliceai2_outcomes_table` retient trois conséquences propres avec cellules 1D empilées (`AL` + `DL`), la table brute `#spliceai2_full_table` conserve les échos (`JG +0.42` et `JL -0.35`), et la piste 1D du Sashimi matérialise l'abolition de l'accepteur canonique (`0.66 -> 0.04`) par un cercle creux rouge.*

#### Règle 2 : les autres jonctions gagnées (`md_utilities.py:4105-4510`, calibration `cb9004c`)

**Admission autonome uniformisée à `>= 0.10`.** L'examen du preprint et des 17 cas GEL a conduit au commit `cb9004c` à aligner l'admission de toute conséquence autonome (règles 2, 3 et 4) sur le seuil bas officiel d'Illumina (**`>= 0.10`**, qui correspond à `0,1 %` d'usage relatif sur l'échelle `u^0.33`). Les fluctuations isolées entre `0.05` et `0.09` restent visibles dans `#spliceai2_full_table`, mais ne créent plus de ligne autonome trompeuse dans `#spliceai2_outcomes_table`. En revanche, le seuil **`0.05` est volontairement conservé** dans quatre rôles de couplage ou de garde où il évite de perdre des signaux secondaires réels : (1) la seconde jonction d'un pseudo-exon en règle 1 (`min >= 0.05`, `max >= 0.10`), (2) l'appariement 1D `match_1d_site`, (3) le filtre anti-écho à 4 conditions, et (4) la liaison `loss_site_oids` des sites 1D perdus lors d'un saut d'exon.

**Dans quel ordre les cas sont examinés (règles 2c, 2a, 2b, 2d).** Chaque jonction `JG >= 0.10` retenue (couleur `#c53030` pour le premier événement `out_counter == 1`, `#0f766e` pour les suivants) est classée dans le premier cas qui lui correspond :

* **Cas structuraux (2c)** : `Out-of-bounds junction:` / `Boundary-crossing junction:`, `Intra-insertion junction gain:` (`at/within inserted sequence`), `De novo intron creation:`, `Canonical junction reinforcement:` (avec détection `hidden_loss >= 0.10` d'un exon cassette intronic non annoté) et `Internal exon deletion (Exon X):` (exitron, `donor_idx == acceptor_idx`, avec correction `_vcf_indel_seg_adj`).
* **Saut d'un ou plusieurs exons (2a, `acceptor_idx > donor_idx + 1`, `md_utilities.py:4299-4360`)** :
    * Calcule la longueur supprimée `del_bp` et le bilan net `net_bp` (incluant un éventuel décalage cryptique combiné sur un exon flanquant).
    * **Liaison causale 1D (`skip_targets` et `loss_site_oids`, `cb9004c`)** : un saut d'exon est causé par la perte du donneur et/ou de l'accepteur de l'exon sauté, et non par un gain aux bornes de la jonction de saut. Si aucun gain 1D n'était déjà attaché (`site_delta == '-'`), la règle appelle `match_1d_site(skip_targets, -1)` sur les `(c5, 'don')` et `(c3, 'acc')` de chaque exon sauté : le saut d'exon affiche alors ses sites 1D causaux en `sLines` (ex. `-0.90 (DL, 0 bp)` / `-0.12 (AL, -142 bp)` sur *MET* exon 14, ou `-0.40 (AL, -11 bp)` / `-0.35 (DL, -95 bp)` sur *PEX1*). En parallèle, les pertes 1D correspondantes (`sign == -1`, `delta >= 0.05`) sont enregistrées dans `loss_site_oids` (fusionné dans `real_site_map` uniquement pour `site['sign'] == -1`, afin qu'un gain colocalisé n'hérite jamais d'un `oid` de perte) et dans `covered_1d_sites`.
    * **Usage basal sauvage (`ref >= 0.40`)** : lorsque la jonction de saut présente déjà un score sauvage `jg['ref'] >= 0.40` (soit `u >= 6,4 %` en usage linéaire, comme sur *PEX1* où le saut basal vaut 39,1 % chez les témoins, ou *CARMIL2* exon 22), le texte ajoute `, basal WT skipping`.
* **Allongement ou raccourcissement d'exon (2b, `md_utilities.py:4361-4435`)** :
    * **Toujours `Cryptic` + qualificatif `, basal WT usage` à `ref >= 0.40` (`cb9004c`)** : l'ancienne distinction `Alternative` dès `jg['ref'] >= 0.10` a été supprimée, car `0.10` sur l'échelle racine cubique ne représente que `0,1 %` d'usage (`0.10^3 = 0.001`), ce qui classait à tort des sites quasi silencieux comme « alternatifs ». Tous les décalages de borne sont désormais libellés `Cryptic 3'ss` / `Cryptic 5'ss` (et `Dual cryptic 5'ss/3'ss`), et la mention `, basal WT usage` n'est ajoutée que lorsque `jg['ref'] >= 0.40` (`u >= 6,4 %`, par exemple *VMAC* `ref = 0.50`, confirmé à 21,4 % chez les témoins RNA-seq).
    * Gestion inchangée du plafond `300 / 1 000 bp`, de la compensation exacte `shift_bp == 0` (`extension offset by deletion`) et de `get_phase_tag` (`; check PTC` sur gain multiple de 3).
* **Jonctions à une seule ou zéro extrémité annotée (2d)** : branche partant/arrivant d'un pseudo-exon (`Novel 3'ss from Cryptic exon` / `Novel 5'ss to Cryptic exon`), jonction rattachée à un seul exon RefSeq au-delà du plafond (`Novel 3'ss from Exon X` / `Novel 5'ss to Exon X`), ou gain purement intronique `Junction gain (dDist->aDist):`.

![Cas structuraux spéciaux traités par la règle 2c](img/spliceai2/plate_rule2c_special.svg)

*Figure 3.4c - Synthèse des quatre cas structuraux pris en charge en amont par la règle 2c : délétion interne d'exon (exitron), renforcement d'une jonction canonique avec perte cachée, gain replié au niveau d'une insertion (`is_intra_insertion`) et jonction franchissant une borne du transcrit.*

```python
# MobiDetailsApp/md_utilities.py:4299-4360 (Règle 2a : saut d'exon, liaison 1D causale skip_targets/loss_site_oids et basal WT skipping)
            elif donor_idx != -1 and acceptor_idx != -1 and acceptor_idx > donor_idx + 1:
                skipped_exons = tx_exons[donor_idx + 1:acceptor_idx]
                del_bp = 0
                skip_targets = []
                for skipped_ex in skipped_exons:
                    skipped_ex['skippedBy'].append(outcome_id)
                    skipped_ex['skipDeltas'].append(jg['delta'])
                    del_bp += skipped_ex['end'] - skipped_ex['start'] + 1
                    if skipped_ex['c5'] is not None:
                        skip_targets.append((skipped_ex['c5'], 'don'))
                    if skipped_ex['c3'] is not None:
                        skip_targets.append((skipped_ex['c3'], 'acc'))
                if skip_targets:
                    if site_delta == '-':
                        site_delta, site_color, site_sub, site_lines = match_1d_site(skip_targets, -1)
                    for target_pos, target_type in skip_targets:
                        if any(
                            s['sign'] == -1 and s['delta'] >= 0.05
                            and s['type'] == target_type and s['gPos'] == target_pos
                            for s in active_1d
                        ):
                            loss_site_oids.setdefault((target_type, target_pos), set()).add(outcome_id)
                            covered_1d_sites.add((target_type, target_pos, -1))
                donor_net = (donor_shift or 0) + donor_ext_adj
                acceptor_net = (acceptor_shift or 0) + acceptor_ext_adj
                net_bp = donor_net + acceptor_net - del_bp
...
                desc = '{0}:{1}->{2}, -{3} bp deletion of {4}{5}{6}'.format(
                    chrom, jg['dPos'], jg['aPos'], del_bp, skip_label, desc_extra, net_str
                )
                if jg['ref'] >= 0.40:
                    desc += ', basal WT skipping'
                phase_tag = get_phase_tag(net_bp, net_bp > 0)
```

```python
# MobiDetailsApp/md_utilities.py:4361-4387 (Règle 2b : toujours Cryptic + ', basal WT usage' à ref >= 0.40)
            elif donor_idx != -1 and donor_shift == 0 and acceptor_idx == donor_idx + 1 and acceptor_shift:
                ex_num = tx_exons[acceptor_idx]['num']
                shift_bp = acceptor_shift + acceptor_ext_adj
                feat = 'Cryptic 3\'ss (Exon {0}, {1} bp):'.format(ex_num, _sai2_signed_int(shift_bp))
                if shift_bp == 0:
                    opt_label = "Exon {0} 3'ss (0 bp net, cryptic, {1})".format(
                        ex_num, get_short_phase(shift_bp)
                    )
                    desc = '{0}:{1}->{2}, 0 bp net exon length change (extension offset by deletion) at Exon {3} 3\'ss'.format(
                        chrom, jg['dPos'], jg['aPos'], ex_num
                    )
                else:
                    if shift_bp > 0:
                        kind_txt = '+{0} bp exon extension'.format(shift_bp)
                        kind_short = 'extension'
                    else:
                        kind_txt = '{0} bp exon truncation'.format(shift_bp)
                        kind_short = 'truncation'
                    opt_label = "Exon {0} {1} ({2} bp, cryptic 3'ss, {3})".format(
                        ex_num, kind_short, _sai2_signed_int(shift_bp), get_short_phase(shift_bp)
                    )
                    desc = '{0}:{1}->{2}, {3} at Exon {4} 3\'ss'.format(
                        chrom, jg['dPos'], jg['aPos'], kind_txt, ex_num
                    )
                if jg['ref'] >= 0.40:
                    desc += ', basal WT usage'
                phase_tag = get_phase_tag(shift_bp, shift_bp > 0)
```

![Jonctions rattachées à un seul site canonique et jonctions non annotées classées par la règle 2d](img/spliceai2/plate_rule2d_unanchored.svg)

*Figure 3.4d - Classification des jonctions à une seule extrémité connue ou purement introniques dans la règle 2d : branche rattachée à un bord de pseudo-exon (`MET -4 -> +19872`), jonction rattachée à un seul site canonique au-delà du plafond d'allongement et gain intronique sans site canonique RefSeq.*

#### Règle 3 : les jonctions perdues (`md_utilities.py:4515-4685` et `4895-4945`)

**Seuil uniforme `>= 0.10` (jamais sous `0.10`).** La perte d'une jonction canonique entre deux exons voisins s'affiche dès `jl['delta'] >= 0.10` (quel que soit son rang `k`), et alimente le calcul linéaire de `altScale` (`ref >= 0.30`). Une perte sur une jonction annotée non voisine (`Exon i -> Exon j`) ou non annotée (hors `is_echo_loss`) exige `(jl['k'] == 0 and jl['delta'] >= 0.10) or jl['delta'] >= 0.25`. Les trois rangs bruts de `JL` restent consultables dans `#spliceai2_full_table`.

**Expliquer une perte canonique sans gain couplé.** La fonction `in_sai2_win` vérifie l'appartenance à la fenêtre centrale prédite de **`65 536 bp`** (`-32768 <= (g_coord - pos_int) <= 32767`). S'il n'existe aucun gain `JG >= 0.10` relié à l'intron perdu, à ses exons voisins ou à un saut englobant (`has_coupled_gain`), la règle ajoute une note explicite : exon terminal (`5'/3' terminal exon - exon skipping not possible`), site voisin hors fenêtre (`flanking canonical site beyond +/-32.7 kb window - skipping not assessable`), ou perte isolée dans la fenêtre (`no coupled Top-3 2D junction gain >= 0.10 within +/-32.7 kb - possible intron retention or transcript loss`, en rappelant explicitement la troncature Top-3 du TSV).

**Arcs des pertes non canoniques retenues.** Chaque perte retenue dans `outcomes` reçoit ses entrées `jLines`/`sLines`, enregistre ses extrémités dans `covered_1d_sites`, et porte sur le SVG un arc mutant gris ardoise `#64748b` si `alt >= 0.02`, ou un arc fantôme `lostGhost: True` (`#94a3b8`) si `alt < 0.02`.

```python
# MobiDetailsApp/md_utilities.py:4635-4685 (Règle 3 : paliers JL >= 0.10, covered_1d_sites et jLines/sLines)
            if is_canon:
                feat = 'Canonical loss (Exon {0}->Exon {1}):'.format(
                    tx_exons[donor_idx]['num'], tx_exons[acceptor_idx]['num']
                )
                opt_label = 'Canonical junction loss (Exon {0}\u2192{1})'.format(
                    tx_exons[donor_idx]['num'], tx_exons[acceptor_idx]['num']
                )
                show_in_outcomes = jl['delta'] >= 0.10
            elif is_annot_pair:
                feat = 'Non-canonical junction loss (Exon {0}->Exon {1}):'.format(
                    tx_exons[donor_idx]['num'], tx_exons[acceptor_idx]['num']
                )
                opt_label = 'Non-canonical junction loss (Exon {0}\u2192{1})'.format(
                    tx_exons[donor_idx]['num'], tx_exons[acceptor_idx]['num']
                )
                show_in_outcomes = (jl['k'] == 0 and jl['delta'] >= 0.10) or jl['delta'] >= 0.25
            else:
                feat = 'Unannotated junction loss ({0}->{1}):'.format(
                    _sai2_signed_int(jl['dDist']), _sai2_signed_int(jl['aDist'])
                )
                opt_label = 'Unannotated junction loss ({0}\u2192{1})'.format(
                    _sai2_signed_int(jl['dDist']), _sai2_signed_int(jl['aDist'])
                )
                show_in_outcomes = (not is_echo_loss) and (
                    (jl['k'] == 0 and jl['delta'] >= 0.10) or jl['delta'] >= 0.25
                )

            loss_id = ''
            if show_in_outcomes:
                loss_counter += 1
                loss_id = 'l{0}'.format(loss_counter)
                covered_1d_sites.add(('don', jl['dPos'], -1))
                covered_1d_sites.add(('acc', jl['aPos'], -1))
                jl_color = get_splice_predictor_color('spliceai2', jl['delta'])
                jl_sub = '(from {0:.2f} to {1:.2f})'.format(jl['ref'], jl['alt'])
                outcomes.append({
                    'id': loss_id,
                    'feat': feat,
                    'optLabel': opt_label,
                    'jDelta': jl['sTxt'],
                    'jColor': jl_color,
                    'jSub': jl_sub,
                    'jLines': [{'delta': jl['sTxt'], 'color': jl_color, 'sub': jl_sub}],
                    'sDelta': site_delta, 'sColor': site_color, 'sSub': site_sub, 'sLines': site_lines,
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

#### Règle 4 : site 1D dominant non couvert et cas des introns géants `> 32.7 kb` (`md_utilities.py:4710-4805`, commit `fc1c422`)

**Pourquoi `if not outcomes` ne suffisait pas (cas réel *LRBA* du preprint).** Sur le variant pathogène *LRBA* `chr4:151014764 C>T` (Extended Data Fig. 5 r2c3), un gain de donneur cryptique fort (`DG +0.47`, `0.03 -> 0.50`) se situe dans un intron géant dont l'accepteur canonique partenaire est à plus de `32.7 kb` : aucune jonction 2D `JG` ne peut donc être scorée pour ce donneur. Or un faible événement secondaire `Boundary-crossing junction` (`JG +0.12`) apparaissait dans `outcomes`. Avec l'ancienne condition `if not outcomes:`, ce `+0.12` suffisait à masquer totalement le signal principal `DG +0.47` !

**La règle 4 corrigée (`fc1c422`).** Toutes les règles 1 à 3 enregistrent chaque site 1D expliqué dans l'ensemble `covered_1d_sites` (`(type, gPos, sign)`). La règle 4 se déclenche désormais dès que `top_1d is not None and top_1d['delta'] >= 0.10 and (not outcomes or not top_1d_covered)`. Elle apporte quatre garanties :

1. **Diagnostic véridique de la cause d'absence de 2D** : (a) si le partenaire canonique attendu (de l'exon rattaché ou de l'intron englobant) sort de la fenêtre `+/-32 768 bp` (`not in_sai2_win(partner_pos)`), elle affiche `(partner canonical acceptor/donor beyond +/-32.7 kb window - 2D junction not assessable)` ; (b) si une perte 2D non canonique `JL` (`0.10 <= delta < 0.25`, rang secondaire) existe sur ce site mais a été filtrée sous `0.25`, elle renvoie vers la table complète (`coupled 2D junction loss below primary outcome threshold - see full SpliceAI2 table`) ; (c) par défaut, `(no coupled Top-3 2D junction delta >= 0.10)`.
2. **Gestion hors transcrit et intra-insertion** : annote `(outside transcript span ...)` si `top_1d_outside`, `(at/within insertion; exact bp unresolved in TSV)` si `r4_intra_ins`, et enregistre `rule4_exon_idx` pour que l'exon concerné reste toujours dans `local_exons` et `coreRegion`.
3. **Classement selon `max_2d_delta`** : si le delta 1D dépasse le plus fort `|jDelta|` des conséquences 2D existantes (`top_1d['delta'] > max_2d_delta`, comme `DG +0.47 > JG +0.12` sur *LRBA*), la ligne règle 4 est insérée **en tête de tableau** (`outcomes.insert(0, r4_outcome)`), sinon en fin de tableau.
4. **Liaison SVG isolée par signe (`rule4_1d_bind`)** : l'identifiant `r4_oid` n'est lié dans `real_site_map` que sur la clé exacte `(type, gPos, sign)` afin de ne jamais contaminer un site de signe opposé à la même position.

```python
# MobiDetailsApp/md_utilities.py:4710-4805 (Règle 4 : top_1d >= 0.10 non couvert, diagnostic >32.7 kb et tri max_2d_delta)
        top_1d_covered = bool(
            top_1d is not None and (top_1d['type'], top_1d['gPos'], top_1d['sign']) in covered_1d_sites
        )
        if top_1d is not None and top_1d['delta'] >= 0.10 and (not outcomes or not top_1d_covered):
            label_map = {
                'DG': '1D Donor gain:', 'DL': '1D Donor loss:',
                'AG': '1D Acceptor gain:', 'AL': '1D Acceptor loss:'
            }
            if top_1d['sign'] > 0:
                out_counter += 1
                r4_oid = 'o{0}'.format(out_counter)
            else:
                loss_counter += 1
                r4_oid = 'l{0}'.format(loss_counter)
            rule4_1d_bind = (top_1d['type'], top_1d['gPos'], top_1d['sign'], r4_oid)
...
            if partner_pos is not None and not in_sai2_win(partner_pos):
                r4_reason = '(partner canonical {0} beyond +/-32.7 kb window - 2D junction not assessable)'.format(
                    partner_lbl
                )
            elif has_suppressed_jl:
                r4_reason = '(coupled 2D junction loss below primary outcome threshold - see full SpliceAI2 table)'
            else:
                r4_reason = '(no coupled Top-3 2D junction delta >= 0.10)'
            r4_s_color = get_splice_predictor_color('spliceai2', top_1d['delta'])
            r4_s_sub = '({0}, {1})'.format(top_1d['short'], _sai2_bp_offset(top_1d['dist']))
            r4_outcome = {
                'id': r4_oid,
                'feat': label_map.get(top_1d['short'], '1D {0}:'.format(top_1d['short'])),
                'jDelta': '-', 'jColor': None, 'jSub': '', 'jLines': [],
                'sDelta': top_1d['sTxt'],
                'sColor': r4_s_color,
                'sSub': r4_s_sub,
                'sLines': [{'delta': top_1d['sTxt'], 'color': r4_s_color, 'sub': r4_s_sub}],
                'desc': '{0}:{1}, from {2:.2f} to {3:.2f}{4} {5}'.format(
                    chrom, top_1d['gPos'], top_1d['ref'], top_1d['alt'], r4_ex_note, r4_reason
                )
            }
            max_2d_delta = 0.0
            for out_item in outcomes:
                try:
                    max_2d_delta = max(max_2d_delta, abs(float(out_item['jDelta'])))
                except (TypeError, ValueError):
                    pass
            if outcomes and top_1d['delta'] > max_2d_delta:
                outcomes.insert(0, r4_outcome)
            else:
                outcomes.append(r4_outcome)
```

#### D'où viennent les trois seuils `0.10`, `0.25` et `0.50` et taux de validation GEL (Fig. 4f)

Ces trois niveaux s'appuient directement sur les résultats publiés dans le preprint SpliceAI2 (`SpliceAI2/README.md:11-16`, Fig. 3a-b p. 15, Fig. 4f p. 17, 5 435 participants Genomics England avec WGS + RNA-seq sanguin, 41 959 paires variant-gène qualifiées) :

| Tranche de score SpliceAI2 | Usage relatif théorique (`s^3`) | Équivalent indicatif SpliceAI v1.3 | Taux de validation RNA-seq sanguin GEL (Fig. 4f) | Rôle dans MobiDetails |
|---|---|---|---|---|
| **`0.10 - 0.25`** (jaune `#FFA020`) | `0,1 % - 1,6 %` | `0.2` (haute sensibilité) | **30 - 39 %** (`AG 30,1 %`, `DG 31,2 %`, `AL 36,1 %`, `DL 39,4 %`) | Seuil uniforme d'admission autonome (`>= 0.10`, règles 2, 3, 4) ; début de déplétion sélective (Fig. 3a-b) |
| **`0.25 - 0.50`** (orange `#FF6020`) | `1,6 % - 12,5 %` | `0.5` (équilibre précision/rappel) | **51 - 55 %** (`AL 51,1 %`, `AG 51,5 %`, `DL 53,9 %`, `DG 55,3 %`) | Seuil des alertes brin opposé / autres `NM_` et des pertes `JL` non canoniques secondaires ; `17/23` (`73,9 %`) des variants rares GEL priorisés à `> 0.25` sont confirmés en RNA-seq |
| **`0.50 - 0.80`** (rouge `#FF0000`) | `12,5 % - 51,2 %` | `0.8` (haute précision) | **59 - 74 %** (`AL 59,4 %`, `AG 62,8 %`, `DG 72,9 %`, `DL 73,6 %`) | Impact fort ; déplétion comparable aux pertes de sites canoniques essentiels dans les gènes contraints (`pLI > 0.8`) |
| **`>= 0.80`** (rouge `#FF0000`) | `>= 51,2 %` | `> 0.8` | **77 - 89 %** (`AL 77,4 %`, `DL 81,4 %`, `AG 85,7 %`, `DG 88,6 %` ; ligne de référence *Essential splice loss* = **77,1 %**) | Impact quasi systématique ; atteint ou dépasse la validation observée sur les variants canoniques `±1/±2` |

![Fenêtre prédite de 65 536 bp, contexte de 196 608 bp et paliers de score SpliceAI2](img/spliceai2/plate_rule4_window.svg)

*Figure 3.4f - Articulation entre le contexte lu par SpliceAI2 (`196 608 bp`), la fenêtre effectivement prédite (`65 536 bp`, `±32 768 bp`, qui explique l'absence de `JG` dans la règle 3 sur les introns géants et le repli 1D de la règle 4 dès `>= 0.10`) et les trois paliers de couleur `0.10 / 0.25 / 0.50` issus du preprint (avec `17/23` variants rares GEL priorisés à `> 0.25` confirmés par RNA-seq sanguin).*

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
        T_DEDUP["Déduplication geom_sig et priorité MANE (max 5) -> si inDb : lien direct ; sinon : bouton 1-clic 'Annotate on NM_...' -> POST /spliceai2_create_alt_tx (CSRF, VV /auth_all)"]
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

#### Un autre transcrit `NM_` du même gène (`md_utilities.py:5120-5502`, `api.py:634` et `1716-1764`)

Comparer naïvement toutes les isoformes d'un gène produirait énormément de bruit : la plupart des transcrits RefSeq ne diffèrent que par la longueur de leurs UTR, ou par des exons éloignés que le variant ne touche pas. La fonction `find_spliceai2_alt_transcripts` ne garde que les cas qui apportent vraiment une information, en quatre temps.

**1. Ne proposer que des transcrits que MobiDetails sait traiter.** `result_all_genes` récupère `refseq`, `canonical` et `variant_creation`. L'ensemble `md_nm_set` limite ensuite `alt_tx_map` aux `NM_` sur lesquels on peut créer un variant (`variant_creation in ('ok', 'hg19_mapping_default')`) ou déjà annotés dans `otherIds` pour ce gène. On ne suggère donc jamais un transcrit inutilisable.

**2. Comparer les exons par leurs sites d'épissage canoniques, pas par leurs bornes (`_build_sai2_tx_anchors`).** Chaque exon est résumé par sa paire de sites d'épissage canoniques `(c3, c5)`. Les UTR n'interviennent pas dans cette signature : `NM_000245.3` et `NM_000245.4` sur l'exon 14 de *MET*, qui ne diffèrent que par leurs UTR, ne déclenchent rien (`[]`). En revanche, un exon cassette, une borne d'épissage alternative, ou un exon terminal `(c3, None)` qui devient interne `(c3, c5)` sur une autre isoforme (comme l'exon 21 de *USH2A*) sont immédiatement repérés.

**3. Les cinq situations qui déclenchent l'alerte sur un autre `NM_`.** Seuls les signaux forts sont examinés (`delta >= 0.25`, le seuil `spliceai2_mid`), en vérifiant le sens de l'effet (`jxn['sign'] > 0` pour un gain) et en prenant aussi en compte les gains 1D d'au moins `0.25` (`strong_1d_sites`). L'alerte se déclenche dans l'une de ces cinq situations :

* **Le variant touche un site canonique de l'autre transcrit (déclencheur `a`).** Une extrémité de jonction 2D, ou un site 1D fort (`DL`/`AL`, mais aussi les gains `DG`/`AG` d'au moins `0.25`, hors gains au niveau d'une insertion), ne correspond à aucune borne canonique du `NM_` affiché mais tombe exactement sur une borne canonique de l'autre `NM_`. Cela couvre aussi les variants situés hors d'une isoforme courte, ou qui activent un site canonique alternatif sans jonction 2D d'au moins `0.25`.
* **Un exon sauté n'existe que sur l'autre transcrit (déclencheur `b1`).** Le saut concerne au moins un exon dont la signature `(c3, c5)` est absente du `NM_` affiché (par exemple l'exon 10 de *MET*, `+54 bp`). Le test `jxn['sign'] > 0` permet de distinguer un saut qui apparaît (`Exon 2 skipping...`) d'un saut qui disparaît (`Loss of Exon 2 skipping (JL -0.45)`).
* **Une borne d'exon se déplace sur un exon propre à l'autre transcrit (déclencheur `b2`).** Un site cryptique ou décalé (`d_shift` ou `a_shift`) touche un exon dont la signature `(c3, c5)` diffère. Le libellé commence par `'Loss of '` si la jonction est perdue (`jxn['sign'] < 0`).
* **La jonction est canonique sur l'autre transcrit, mais pas sur celui qui est affiché (déclencheur `b3`).** Le libellé est `Canonical loss...` pour une perte (`sign < 0`) et `Canonical junction...` pour un gain.
* **La jonction canonique touche un exon voisin dont la géométrie diffère (déclencheur `b4`).** Une jonction canonique entre exons voisins de l'autre `NM_` (`>= 0.25`) implique un exon dont la signature `(c3, c5)` n'est pas la même (par exemple l'exon 10 de *MET* sur `7-116759490-G-A`, ou l'exon 21 de *USH2A*, terminal sur un transcrit et interne sur l'autre).

**4. Un seul représentant par géométrie, en privilégiant MANE (`md_utilities.py:5433-5502`).** Quand plusieurs transcrits présentent exactement la même géométrie d'impact (`geom_sig = (matched_site_sigs, affected_exon_sigs)`), un seul est affiché. L'ordre de préférence est `MANE Select > MANE Plus Clinical > MD canonical > RefSeq Select > version NM décroissante > déjà en base > max_delta`, et l'alerte ne montre jamais plus de 5 transcrits.

```python
# MobiDetailsApp/md_utilities.py:5120-5161 (_build_sai2_tx_anchors)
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
# MobiDetailsApp/md_utilities.py:5433-5502 (un représentant par géométrie, priorité MANE)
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

#### Création directe en un clic depuis l'alerte jaune (`POST /spliceai2_create_alt_tx`, commit `550d9d7`)

Auparavant, lorsqu'un autre transcrit `NM_` n'était pas encore enregistré en base, l'alerte jaune affichait un simple lien `(Annotate via MD {GENE} page)` qui obligeait l'utilisateur à ouvrir la page du gène, choisir manuellement le transcrit puis convertir la nomenclature `c.` (qui diffère d'un transcrit à l'autre). Pour aligner l'ergonomie sur celle de l'alerte rouge sans toucher à l'API REST publique (`api.py` et `external_data` restent 100 % inchangés), un endpoint dédié protégé par CSRF a été ajouté dans `MobiDetailsApp/ajax.py:3256-3524`, couplé à un bouton bleu `Annotate on {{ alt.refseq }}` dans `variant.html:1399` et à une fonction ES5 `annotate_spliceai2_alt_tx()` dans `md_variant.js:4108-4273` :

1. **Contrôles de sécurité et de validation (`ajax.py:3256-3339`)** :
    * Protégé nativement par `CSRFProtect` (`ajax.bp`), méthode `POST` uniquement (`GET -> 405`).
    * Vérifie `md_utilities.get_running_mode() == 'maintenance'` (`503`).
    * Valide `variant_ghgvs`, `gene_symbol` et `refseq` (`NM_...`) par expressions régulières strictes avec **`re.ASCII`** et **`\Z`** (refuse les chiffres Unicode non ASCII et les retours à la ligne, HTTP `400`).
    * Vérifie l'existence du chromosome GRCh38 dans `chromosomes` (`hg38`) et vérifie dans `gene` que `(gene_symbol, refseq)` autorise la création (`variant_creation IN ('ok', 'hg19_mapping_default')`).
2. **Court-circuit en base (`ajax.py:3340-3365`)** : si le variant existe déjà en base sur `(gene_symbol, target_refseq, hg38, g_name, chr)` avec un `feature_id` entier strictement positif (`isinstance(..., int) and not isinstance(..., bool) and existing_id > 0`), l'endpoint renvoie immédiatement son URL `url_for('api.variant', variant_id=existing_id, caller='browser')` (`already_exists: True`) sans appeler VariantValidator.
3. **Appel VariantValidator `/auth_all` et correspondance stricte de version (`ajax.py:3366-3437`)** :
    * Copie défensive `vv_header = dict(md_utilities.api_agent)` et récupération du jeton `md_utilities.get_vv_token()` à l'intérieur du bloc `try...except` (aucune mutation du dictionnaire partagé).
    * Toute réponse HTTP `>= 400`, erreur réseau, JSON invalide, erreur `vv_internal_server_error` ou entrée non-dictionnaire `vv_data[vv_key_var]` renvoie HTTP `502` avant toute interaction avec la création en base.
    * Recherche exacte de la version RefSeq demandée (`target_key_re = re.compile(r'^{0}:([cn])\.({1})\Z', re.ASCII)`) : aucune substitution silencieuse de version (`NM_001127500.2` ne sera jamais confondu avec `.3`, sinon HTTP `422`).
4. **Création sûre sans mutation de `g.user` (`ajax.py:3438-3524`)** :
    * Si l'utilisateur est anonyme (`g.user is None`), résout l'utilisateur MobiDetails par défaut et passe un conteneur léger `type('_UserCtx', (object,), {'user': user_obj})()` à `md_utilities.create_var_vv(..., caller='cli', db=db, g=user_ctx)` afin de ne jamais muter la variable globale `g.user` et d'obtenir un entier `> 0` ou un dictionnaire `{'mobidetails_error': ...}` (jamais du HTML).
    * Vérifie que `creation_res` est un entier strictement positif (`> 0`, bloquant `0`, `-1` ou `bool`), sinon effectue `db.rollback()` et renvoie une erreur JSON propre (`422` si message `mobidetails_error` non vide et non `None`, sinon `500`). Tout `db.rollback()` et `close_db()` sont garantis par `try...except...finally`.
5. **Côté navigateur (`md_variant.js:4108-4273`)** : garde anti-double-clic (`btnEl.disabled = true`), spinner inline construit par nœuds DOM natifs (zéro `.html()` sur une chaîne distante, anti-XSS), lecture propre de `#hgvs_strict_genomic_hg38` et `#gene_symbol` (gérant les balises `<em>` imbriquées), contrôle strict des URLs par expressions régulières (`validVariantUrlRe = /^\/api\/variant\/[1-9]\d*\/browser\/?$/`, `validGeneUrlRe`, `validEndpointRe`) avant redirection en un clic via `show_loader(); window.location.assign(data.url)`. En cas d'erreur, le bouton se réactive avec un message rouge échappé et un lien de secours `(Open gene page)`.

```python
# MobiDetailsApp/ajax.py:3353-3406 (court-circuit DB id > 0 et appel VV /auth_all >= 400 -> 502)
        res_existing = curs.fetchone()
        existing_id = res_existing['feature_id'] if res_existing else None
        if isinstance(existing_id, int) and not isinstance(existing_id, bool) and existing_id > 0:
            prefix = md_utilities.get_var_beginning(target_refseq) or 'c'
            return jsonify({
                'mobidetails_id': existing_id,
                'url': url_for('api.variant', variant_id=existing_id, caller='browser'),
                'label': '{0}({1}):{2}.{3}'.format(
                    target_refseq, gene_symbol, prefix, res_existing['c_name']
                ),
                'already_exists': True
            })
...
        try:
            vv_header['Authorization'] = 'Bearer {0}'.format(md_utilities.get_vv_token())
            vv_resp = http.request(
                'GET',
                vv_url,
                headers=vv_header,
                timeout=urllib3.Timeout(connect=10, read=120)
            )
            vv_data = json.loads(vv_resp.data.decode('utf-8'))
        except Exception:
            return jsonify({
                'mobidetails_error': 'VariantValidator did not return a valid response for {0}. Please retry later.'.format(
                    variant_ghgvs
                )
            }), 502
        if not isinstance(vv_data, dict):
            return jsonify({
                'mobidetails_error': 'VariantValidator returned an unexpected response for {0}.'.format(
                    variant_ghgvs
                )
            }), 502
        vv_error = md_utilities.vv_internal_server_error('cli', vv_data, variant_ghgvs)
        if vv_error != 'vv_ok':
            return jsonify(vv_error), 502
        vv_status = getattr(vv_resp, 'status', 200)
        if vv_status >= 400:
            return jsonify({
                'mobidetails_error': 'VariantValidator returned HTTP {0} for {1}. Please retry later.'.format(
                    vv_status, variant_ghgvs
                )
            }), 502
```

![Rendu W3.CSS réel des bandeaux d'alerte brin opposé et autres transcrits NM_](img/spliceai2/ui_alerts_antisense_and_alt_nm.png)

*Figure 3.5 - Rendu W3.CSS réel des deux bandeaux d'alerte (seuil `>= 0.25`, sans `danger()` ni désactivation de l'auto-échappement Jinja2), produit directement à partir des sorties de `build_spliceai2_antisense_info()` et `find_spliceai2_alt_transcripts()` : en haut, `#spliceai2_antisense_alert` sur les variants réels MUTYH/TOE1 `1-45340305-G-A` (lien direct vers `NM_025077.4(TOE1):c.52+1G>A` déjà présent dans `otherIds`, badge `MD canonical`) et `1-45340305-G-C` (repli sur `protein_coding_genes.tsv` affichant `ENSG00000132773` et le pseudo-VCF GRCh38) ; en bas, `#spliceai2_alt_tx_alert` pour le cas réel MET `7-116759337-T-A` (`NM_001127500.3`, exon 10 `+54 bp`, doté du nouveau bouton bleu direct `Annotate on NM_001127500.3`) et pour USH2A (`NM_206933.4`, badges `MD canonical` et `MANE Select`, bouton `Annotate canonical`).*

#### Variants réels testés pour les alertes rouges et jaunes (et cas clinique *MET* exons 13 et 14)

Les deux tableaux ci-dessous consignent les variants réels testés sur `mddev` et couverts par les tests unitaires (`tests/test_md_utilities.py:3531-3778`).

**1. Variants d'alerte rouge (brin opposé `>= 0.25`, locus chevauchant *MUTYH* `(-)` / *TOE1* `(+)`):**

| Variant GRCh38 | Score brin `+` (*TOE1*) | Score brin `-` (*MUTYH*) | Comportement observé dans MobiDetails et explication |
|---|---|---|---|
| `1-45340837-G-T` | **`0.83`** | `0.01` | **Aucune alerte rouge (comportement attendu).** La position `45340837` se trouve `532 bp` en amont de `MUTYH:c.-51` (dans l'emprise GENCODE étendue de *MUTYH*, d'où la ligne `-` à `0.01` dans le TSV, mais hors des transcrits RefSeq `NM_` de *MUTYH*). MobiDetails redirige donc directement sur `NM_025077.4(TOE1):c.53-236G>T` (`+`, `0.83`), où le brin opposé `-` vaut `0.01 < 0.25`. |
| `1-45340305-G-A` | **`0.80`** | `0.01` | **Alerte rouge confirmée (cas de démonstration principal).** Chevauche les deux gènes : sur `NM_012222.3(MUTYH):c.-51C>T` (`0.01`), l'alerte rouge signale le brin `+` (`0.80`) avec lien direct 1-clic vers `NM_025077.4(TOE1):c.52+1G>A` (`[MD canonical]`). En ouvrant *TOE1*, la fiche montre la perte canonique `-0.80` + l'allongement `+50 bp` (`+0.47`) et l'alerte disparaît (`- = 0.01 < 0.25`). |
| `1-45340305-G-C` | **`0.80`** | `0.01` | **Alerte rouge (Mode 1 ou Mode 2).** Si *MUTYH* `c.-51C>G` est créé seul en base, le Mode 2 affiche `ENSG00000132773` et le pseudo-VCF `1-45340305-G-C`. *Note pratique* : si le variant existe déjà en base sur *MUTYH*, coller le pseudo-VCF brut dans la recherche redirige vers la fiche *MUTYH* existante (`api_create_vcf_str`) ; utiliser `NC_000001.11:g.45340305G>C;TOE1` permet de créer directement la fiche *TOE1* (`api_variant_g_create`). |
| `1-45340305-G-T` | **`0.80`** | `0.01` | Même position donneur canonique `+1` de *TOE1* / `5' UTR` de *MUTYH* : alerte rouge sur *MUTYH* (`+ = 0.80`), silence sur *TOE1* (`- = 0.01`). |
| `1-45340306-T-G` | **`0.79`** | `0.01` | Position `+2` du site donneur de l'exon 1 de *TOE1* / `5' UTR` de *MUTYH* : alerte rouge sur *MUTYH* (`+ = 0.79`), silence sur *TOE1* (`- = 0.01`). |

**2. Variants d'alerte jaune (autre `NM_` `>= 0.25`) et cas clinique *MET* exons 13 et 14:**

| Variant GRCh38 (*MET*, brin `+`) | Score résumé TSV | Transcrit affiché (`NM_000245.4`) | Comportement de l'alerte jaune (`#spliceai2_alt_tx_alert`) |
|---|---|---|---|
| `7-116759337-T-A` | `0.57` (`AG -1`) | `c.2265-54T>A` (`Cryptic 3'ss Exon 10, +54 bp`, `JG +0.59`, `AG +0.57`) | **Alerte jaune confirmée (<code>max &#124;Δ&#124; = 0.59</code>) -> `NM_001127500.3`** : `Canonical junction Exon 9->10 (JG +0.59); Matches canonical Exon 10 3'ss (AG +0.57)` (déclencheurs `a` + `b3`). Le bouton bleu `Annotate on NM_001127500.3` crée et ouvre directement `NM_001127500.3(MET):c.2265T>A` en un clic. |
| `7-116759490-G-A` | `0.85` (`DL +1`) | `c.2364G>A` (dernière base de l'exon 10 ; `AL 0.83 -> 0.03`, `DL 0.92 -> 0.07`) | **Alerte jaune confirmée (<code>max &#124;Δ&#124; = 0.82</code>) -> `NM_001127500.3`** : `Canonical Exon 10->11 loss affecting alternative Exon 10 (JL -0.82); Loss of Exon 10 3'ss shift (-54 bp, in-frame; JL -0.81)` (déclencheurs `b4` + `b2`). C'est également ce variant qui a motivé la règle A du cercle creux d'abolition 1D sur `AL 0.83 -> 0.03` ([Section 5.2](#52-dessiner-les-arcs--courbes-de-bézier-épaisseur-couleurs-et-cercle-dabolition-1d-render_spliceai2_sashimi-resolve_corner_anchor)). |
| `7-116771989-G-A/C/T` *(dernier nt exon 14)* et `7-116771654` *(dernier nt exon 13)* | Fort (`DL` + saut ex. 14) | `NM_000245.4:c.3028G>A` (`p.Asp1010Asn`) | **Alerte jaune volontairement silencieuse (`[]`), par construction.** Voir explication détaillée ci-dessous. |

**Pourquoi le piège clinique du dernier nucléotide de l'exon 14 de *MET* (`chr7:116771989 G>A/C/T`) ne lève pas d'alerte jaune :**
Le dernier nucléotide de l'exon 14 de *MET* (`chr7:116771989`) est le premier point chaud de saut de l'exon 14 dans le cancer bronchique non à petites cellules (~24,6 % des cas). Il cumule deux pièges connus en génétique somatique :

1. **Un piège « faux-sens masquant un défaut d'épissage »** : les annotateurs ADN classent `c.3028G>A/C/T` comme variant faux-sens (`p.Asp1010Asn/His/Tyr`), souvent toléré par les prédicteurs protéiques, alors qu'il détruit le site donneur `5'ss` et provoque un saut d'exon 14 actionnable. Comme SpliceAI2 travaille directement sur la séquence génomique, MobiDetails prédit fortement la perte donneur et le saut d'exon 14.
2. **Un piège de numérotation entre transcrits RefSeq (`+54 nt / +18 aa`)** : par rapport à `NM_000245.4` (MANE Select, `c.3028G>A`, `p.Asp1010Asn`, « exon codant 13 » dans ClinVar car l'exon 1 est 5' UTR), l'isoforme `NM_001127500.3` porte 54 bases de plus sur l'exon 10, ce qui décale cette même base génomique en **`c.3082G>A` (`p.Asp1028Asn`)** tandis que le codon 1010 de `NM_001127500.3` correspond au polymorphisme bénin interne **`p.T1010I` (`c.3029C>T`)** au milieu de l'exon 14 ! De son côté, `NM_001324402.2` numérote l'exon 14 comme **exon 13 sur 20 (`c.1738G>A`)**, et l'isoforme soluble tronquée `NM_001324401.3` s'arrête en amont dans l'intron 12 (`chr7:116769909`) sans jamais atteindre les exons 13 ou 14. Si un opérateur saisit par erreur `c.3028G>A` sur `NM_001127500.3`, il tombe 54 bp à l'intérieur de l'exon 14 (`chr7:116771935`), où aucune prédiction d'épissage n'apparaît. En revanche, pour le vrai variant génomique `chr7:116771989` (ou `chr7:116771654` en fin d'exon 13), les trois isoformes couvrant ce locus (`NM_000245.4`, `NM_001127500.3`, `NM_001324402.2`) partagent **exactement les mêmes coordonnées génomiques `(c3, c5)`** sur les exons 13, 14 et 15 : `find_spliceai2_alt_transcripts` reste donc volontairement silencieuse (`[]`) pour éviter tout bruit redondant.

---

### 3.6 Limites structurelles : TSV précalculé Top-3 face au modèle complet et au décodage de Viterbi (`decode_topk_tx`)

MobiDetails exploite les fichiers TSV précalculés publiés par Illumina (`illumina-ai/SpliceAI2-data`). Pour interpréter correctement les résultats en routine (et comprendre les deux avertissements ajoutés dans `Show More...`), il est essentiel de distinguer ce que calcule le modèle complet SpliceAI2 de ce qui subsiste dans les 84 colonnes du TSV.

#### Ce que calcule le modèle complet (`SpliceAI2/spliceai2/{model,utils}.py`, Methods p. 20-26)

1. **Fenêtre et matrice 2D complète :** chaque modèle de l'ensemble (2 réseaux de 20 blocs `MetaFormer`, `13,22 M` de paramètres chacun) lit **`196 608 bp`** de séquence sens (`14 x 196 608`) et prédit les scores 1D donneur/accepteur (`u^0.33`) sur les **`65 536 bp` centraux (`+/-32 768 bp`)**. Le modèle sélectionne ensuite les **`1 024` sites candidats** de plus forte probabilité `max(prob_ss_ref, prob_ss_alt)` le long du brin sens et calcule par attention croisée RoPE la matrice triangulaire supérieure complète **`1 024 x 1 024`** des jonctions 2D (`model.py:256-262`).
2. **Décodage d'isoformes complètes par programmation dynamique de Viterbi (`decode_topk_tx`, `SpliceAI2/spliceai2/utils.py:4-35`, Methods p. 22-25) :** dans le modèle complet, les scores 1D et la matrice 2D sont combinés sur le graphe orienté acyclique (DAG) des `N = 1 024` sites candidats. Chaque arête intronique `(i, j)` porte le poids `w_ij = logit(donor_i) + logit(junction_ij) + logit(acceptor_j)`, tandis que les transitions consécutives `(node, node + 1)` modélisent la continuation d'exon avec un poids `pass_score = 0` (`out_tx[nodes[:-1], nodes[1:]] = np.maximum(pass_score, ...)`). Une récurrence avant de type Viterbi (`beta_{j+1} = max(beta_j, max_{i < j}(beta_i + w_{i, j+1}))`, généralisée aux `k` meilleurs chemins via `np.argsort(score)[-k:]` en complexité `O(k * N^2)`), suivie d'un backtracking, reconstruit des transcrits entiers cohérents (`0` intronique, `1` exonique) sur les `65 536 bp`. Entraîné conjointement sur 330 échantillons RNA-seq longs lectures ENCODE (189 humains, 141 souris ; fonction de partition exacte `log Z`, poids de perte `1e-5`), ce module porte la reconstruction exacte de l'isoforme majoritaire sur les chromosomes tenus hors entraînement (chr21-22, `n = 352` gènes) de **77 %** (1D seul) et **78 %** (2D sans longs lectures) à **82 %** (Fig. 1c, p. 11).

#### Quatre limites structurelles des TSV précalculés Top-3 dans MobiDetails

| # | Limite structurelle du TSV précalculé (84 colonnes) | Mécanisme sous-jacent | Conséquence pratique et garde-fou MobiDetails |
|---|---|---|---|
| **1** | **Troncature Top-3 (`84` cols vs Top-10 `260` cols dans `score.py` vs matrice `1 024 x 1 024`)** | `VariantAnnotator` calcule par défaut `k = 10` (`model.py:206`), mais les TSV publiés ne conservent que les **3 plus forts deltas** par catégorie (`DG/DL/AG/AL/JG/JL`) et suppriment les lignes nulles. | Dans un locus complexe (pseudo-exon dont la 2e jonction arrive en rang `>= 4`, ou saut multi-exons accompagné de plusieurs pertes), certains arcs secondaires sont absents du TSV. MobiDetails l'indique explicitement (`unmeasured: True` en pointillés gris sans faux score, mention `Top-3` dans les diagnostics et dans `Show More...`). |
| **2** | **Fenêtre centrale de `+/-32 768 bp` et introns géants (`> 32,7 kb`)** | Les prédictions 1D et les `1 024` sites de la matrice 2D sont strictement bornés à `65 536 bp` autour du variant. | Si l'exon partenaire d'un site activé ou aboli se trouve à plus de `32,7 kb`, aucune jonction 2D `JG`/`JL` ne peut être scorée (cas réel ***LRBA* `chr4:151014764 C>T`**). Le correctif `fc1c422` (règle 4) remonte le site 1D dominant avec le diagnostic explicite `partner canonical acceptor/donor beyond +/-32.7 kb window - 2D junction not assessable`. |
| **3** | **Absence de canal direct pour la rétention d'intron** | SpliceAI2 est entraîné sur les jonctions épissées `SJ.out.tab` de STAR : un intron entièrement retenu ne crée aucune jonction épissée `JG`. | La rétention d'intron se traduit uniquement de manière indirecte par une perte canonique `JL` et/ou `DL`/`AL` sans gain `JG` compensateur fort (cas réel ***LAT* `chr16:28990022 G>T`** : `DL -0.53`, `JL -0.42`, saut mineur `JG +0.20`). La règle 3 et `Show More...` rappellent explicitement cette limite. |
| **4** | **Deltas marginaux non normalisés, absence de phasage multi-jonctions et indels privées absentes** | Le TSV livre des deltas marginaux indépendants, sans probabilités normalisées d'isoformes `p(T) = exp(s(T)) / Z` issues de `decode_topk_tx`, et n'inclut que ~150 M d'indels connues. | La somme des deltas gagnés peut dépasser `1,0` (ex. *MET* `c.3028+1G>A` : `+0.56 + 0.42 + 0.27 = 1.25`), deux événements distants ne sont pas phasés en un même transcrit complet à partir du TSV seul, et une indel privée absente ne peut pas être inférée sans le serveur CPU envisagé en [Section 8](#8-pour-la-suite--un-serveur-pour-calculer-spliceai2-à-la-volée-sur-les-indels-absentes-les-2-modèles-hugging-face). |

---

### 3.7 Validation empirique sur les 17 variants GEL RNA-seq du preprint (17/17 concordants)

Pour vérifier nos règles d'interprétation sur des cas pathogènes indépendants validés biologiquement, nous avons rejoué sur `mddev` l'ensemble des **17 variants rares Genomics England confirmés par RNA-seq sanguin** présentés dans la Figure 4h-i et l'Extended Data Fig. 5 du preprint (`preprint_17_benchmark_after_corrections.tsv`, chaque patient étant comparé à 20 témoins poolés). Après les corrections `cb9004c`, `aac918b` et `fc1c422`, **17 variants sur 17 (100 %)** produisent une interprétation concordante avec le RNA-seq publié :

| Cas (Figure, phénotype) | Variant GRCh38 & `NM_` MANE | Preprint & RNA-seq publié (patient vs 20 témoins) | Résumé TSV & conséquences MobiDetails (après `fc1c422`) | Verdict & enseignement clé |
|---|---|---|---|---|
| **1. Fig. 4h** (Dystrophie bâtonnets-cônes) | *PEX1* `chr7:92509423 A>C`, `NM_000466.3` `(-)` | `0.35` Donor loss ; Ctrl 60,9 % (alt 39,1 %) -> Pat 35,3 % (alt 64,7 %) | **TSV `0.40`** (`AL -0.40`, `DL -0.35`). Exon 9 skipping `+0.30 (0.46->0.76)`, 1D `-0.40 (AL, -11 bp)` / `-0.35 (DL, -95 bp)`, `-83 bp`, **basal WT skipping**, frameshift ; pertes Ex8->9 `-0.49`, Ex9->10 `-0.39`. `altScale: Ex9=0.250`. | **Concordant.** `basal WT skipping` reflète les 39,1 % de saut témoin ; `cb9004c` lie `AL` et `DL` causaux. |
| **2. Fig. 4i** (Néphropathie kystique) | *PKD1* `chr16:2115031 A>T`, `NM_001009944.3` `(-)` | `0.34` Donor gain cryptic ; Ctrl 0,3 % -> Pat 32,3 % (WT 67,7 %) | **TSV `0.34`** (`DG +0.34`). Cryptic exon (Ex10-11) `+0.34` / `+0.23`, 1D `+0.34 (DG, +3 bp)` / `+0.20 (AG, +120 bp)`, `+116 bp` frameshift ; Cryptic 3'ss Ex11 `+199 bp` (`+0.22`) ; perte Ex10->11 `-0.22`. `altScale: aucun`. | **Concordant.** Règle 1 reconstruit le pseudo-exon `+116 bp` complet (donneur + accepteur de Fig. 4i). |
| **3. Ext. Fig. 5 r1c1** (Myopathie congénitale) | *SELENON* `chr1:25806184 G>A`, `NM_020451.3` `(+)` | `0.27` Donor gain cryptic ; Ctrl WT 99,9 % -> Pat cryptique 1,4 % | **TSV `0.27`** (`DG +0.27`). Cryptic exon (Ex4-5) `+0.25` / `+0.21`, 1D `+0.27 (DG, -2 bp)` / `+0.19 (AG, -131 bp)`, `+128 bp` frameshift. `altScale: aucun`. | **Concordant.** Score exact `0.27` ; illustre `u^0.33` (`0.27^3 ≈ 2,0 %` face aux 1,4 % observés). |
| **4. Ext. Fig. 5 r1c2** (Vitréorétinopathie exsudative) | *WDPCP* `chr2:63492541 G>C`, `NM_015910.7` `(-)` | `0.34` Donor gain cryptic ; Ctrl 0,4 % -> Pat cryptique 4,7 % | **TSV `0.37`** (`AG +0.37`, `DG +0.34`). Cryptic exon (Ex2-3) `+0.31` / `+0.28`, 1D `+0.37 (AG, +71 bp)` / `+0.34 (DG, +4 bp)`, `+66 bp` in-frame (`check PTC`). `altScale: aucun`. | **Concordant.** Papier cite `DG 0.34` ; TSV retient `AG 0.37` couplé dans le pseudo-exon `+66 bp`. |
| **5. Ext. Fig. 5 r1c3** (CAKUT) | *KYNU* `chr2:142881339 G>T`, `NM_003937.3` `(+)` | `0.30` Acceptor gain ; Ctrl 7,2 % -> Pat 56,2 % (WT 43,8 %) | **TSV `0.34`** (`DG +0.34`, `AG +0.30`). Cryptic exon (Ex1-2) `+0.29` / `+0.26`, 1D `+0.34 (DG, +92 bp)` / `+0.30 (AG, +5 bp)`, `+86 bp` frameshift ; perte Ex1->2 `-0.28`. `altScale: aucun`. | **Concordant.** Papier cite `AG 0.30` ; le `DG +0.34` aval ferme le pseudo-exon `+86 bp`. |
| **6. Ext. Fig. 5 r2c1** (Néphropathie kystique) | *TTC21B* `chr2:165888477 G>C`, `NM_024753.5` `(-)` | `0.92` Acceptor gain (*de novo* AG) ; Ctrl WT 100 % -> Pat gagné 48,6 % | **TSV `0.92`** (`AG +0.92`). Cryptic 3'ss (Ex25, `+2 bp`) `+0.89 (0.00->0.90)`, 1D `+0.92 (AG, 0 bp)`, frameshift ; perte Ex24->25 `-0.76 (AL -0.81)`. `altScale: aucun`. | **Concordant.** Correspondance exacte (`0.92`), extension nette `+2 bp`. |
| **7. Ext. Fig. 5 r2c2** (Myopathies distales) | *PNKD* `chr2:218341631 G>C`, `NM_015488.5` `(+)` | `0.51` Donor loss ; Ctrl WT 100 % -> Pat saut 30,8 % | **TSV `0.51`** (`DL -0.51`). Exons 5-6 skipping `+0.50` (`-152 bp`, frameshift) ; Exon 6 skipping `+0.44` (`-93 bp`, in-frame) ; Cryptic 5'ss Ex6 `+17 bp` (`+0.27`) ; pertes Ex6->7 `-0.45`, Ex5->6 `-0.17`. `altScale: Ex5=0.590, Ex6=0.382`. | **Concordant.** Score exact (`0.51`) ; capture saut double, saut simple et 5'ss cryptique. |
| **8. Ext. Fig. 5 r2c3** (Déficit immunitaire primitif) | *LRBA* `chr4:151014764 C>T`, `NM_001364905.1` `(-)` | `0.48` Donor gain cryptic ; Ctrl WT 98,3 % -> Pat cryptique 6,2 % | **TSV `0.47`** (`DG +0.47`). **1D Donor gain** `+0.47 (DG, -2 bp)` `0.03->0.50` (Ex2 5'ss, -336 bp, *partner canonical acceptor beyond +/-32.7 kb window - 2D junction not assessable*) ; Boundary-crossing `+0.12`. `altScale: aucun`. | **Concordant (`fc1c422`).** Intron géant `> 32,7 kb` : règle 4 place `DG +0.47` en tête devant `+0.12`. |
| **9. Ext. Fig. 5 r3c1** (Télangiectasie hémorragique) | *ENG* `chr9:127819676 C>T`, `NM_001114753.3` `(-)` | `0.41` Acceptor loss ; Ctrl WT 100 % -> Pat saut 37,5 % | **TSV `0.63`** (`DL -0.63`, `AL -0.41`). Exon 10 skipping `+0.54`, 1D `-0.63 (DL, -55 bp)` / `-0.41 (AL, -15 bp)`, `-39 bp` in-frame ; Cryptic 3'ss Ex10 `+14 bp` (`+0.26`) ; pertes Ex10->11 `-0.46`, Ex9->10 `-0.43`. `altScale: Ex10=0.250`. | **Concordant.** Papier cite `AL 0.41` local ; l'effondrement d'exon entraîne aussi `DL -0.63`. |
| **10. Ext. Fig. 5 r3c2** (Dystrophie bâtonnets-cônes) | *ARL3* `chr10:102689892 C>T`, `NM_004311.4` `(-)` | `0.91` Donor loss ; Ctrl WT 99,3 % -> Pat saut 32,4 % | **TSV `0.91`** (`DL -0.91`). Exon 4 skipping `+0.63` (`-51 bp`, in-frame) ; Cryptic 5'ss Ex4 `-5 bp` (`+0.50`, frameshift) ; Exons 4-5 skipping `+0.14` ; pertes Ex4->5 `-0.87`, Ex3->4 `-0.37`. `altScale: Ex4=0.250, Ex5=0.868`. | **Concordant.** Score exact (`0.91`). |
| **11. Ext. Fig. 5 r3c3** (Déficit immunitaire primitif) | *LAT* `chr16:28990022 G>T`, `NM_001014987.2` `(+)` | `0.53` Donor loss ; Ctrl WT 99,9 % -> Pat WT 94,8 % (rétention d'intron) | **TSV `0.53`** (`DL -0.53`). Exon 11 skipping `+0.20`, 1D `-0.53 (DL, -2 bp)`, `-87 bp` in-frame ; perte canonique Ex11->12 `-0.42`, 1D `-0.53 (DL, -2 bp)` / `-0.32 (AL, +166 bp)`. `altScale: Ex11=0.250`. | **Concordant (limite IR).** `DL 0.53` exact + perte canonique `-0.42` (pas de canal IR direct). |
| **12. Ext. Fig. 5 r4c1** (Déficit immunitaire primitif) | *CARMIL2* `chr16:67648888 T>G`, `NM_001013838.3` `(+)` | `0.63` Acceptor gain (*de novo* AG) ; Ctrl WT 100 % -> Pat gagné 30,4 % | **TSV `0.63`** (`AG +0.63`). Cryptic 3'ss (Ex17, `+4 bp`) `+0.71`, 1D `+0.63 (AG, 0 bp)`, frameshift ; perte canonique Ex16->17 `-0.63 (AL -0.52)`. `altScale: aucun`. | **Concordant.** Score exact (`0.63`). |
| **13. Ext. Fig. 5 r4c2** (Anémies congénitales) | *CARMIL2* `chr16:67650047 A>C`, `NM_001013838.3` `(+)` | `0.55` Donor loss ; Ctrl WT 99,5 % -> Pat saut 68,2 % | **TSV `0.68`** (`AL -0.68`, `DL -0.55`). Exon 22 skipping `+0.32 (0.45->0.77)`, 1D `-0.68 (AL, +1 bp)` / `-0.55 (DL, +104 bp)`, `-102 bp`, **basal WT skipping**, in-frame ; Ex22-23 skipping `+0.10` ; pertes Ex21->22 `-0.70`, Ex22->23 `-0.62`. `altScale: Ex22=0.250`. | **Concordant.** Papier cite `DL 0.55` aval ; variant à `AL +1` (`-0.68`), 2 pertes 1D liées. |
| **14. Ext. Fig. 5 r4c3** (Syndrome de Silver-Russell) | *P4HB* `chr17:81847078 T>C`, `NM_000918.4` `(-)` | `0.64` Acceptor gain cryptic ; Ctrl WT 99,7 % -> Pat cryptiques 10,8 % + 2,4 % | **TSV `0.76`** (`AL -0.76`, `AG +0.64`). Cryptic 3'ss (Ex6, `+5 bp`) `+0.55 (AG +0.59)` frameshift ; Cryptic 3'ss (Ex6, `+12 bp`) `+0.53 (AG +0.64)` in-frame ; Cryptic 3'ss (Ex6, `-60 bp`) `+0.30` ; perte Ex5->6 `-0.72 (AL -0.76)`. `altScale: aucun`. | **Concordant.** Capture les deux extensions 3'ss validées (`+5 bp` et `+12 bp`). |
| **15. Ext. Fig. 5 r5c1** (Dystrophie musculaire des ceintures) | *SMCHD1* `chr18:2694694 G>A`, `NM_015295.3` `(+)` | `0.77` Donor loss ; Ctrl WT 99,7 % -> Pat saut 18,6 % | **TSV `0.77`** (`DL -0.77`). Exon 8 skipping `+0.74`, 1D `-0.77 (DL, 0 bp)` / `-0.65 (AL, -168 bp)`, `-167 bp` frameshift ; Ex6-8 skipping `+0.12` ; pertes Ex8->9 `-0.84`, Ex7->8 `-0.81`. `altScale: Ex8=0.250`. | **Concordant.** Score exact (`0.77`) ; `AL 0.70->0.04` reçoit le cercle creux (règle A, `9b4fa7a`). |
| **16. Ext. Fig. 5 r5c2** (Maladies mitochondriales) | *VMAC* `chr19:5905083 T>C`, `NM_001017921.4` `(+)` | `0.34` Donor gain cryptic ; Ctrl cryptique 21,4 % -> Pat 55,4 % | **TSV `0.80`** (`DL -0.80`, `DG +0.34`). Cryptic 5'ss (Ex1, `+39 bp`) `+0.19 (0.50->0.70)`, 1D `+0.34 (DG, +38 bp)`, **basal WT usage**, in-frame (`check PTC`) ; Boundary-crossing `+0.12` ; Dual cryptic `+0.10` ; perte Ex1->2 `-0.67 (DL -0.80)`. `altScale: aucun`. | **Concordant.** `basal WT usage` (`ref=0.50`) reflète les 21,4 % témoins ; papier cite `DG 0.34`. |
| **17. Ext. Fig. 5 r5c3** (Dystrophie bâtonnets-cônes) | *TUBGCP6* `chr22:50219068 C>T`, `NM_020461.4` `(-)` | `0.63` Donor gain cryptic ; Ctrl WT 100 % -> Pat cryptique 13,3 % | **TSV `0.80`** (`DL -0.80`, `DG +0.63`). Cryptic 5'ss (Ex20, `+18 bp`) `+0.49`, 1D `+0.63 (DG, -19 bp)`, in-frame (`check PTC`) ; perte canonique Ex20->21 `-0.74 (DL -0.80)`. `altScale: aucun`. | **Concordant.** Papier cite `DG 0.63`, TSV `DL 0.80` ; extension nette `+18 bp` (13,3 %). |

**Nuance sur les scores (`9/17` identiques au résumé TSV, `8/17` libellés par type d'effet dans le papier) :** sur 9 des 17 variants (à `0.01` d'arrondi près sur *LRBA* `0.48` vs `0.47`), le score affiché sur la figure du preprint est identique au `summary_score` (colonne 83) du TSV. Sur les 8 autres (*PEX1*, *WDPCP*, *KYNU*, *ENG*, *CARMIL2* pos `67650047`, *P4HB*, *VMAC*, *TUBGCP6*), le preprint annote la figure avec le score de l'effet spécifique illustré sur le Sashimi (par exemple `DG 0.34` sur *VMAC* ou `AL 0.41` sur *ENG*), alors que la colonne 83 du TSV vaut `max(DG_0, DL_0, AG_0, AL_0)` (par exemple `DL 0.80` sur *VMAC* ou `DL 0.63` sur *ENG*). Dans chacun de ces 8 cas, le score exact du preprint apparaît tel quel dans `#spliceai2_outcomes_table` et `#spliceai2_full_table`.

---

## 4. Ce qui est affiché, où, et pourquoi le SVG ne montre que des données réelles

### 4.1 Où va chaque information

Les résultats sont répartis sur quatre emplacements. Le but est que le généticien lise tout de suite les conséquences sur l'ARNm, tout en gardant sous la main les valeurs brutes du TSV et le contexte génomique.

| Emplacement dans l'interface | Données sources | Ce qui est affiché | Pourquoi |
|---|---|---|---|
| `#splicing_table` (`variant.html:1308-1320`) | `external_data...spliceai2Summary`, `internal_data...spliceai2SummaryColor`, `spliceai2Top1D` | Le score global en couleur et le site 1D dominant (`DL, +0`), ou le message `noMatch.spliceai2` | SpliceAI2 prend sa place dans le tableau habituel des prédicteurs (`dbscSNV`, `SpliceAI`, `AbSplice`). Une vérification dans `md_variant.js:1676` empêche de masquer `#splicing_table` quand une ligne SpliceAI2 est présente |
| `#spliceai2_outcomes_table` (`variant.html:1357-1379`) | `spliceai2Visual.outcomes` (`jLines`, `sLines`) | 4 colonnes (`31% / 23% / 16% / 30%`) : la conséquence, les deltas 2D empilés en `.sai2-cell-line` (`from WT to MT`, 2 lignes `ExM->PE` / `PE->ExN` pour un pseudo-exon), les 1 ou 2 sites 1D associés empilés en `.sai2-cell-line` (`Δ (TYPE, ±N bp)`), puis la description et la phase en **`<strong>`** | C'est la vue d'interprétation principale (zéro identifiant interne `o1`/`o2` à l'écran). Elle est reprise à l'identique en multi-lignes dans le PDF par `convert_dt` (`md_variant.js:1687-1745, 2012-2014`) |
| `#spliceai2_full_table` (`variant.html:1430-1445, 1577-1603`) | `spliceai2Visual.full6` | Les 3 meilleurs résultats bruts des 6 catégories (`DG`, `DL`, `AG`, `AL`, `JG`, `JL`), sous-titrés `WT to MT cube-root score in [0-1]`, masqués par défaut (`Toggle full SpliceAI2 results`) | Toutes les valeurs des 84 colonnes restent accessibles sans alourdir la fiche. À l'ouverture, `toggle_spliceai2_detailed()` appelle `columns.adjust().responsive.recalc()` (`md_variant.js:2351-2358`) |
| `plotData` -> `#sai2_svg` (`variant.html:1604-1652`) | `spliceai2Visual.plotData` | `chrom`, `pos`, `ref`, `alt`, `strand`, `cName`, `coreRegion`, `autoRegion`, `fullRegion`, `exons` (`altScale`), `outcomes` (`optLabel`), `altJxns`, `refJxns`, `sites1D` + panneau dépliable `Show More...` (`u^0.33`, taux GEL Fig. 4f, règle A du cercle 1D, limites Top-3 et rétention d'intron) | Un paquet de données autonome. Les exons forment une suite continue (`local_exons`), et `coreRegion`/`autoRegion` encadrent toutes les jonctions actives et les exons voisins. Si `summary == 0.0` sans jonction prédite, `zeroDefault` remplace le SVG par un bandeau `info(...)` |

![Table complète #spliceai2_full_table dépliée et menus Display et Scale sur MET:c.3028+1G>A](img/spliceai2/ui_met_ex14_full6_and_selectors.png)

*Figure 4.1 - Détail des contrôles dépliés sur `NM_000245.4(MET):c.3028+1G>A` : après clic sur `Toggle full SpliceAI2 results`, la table `#spliceai2_full_table` expose les 18 créneaux (`WT to MT cube-root score in [0-1]`) issus des 84 colonnes du TSV ; dessous, l'aperçu déplié des 6 choix du menu déroulant `Display:` (construits avec `optLabel` et le delta) et des 2 modes du sélecteur `Scale:` (`Compressed View` et `True Genomic Scale`).*

### 4.2 Ce que le SVG s'interdit d'inventer (`md_utilities.py:4687-5118`)

1. **Pas de score fictif (`unmeasured: True`).** Pour donner du contexte, le SVG montre les jonctions canoniques RefSeq de la zone affichée, même si elles ne figurent pas parmi les trois meilleures `JG`/`JL` du TSV. Celles-là portent `score: None, unmeasured: True` : elles sont tracées en pointillés gris (`#94a3b8`), sans aucun chiffre, et jamais avec un faux `0.95`. Sur la piste 1D, les bornes canoniques non mesurées sont marquées de la même façon et n'apparaissent que comme une petite encoche grise sous `0.0`.
2. **L'arc fantôme d'une jonction disparue (`lostGhost: True`).** Quand une perte canonique fait tomber la jonction sous `alt < 0.02`, elle est représentée par un arc à `score: 0.0` marqué `lostGhost: True`. Cet arc n'apparaît qu'au survol, ou quand on sélectionne l'événement correspondant, avec un cercle vide à `0.0` sur la piste 1D. Les pertes non canoniques ou non annotées retenues dans les conséquences ont, elles aussi, leurs arcs `refJxns` et `altJxns` (`#64748b` si `alt >= 0.02`, arc fantôme sinon) et leurs extrémités reliées dans `site_oids`.
3. **Ne rétrécir que les exons réellement touchés, en usage linéaire estimé (`altScale`, commit `cb9004c`).** Seuls les exons effectivement sautés (`skipDeltas`), ou qui perdent leurs deux jonctions voisines (`delta >= 0.10`), sont dessinés moins hauts. Comme les scores du TSV sont en racine cubique `u^(1/3)`, le rapport `(max(alt, maxGain) / ref)` sous-estimait la chute visuelle d'usage ; l'élévation au cube **`(max(alt, maxGain) / ref) ** 3`** annule le facteur de normalisation `max_gene_count` et estime directement la fraction linéaire conservée de l'exon (bornée entre `0.25` et `1.0`), uniquement lorsque `ref >= 0.30` (afin d'éviter une instabilité sur de faibles dénominateurs). L'ancien repli heuristique `1.0 - sum(skipDeltas)` a été supprimé : en l'absence de `JL` canonique avec `ref >= 0.30`, la hauteur reste à `1.0`. Sur `MET:c.3028+1G>A`, l'exon 14 passe ainsi de `0.77` à **`0.457`** (`(0.67 / 0.87)^3`), avec une infobulle explicative au survol dans le SVG (`Exon 14 (chr7:116,771,849-116,771,989, 141 bp) - reduced ALT height (estimated linear retention from TSV junction scores, not RNA-seq coverage)`, `md_variant.js:3230-3239`).
4. **Une suite d'exons continue et un cadrage qui montre tout l'événement.** La zone à montrer (`outcome_coords`) inclut le variant `[var_start, var_end]`, **toutes** les jonctions actives qui ont un `oid`, les pertes `jxn_losses` qui ont un `oid`, les pseudo-exons (`pseudo_exons`), l'exon de la règle 4 (`rule4_exon_idx`) et le site retenu par la règle 4 (`rule4_1d_bind`). Les listes `enclosing_indices` et `neighbor_req` garantissent que les deux exons qui encadrent ou portent le variant sont toujours inclus, même séparés par un intron de plus de `45 kb`, sur le brin `+` comme sur le brin `-`. On découpe ensuite une tranche continue `local_exons = tx_exons[min_req:max_req + 1]`, et on expose `coreRegion` et `autoRegion`.
5. **Des libellés courts (`optLabel`).** Ce sont de petits résumés générés automatiquement pour le menu `Display:`, par exemple `Exon 14 skipping (-141 bp, in-frame)`.

```python
# MobiDetailsApp/md_utilities.py:4687-4706 (altScale en usage linéaire estimé, ref >= 0.30)
        # compute linear-usage ALT exon height scaling ONLY for skipped exons or exons losing both flanking junctions
        # flanking anchor exons stay at 1.0; cubing cancels max_gene_count on SpliceAI2's u^(1/3) junction scale
        for idx, exon in enumerate(tx_exons):
            in_jl = loss_key_map.get((tx_exons[idx - 1]['c5'], exon['c3'])) if idx > 0 else None
            out_jl = loss_key_map.get((exon['c5'], tx_exons[idx + 1]['c3'])) if idx + 1 < exon_count else None
            both_flanks_lost = bool(
                in_jl and out_jl and in_jl['delta'] >= 0.10 and out_jl['delta'] >= 0.10
            )
            if not exon['skipDeltas'] and not both_flanks_lost:
                continue
            side_retentions = []
            if in_jl and in_jl['ref'] >= 0.30:
                in_ratio = (max(in_jl['alt'], exon['maxInGain']) / in_jl['ref']) ** 3
                side_retentions.append(min(1.0, in_ratio))
            if out_jl and out_jl['ref'] >= 0.30:
                out_ratio = (max(out_jl['alt'], exon['maxOutGain']) / out_jl['ref']) ** 3
                side_retentions.append(min(1.0, out_ratio))
            if side_retentions:
                exon['altScale'] = round(max(0.25, min(1.0, max(side_retentions))), 3)
```

![Filtre Display sur o1 (Exon 14 skipping) dans #sai2_visual_block](img/spliceai2/ui_met_ex14_filter_skip_o1.png)

*Figure 4.2a - Sélection de l'événement `Exon 14 skipping (-141 bp, in-frame) [+0.56]` dans le menu `Display:` : seul l'arc rouge `0.64` (`Exon 13 → Exon 15`) et les pertes 1D causales (`DL` et `AL`) sont mis en valeur, l'exon 14 réduit sa hauteur à `altScale = 0.457` (`(0.67 / 0.87)^3`), l'intitulé de piste indique `Predicted junction usage (0-1)` et les jonctions RefSeq non mesurées restent en pointillés gris sans score inventé.*

![Filtre Display sur o2 (troncature -79 bp) avec infobulle interactive #sai2_hover_tip](img/spliceai2/ui_met_ex14_filter_trunc_o2_tooltip.png)

*Figure 4.2b - Sélection de `Exon 14 truncation (-79 bp, cryptic 5'ss, frameshift) [+0.42]` dans `Display:` avec survol actif : la portion retranchée de l'exon 14 (`-79 bp`) est matérialisée en pointillés, l'arc `0.48` se raccorde au site donneur cryptique, et le survol déclenche l'infobulle native `#sai2_hover_tip` affichant les coordonnées génomiques, le passage `from WT to MT` et le delta.*

### 4.3 Sécurité des templates, alertes W3.CSS et export PDF

* **L'auto-échappement Jinja2 reste actif (`variant.html:1217-1256` et `1380-1406`).** La macro existante `danger()` (`macros.html:64-74`) enveloppe son contenu dans `{% autoescape false %}`. Pour ne prendre aucun risque d'injection XSS, les panneaux `#spliceai2_antisense_alert` (`w3-pale-red`) et `#spliceai2_alt_tx_alert` (`w3-sand`) sont écrits directement en `<div>` W3.CSS, sans passer par elle.
* **`hgvs_prefix(refseq)|trim` (`variant.html:1231`, `1388`).** La macro `hgvs_prefix` (`macros.html:422-424`) laisse un retour à la ligne derrière elle ; le filtre `|trim` supprime l'espace parasite dans la nomenclature (`c.3028+1G>A`).
* **Cellules multi-lignes `.sai2-cell-line` et export PDF harmonisé (`variant.html:1359-1378`, `md.css:239-244`, `md_variant.js:1687-1745`).** Chaque cellule `2D Junction Δ` et `1D Site Δ` empile ses entrées `jLines` / `sLines` dans des `<div class="sai2-cell-line">` (`line-height: 1.35`, espacement `2px`), séparés par un espace pour conserver un `textContent` lisible. Lors de l'export PDF, `convert_dt()` injecte un `exportOptions.format.body` ciblé uniquement sur `spliceai2_outcomes_table` afin de joindre chaque `.sai2-cell-line` par un retour à la ligne `'\n'` (le tableau PDF reproduit ainsi les 2 lignes d'un pseudo-exon ou des sites 1D sans les recoller en un seul bloc). Le découpage `split(/\s+/)` lit ensuite le premier jeton numérique de la ligne 1 (toujours le plus fort `|Δ|`) pour colorer la cellule selon les seuils SpliceAI2 (`0.1 / 0.25 / 0.5`).
* **Création directe 1-clic depuis l'alerte jaune (`variant.html:1397-1399`) et cache-buster `?20261213c` (`variant.html:22`).** Si l'isoforme proposée est le transcrit canonique non encore créé, le bouton `Annotate canonical` réutilise `#annnotation_launcher` (avec ses trois `n`) avec garde anti-double-clic. Pour tout autre transcrit `NM_` non présent en base, le bouton bleu `Annotate on {{ alt.refseq }}` appelle `annotate_spliceai2_alt_tx(this)` vers `POST /spliceai2_create_alt_tx`.

```html
<!-- MobiDetailsApp/templates/md/variant.html:1359-1406 (table outcomes empilée + alerte jaune 1-clic) -->
<table class="w3-table w3-centered display compact" style="width:90%;" id="spliceai2_outcomes_table">
	<thead>
		<tr>
			<th class="w3-left-align" width="31%">SpliceAI2 outcomes</th>
			<th class="w3-left-align" width="23%">2D Junction &Delta;</th>
			<th class="w3-left-align" width="16%">1D Site &Delta;</th>
			<th class="w3-left-align" width="30%">Predicted consequence</th>
		</tr>
	</thead>
	<tbody>
		{% for out in internal_data.splicingPredictions.spliceai2Visual.outcomes %}
		<tr>
			<td class="w3-left-align"><a href="{{ urls.spliceai2 }}" target="_blank" title="Visit spliceAI2" rel="noopener noreferrer">spliceAI2</a> {{ out.feat }}</td>
			<td class="w3-left-align">{% if out.jLines %}{% for item in out.jLines %}<div class="sai2-cell-line"><span style="color:{{ item.color }};">{{ item.delta }}</span>{% if item.sub %} {{ item.sub }}{% endif %}</div>{% if not loop.last %} {% endif %}{% endfor %}{% elif out.jColor %}{{ span_color(out.jDelta, out.jColor) }} {{ out.jSub }}{% else %}<span class="w3-text-grey">-</span>{% endif %}</td>
			<td class="w3-left-align">{% if out.sLines %}{% for item in out.sLines %}<div class="sai2-cell-line"><span style="color:{{ item.color }};">{{ item.delta }}</span>{% if item.sub %} {{ item.sub }}{% endif %}</div>{% if not loop.last %} {% endif %}{% endfor %}{% elif out.sColor %}{{ span_color(out.sDelta, out.sColor) }} {{ out.sSub }}{% else %}<span class="w3-text-grey">-</span>{% endif %}</td>
			<td class="w3-left-align"><em class="w3-small">{{ out.desc }}{% if out.phase %} (<strong>{{ out.phase }}</strong>){% endif %}</em></td>
		</tr>
		{% endfor %}
	</tbody>
</table>
...
{% if not alt.inDb %}
	{% if alt.isCanonical and internal_data.admin.mappedCanonical == alt.refseq %}
		<button type="button" class="w3-button w3-tiny w3-blue w3-round" style="margin-left:4px;padding:2px 8px;" onclick="if ($('#annnotation_launcher').is(':visible')) { this.disabled = true; $('#annnotation_launcher').trigger('click'); } if ($('#result_display').length) { $('html, body').animate({scrollTop: Math.max(0, $('#result_display').offset().top - 120)}, 300); }">Annotate canonical</button>
	{% else %}
		<button type="button" class="w3-button w3-tiny w3-blue w3-round sai2-alt-annotate-btn" style="margin-left:4px;padding:2px 8px;" data-refseq="{{ alt.refseq }}" data-url="{{ url_for('ajax.spliceai2_create_alt_tx') }}" data-csrf="{{ csrf_token() }}" data-gene-url="{{ url_for('md.gene', gene_symbol=external_data.gene.symbol) }}" title="Annotate this variant directly on {{ alt.refseq }}" onclick="annotate_spliceai2_alt_tx(this);">Annotate on {{ alt.refseq }}</button><span class="sai2-alt-status w3-small" style="margin-left:6px;"></span>
	{% endif %}
{% endif %}
```

```js
// MobiDetailsApp/static/javascript/md_variant.js:1687-1743 (export PDF multi-lignes convert_dt)
  function convert_dt(config, table_id, table_title, table_title_style, doc) {
    var dt = $('#' + table_id).DataTable();
    var export_opts = config.exportOptions;
    if (table_id === 'spliceai2_outcomes_table') {
      export_opts = $.extend(true, {}, config.exportOptions || {}, {
        format: {
          body: function(val, row, col, node) {
            if (node) {
              var lines = $(node).find('.sai2-cell-line');
              if (lines.length > 0) {
                return $.map(lines, function(el) {
                  return $.trim($(el).text()).replace(/\s+/g, ' ');
                }).join('\n');
              }
            }
            return val;
          }
        }
      });
    }
    var data = dt.buttons.exportData(export_opts);
...
        else if (table_title === 'dbscSNV, SpliceAI and AbSplice' || table_title === 'SpliceAI2 predicted outcomes'){
          // we need to split str to get actual spliceAI values
          var split_str = String(d).replace(/^\s+/, '').split(/\s+/);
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
```

---

## 5. Le visualiseur Sashimi SVG, le cercle d'abolition 1D, la piste `A C G T` et les ressources serveur

Tout le JavaScript propre à SpliceAI2 se trouve dans `MobiDetailsApp/static/javascript/md_variant.js:2177-4273`, chargé avec le cache-buster `?20261213c` depuis `MobiDetailsApp/templates/md/variant.html:22`. Il est écrit en **ES5 strict** : uniquement `var` et `function`, sans `let`, `const`, fonction fléchée `=>` ni template literal. Un test statique le vérifie (`tests/test_spliceai2_acgt_js.js:23-25`). Les dimensions du canevas sont fixées par quelques constantes : `SAI2_VB_W = 980`, `SAI2_VB_H = 386`, `SAI2_EXPORT_H = 400`, `SAI2_CLIP_H = 368`, `SAI2_X_LEFT = 64`, `SAI2_X_RIGHT = 956` et `SAI2_PLOT_W = 892`.

### 5.1 Compresser les introns sans que l'image se déforme pendant le déplacement

Si l'on recalculait la compression à partir de la seule zone visible, l'image se mettrait à « respirer » à chaque fois qu'un exon entre ou sort du cadre pendant un glisser-déposer. Pour l'éviter, `build_sai2_coord_map` construit **une seule fois, au chargement**, une correspondance entre position génomique et position d'affichage (`u(g) <-> g(u)`), qui conserve l'ordre des positions. Le déplacement horizontal suit ensuite exactement la souris.

**Ce qui reste à l'échelle 1:1 (segments `uncomp`).** Les exons de `400 bp` ou moins, avec une marge de `55 bp` de chaque côté (`[start-55, end+55]`). Pour les exons plus grands, seulement leurs extrémités (`-55/+150` et `-150/+55`). Les zones d'allongement ou de raccourcissement (`+/-25 bp`). Une **bulle autour du variant, `[pos-55, var_end+55]`**, qui garantit que le zoom `±45 bp` reste entièrement à l'échelle réelle, même au fond d'un intron ou sur une délétion de 30 bp. Enfin, les sites 1D mesurés (`+/-40 bp`) et les extrémités des jonctions 2D mesurées (`+/-30 bp`).

**Comment le reste est compressé.** Les portions d'intron sans événement (`intron_comp`) prennent une largeur `min(bp, base + 40 * log10(max(10, bp)))`, avec `base = 145` quand plus de 8 exons sont affichés, et `200` sinon. L'intérieur des très grands exons (`exon_comp`) prend `min(bp, 220 + 60 * log10(max(10, bp)))`. La largeur croît donc comme un logarithme : un intron de 50 kb ne prend guère plus de place qu'un intron de 5 kb.

**Le cadrage initial et le bouton `Reset` s'adaptent à l'échelle choisie (`get_sai2_auto_range`, `is_auto_view`).** En `Compressed View`, la marge génomique de `autoRegion` serait beaucoup trop large une fois compressée. `get_sai2_auto_range` projette donc `data.coreRegion` dans l'espace d'affichage `u`, puis ajoute une marge proportionnelle, `Math.max(40, (u_hi - u_lo) * 0.05)`, sans sortir de `[0, coord_map.u_total]`. En `True Genomic Scale`, la vue utilise directement `data.autoRegion`. Tant que l'utilisateur n'a ni zoomé ni déplacé la vue (`is_auto_view === true`), changer d'échelle refait le cadrage automatiquement. La moindre interaction manuelle passe `is_auto_view` à `false`, et `Reset` le remet à `true`. C'est ce mécanisme, associé à `coreRegion`, qui garantit par exemple sur `MET:c.-15+3300A>G` que le cadrage initial et `Reset` montrent ensemble l'exon 1, le pseudo-exon et l'exon 2.

**Les gènes du brin `-` se lisent de gauche à droite en `Compressed View`.** On pose `is_flipped = is_compressed && data.strand === '-'`, et la position affichée devient `map_fn(g) = x_left + x_right - forward_map(g)`. La transcription se lit ainsi de 5' vers 3', de gauche à droite. En `True Genomic Scale`, on garde l'orientation GRCh38 `+`, comme dans un navigateur génomique.

**Un glisser-déposer fluide.** Les mises à jour sont synchronisées avec `requestAnimationFrame`, et la classe CSS `.sai2-dragging` (`pointer-events: none !important`, `md.css:230-235`) coupe la détection du survol pendant le déplacement.

![Compression logarithmique u(L), géométrie des arcs Sashimi et épaisseur de trait sw(score)](img/spliceai2/plate_sashimi_geometry.svg)

*Figure 5.1a - Modèle géométrique du visualiseur `SpliceAI2-visual` : compression logarithmique `u(L)` des grands introns (avec préservation 1:1 autour des exons, sites mesurés et bulle du variant), tracé cubique des arcs et loi non linéaire d'épaisseur de trait `sw(score)`.*

```js
// MobiDetailsApp/static/javascript/md_variant.js:2480-2502 et 2549-2567 (build_sai2_coord_map)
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
// MobiDetailsApp/static/javascript/md_variant.js:2630-2649 (cadrage automatique get_sai2_auto_range)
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
// MobiDetailsApp/static/javascript/md_variant.js:3027-3055 (build_spliceai2_scale)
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
// MobiDetailsApp/static/javascript/md_variant.js:2791-2819 (déplacement 1:1) et 2923-2937 (zoom ±45 bp)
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

### 5.2 Dessiner les arcs : courbes de Bézier, épaisseur, couleurs et cercle d'abolition 1D (`render_spliceai2_sashimi`, `resolve_corner_anchor`)

**La zone de tracé et l'intitulé de la piste `Mutant (ALT)`.** Un `<clipPath id="sai2_plot_clip">` délimite la partie visible (`x=64..956`, `y=18..386`). Toutes les positions d'exons et d'arcs sont calculées sans être rognées, même quand un exon sort de l'écran. En haut à droite de la piste `Mutant (ALT)` (`md_variant.js:3180`, commit `cb6f209`), l'intitulé concis **`Predicted junction usage (0-1)`** remplace l'ancienne mention verbeuse *Cube-root scale*, tandis que les explications détaillées de l'échelle `u^0.33` restent dans le panneau `Show More...` (et chaque exon canonique dont la hauteur `altScale < 1.0` porte une infobulle `.sai2-interactive` au format `Exon N (chrom:start-end, L bp) - reduced ALT height (estimated linear retention from TSV junction scores, not RNA-seq coverage)`, `md_variant.js:3230-3239`).

**L'étiquette du variant.** Le nom `cName`, placé au sommet du trait pointillé rouge, utilise la même police que les autres titres du SVG : `font-family="Arial,sans-serif"`, `font-size="9.5"`, `fill="#991b1b"`, sans gras excessif. Sa position horizontale est bornée grâce à `est_half_w` (`x_left + est_half_w .. x_right - 135 - est_half_w`), pour qu'elle ne chevauche jamais l'indication d'orientation `GRCh38 (+ strand)`.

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

#### Piste `1D Sites (ALT)` : règle A du cercle creux d'abolition (`md_variant.js:3511-3526`, commit `9b4fa7a`)

Sur la piste `1D Sites (ALT)` (`s_height = 42 px`), un site fortement aboli comme l'accepteur canonique de l'exon 10 de *MET* sur `7-116759490-G-A` (`AL`: `WT = 0.83 -> ALT = 0.03`), l'accepteur de l'exon 2 de *MET* sur `c.-14-17T>A` (`AL`: `0.66 -> 0.04`) ou celui de *SMCHD1* (`AL`: `0.70 -> 0.04`) ne dessinait auparavant qu'une barre pleine minuscule de `1,26` à `1,68 px` (inférieure à sa propre largeur de trait de `2,2 px`), quasi invisible au pied de la barre WT en pointillés. Pourtant, sur l'échelle en racine cubique `u^(1/3)`, passer de `WT >= 0.50` (`u >= 12,5 %`) à `ALT <= 0.05` (`u <= 0,0125 %`) correspond à une perte d'au moins **99,9 % de l'usage linéaire** (`0.05^3 / 0.50^3 = 0.001`) et représente une hauteur visuelle `<= 2,10 px`.

Le commit `9b4fa7a` introduit donc la **règle A** côté rendu SVG uniquement (aucune donnée TSV n'est arrondie ni modifiée ; l'infobulle conserve les valeurs exactes `from 0.83 to 0.03`) :

* `is_abolished = delta_val <= -0.05 && (site.alt < 0.03 || (site.alt <= 0.05 && site.ref >= 0.50))`
* `has_alt_bar = !is_abolished && site.alt >= 0.03`
* Lorsque `is_abolished` est vrai, le site reçoit un **cercle creux à `0.0`** (`r="2.6"`, fond blanc, bord vert donneur ou rouge accepteur) et la barre WT en pointillés se centre directement au-dessus (`wt_x = sx`), sans barre pleine concurrente.
* En revanche, un site conservant un usage résiduel mesurable (`ALT > 0.05`, comme `MET:c.2364G>A` `DL 0.92 -> 0.07`, où `h = 2,94 px`), un site faible qui baisse légèrement (`WT 0.12 -> ALT 0.04`), un site de bruit (`delta = -0.02`) ou un gain colocalisé conservent strictement la barre pleine habituelle.

```js
// MobiDetailsApp/static/javascript/md_variant.js:3511-3526 (règle A du cercle creux d'abolition 1D)
    // hollow circle on complete loss (<0.03) or >=99.9% linear collapse of a strong site (ref>=0.50 -> alt<=0.05)
    var is_abolished = delta_val <= -0.05 && (site.alt < 0.03 || (site.alt <= 0.05 && site.ref >= 0.50));
    var has_alt_bar = !is_abolished && site.alt >= 0.03;
    if (Math.abs(delta_val) >= 0.05) {
      var wt_x = has_alt_bar ? (sx - 2.5) : sx;
      var wt_y = s_base - site.ref * s_height;
      svg_parts.push('<line x1="' + wt_x.toFixed(1) + '" y1="' + s_base + '" x2="' + wt_x.toFixed(1) + '" y2="' + wt_y.toFixed(1) + '" stroke="' + site_col + '" stroke-opacity="0.65" stroke-width="1.6" stroke-dasharray="2.5,2"/>');
      svg_parts.push('<line x1="' + (wt_x - 2.2).toFixed(1) + '" y1="' + wt_y.toFixed(1) + '" x2="' + (wt_x + 2.2).toFixed(1) + '" y2="' + wt_y.toFixed(1) + '" stroke="' + site_col + '" stroke-opacity="0.75" stroke-width="1.4"/>');
    }
    if (is_abolished) {
      // hollow circle at 0.0 makes complete or near-complete splice-site abolition unmistakable
      svg_parts.push('<circle cx="' + sx.toFixed(1) + '" cy="' + (s_base - 2).toFixed(1) + '" r="2.6" fill="#ffffff" stroke="' + site_col + '" stroke-width="1.6"/>');
    }
    else if (has_alt_bar) {
      svg_parts.push('<line x1="' + sx.toFixed(1) + '" y1="' + s_base + '" x2="' + sx.toFixed(1) + '" y2="' + (s_base - site.alt * s_height).toFixed(1) + '" stroke="' + site_col + '" stroke-width="2.2"/>');
    }
```

#### Six couleurs, une par type de jonction (`col`, `md_utilities.py`, `md_variant.js`)

* **`#c53030`** (rouge brique) : le gain de jonction **principal**, `o1` (un gain `>= 0.10` traité par la règle 2, ou un pseudo-exon de la règle 1) ;
* **`#0f766e`** (sarcelle) : les gains **secondaires** (`o2`, `o3`... quand il y a plusieurs effets) ;
* **`#2b6cb0`** (bleu MobiDetails) : une jonction canonique entre exons voisins, conservée ou résiduelle (`alt >= 0.02`), sur la piste `Mutant (ALT)` ;
* **`#64748b`** (gris ardoise) : le flux résiduel (`alt >= 0.02`) d'une perte non canonique ou non annotée retenue par la règle 3, sur la piste `Mutant (ALT)` ;
* **`#718096`** (gris bleuté) : toutes les jonctions mesurées de la piste `Wild-Type (REF)` (`base_col`) ;
* **`#94a3b8`** (gris clair, en pointillés) : les jonctions RefSeq non mesurées (`unmeasured: true`) et les arcs fantômes des pertes totales (`lostGhost: true`).

**L'export SVG (`download_spliceai2_svg`).** Le bouton d'export clone le SVG affiché (y compris les cercles creux d'abolition 1D et l'en-tête `Predicted junction usage (0-1)`), agrandit le `viewBox` à `0 0 980 400`, ajoute un fond blanc `#ffffff` et place le filigrane `MobiDetails - SpliceAI2 Visual` en `x="956" y="393"`. Le fond et le filigrane n'existent que dans le fichier téléchargé, pas à l'écran.

![Polynômes de Bernstein de degré 3, tangentes verticales et placement des étiquettes d'arc](img/spliceai2/plate_bezier_bernstein.svg)

*Figure 5.2 - Construction analytique des courbes de Bézier cubiques de `md_variant.js` : décomposition sur les polynômes de Bernstein de degré 3, décollage vertical imposé par `P1`/`P2`, hauteur exacte au sommet `B(0.5)` et résolution de l'abscisse d'étiquette par `sai2_solve_bezier_t`.*

```js
// MobiDetailsApp/static/javascript/md_variant.js:3057-3080 (sai2_bezier_pt et sai2_solve_bezier_t) et 3087-3116 (assign_sai2_tiers)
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
// MobiDetailsApp/static/javascript/md_variant.js:3296-3318 (resolve_corner_anchor) et 3345-3397 (épaisseur sw_num, point de contrôle cy, couleur col et tracé SVG)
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
// MobiDetailsApp/static/javascript/md_variant.js:2969-2995 (download_spliceai2_svg)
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

### 5.4 La piste de séquence `A C G T`, à la demande (`md_variant.js:2186-2346` et `3666-4070`)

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
// MobiDetailsApp/static/javascript/md_variant.js:2193-2225 (couleurs IGV, complément et complément inverse) et 2312-2335 (indels)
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
// MobiDetailsApp/static/javascript/md_variant.js:2262-2293 (vérification de REF, y compris à cheval sur deux blocs)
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
// MobiDetailsApp/static/javascript/md_variant.js:3678-3708 (sélection des segments à au moins 7.5 px/bp)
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
// MobiDetailsApp/static/javascript/md_variant.js:3774-3834 (chargement par blocs de 500 bp, CSRF, seq_epoch, arrêt définitif sur 503)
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
// MobiDetailsApp/static/javascript/md_variant.js:4015-4053 (render_sai2_seq_track : complément et repères des indels)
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

## 6. Tests automatisés et vérifications (97/97)

Les **97 tests automatisés consacrés à SpliceAI2** sont répartis en quatre suites autonomes qui tournent sans base PostgreSQL et sans monter `/data/MobiDetails` (`14` tests Python purs dans `tests/test_md_utilities.py`, `22` tests Flask pour `POST /spliceai2_seq`, `45` tests Flask pour `POST /spliceai2_create_alt_tx`, et `16` tests Node.js ES5). Ils s'ajoutent aux 11 tests tabix historiques de `tests/test_md_utilities.py` et aux vérifications statiques (syntaxe ES5 et arbre syntaxique Python 3.6.8).

```bash
# 1. Vérification syntaxique ES5 & compilation / AST Python 3.6.8 strict
node --check MobiDetailsApp/static/javascript/md_variant.js tests/test_spliceai2_acgt_js.js
python3 -m py_compile MobiDetailsApp/md_utilities.py MobiDetailsApp/ajax.py MobiDetailsApp/api.py tests/test_md_utilities.py tests/test_spliceai2_seq.py tests/test_spliceai2_alt_tx.py

# 2. Tests unitaires JS (piste A C G T, cadrage, resolve_corner_anchor, en-tête SVG, PDF convert_dt, 1-clic alt-tx, cercle d'abolition 1D) - 16/16
node tests/test_spliceai2_acgt_js.js

# 3. Tests unitaires Flask POST /spliceai2_seq (CSRF, validation, 0-based 2bit, 400/404/405/503) - 22/22
pytest --noconftest tests/test_spliceai2_seq.py -v

# 4. Tests unitaires Flask POST /spliceai2_create_alt_tx (CSRF, maintenance, DB short-circuit, VV /auth_all, sécurité & rollbacks) - 45/45
pytest --noconftest tests/test_spliceai2_alt_tx.py -v

# 5. Tests unitaires Python SpliceAI2 (14 tests purs sans DB + 11 tests tabix existants sur mddev)
pytest --noconftest tests/test_md_utilities.py -k "(spliceai2 or get_gene_exons_from_vv_json) and not test_get_value_from_tabix_file" -v
```

### Détail des 97 tests dédiés

#### 1. `tests/test_md_utilities.py` (14 tests Python purs)

* `test_parse_spliceai2_record_minus_strand_and_skipping` (`L1681`) : brin `-`, saut de l'exon 2, site 3'ss cryptique à `+12 bp`, perte canonique, `altScale` linéaire appliqué au seul exon sauté, plusieurs `oids` sur un même élément, jonctions `unmeasured` sans faux score, et sentinelles `-0.0` ignorées.
* `test_parse_spliceai2_record_pseudo_exon_and_guards` (`L1750`) : appariement d'un pseudo-exon de `+96 bp`, variant hors du transcrit affiché, gains au niveau d'une insertion (`ref == 0.0`), correction de longueur pour une délétion VCF (`+4 - 1 = +3 bp`) et limite de la fenêtre `+/-32.7 kb`.
* `test_parse_spliceai2_record_met_exon14_real_tsv` (`L1819`) : rejoue la vraie ligne tabix GRCh38 de `NM_000245.4(MET):c.3028+1G>A` et vérifie `altScale = 0.457`, la liaison 1D causale sur le saut d'exon 14 (`-0.90 (DL, 0 bp)` / `-0.12 (AL, -142 bp)`), `optLabel`, l'effet sur le cadre, l'affichage `from WT to MT` et la présence de `plotData.ref/alt`.
* `test_parse_spliceai2_record_auto_region_enclosing_exons` (`L1882`) : cadrage initial et `Reset` sur le pseudo-exon de l'intron 1 de *MET* (`c.-15+3300A>G`) et sur des variants introniques dans un intron géant de `60 kb` (brins `+` et `-`).
* `test_spliceai2_antisense_genes_and_builder` (`L1964`) : bornes 1-based fermées de `protein_coding_genes.tsv`, conversion `MT -> chrM`, chevauchement par une indel, retrait de la version des `ENSG`, rechargement du cache sur `mtime` et scénarios `MUTYH`/`TOE1`.
* `test_get_gene_exons_from_vv_json_single_open` (`L2041`) : ouverture unique de `{GENE}.json` pour `current_tx` + `alt_tx_map`, et rétrocompatibilité de `get_exons_from_vv_json`.
* `test_find_spliceai2_alt_transcripts_anti_noise_and_clinical_cases` (`L2149`) : silence sur différence d'UTR ou exon éloigné (`MET:c.3028+1G>A`), 5 déclencheurs (`MET` exon 10, `USH2A`) et priorité MANE.
* `test_parse_spliceai2_record_rules_p0_p1_audit` (`L2475`) : 6 cas de non-régression (ordre des échos sur `MET:c.-14-17T>A`, protection d'intron géant `> 32.7 kb`, double site 1D sur `MET:c.-15+3300A>G`, intron court `100 bp` + troncature `-1251 bp` + exitron + insertion sur `seg_lo`, perte non canonique `Exon 1->3`, et `Loss of ...` dans `find_spliceai2_alt_transcripts`).
* `test_parse_spliceai2_record_biology_guided_extension_cap` (`L2699`) : plafond `300 bp / 1 000 bp` sur brins `+` et `-`, borne abolie par perte 1D ou repli 2D proche, rejet au-delà de `1 000 bp` et sur variant intronique profond.
* `test_parse_spliceai2_record_scientific_calibration` (`L2867`, commit `cb9004c`) : admission uniforme `>= 0.10`, qualification toujours `Cryptic` + `, basal WT usage` / `, basal WT skipping` à `ref >= 0.40`, `altScale` linéaire `(max(alt, maxGain)/ref)^3` dès `ref >= 0.30` (sans `1 - sum(skipDeltas)`), liaison `skip_targets` + `loss_site_oids` isolée par signe.
* `test_parse_spliceai2_record_rule4_uncovered_top1d` (`L3022`, commit `fc1c422`) : règle 4 sur `top_1d >= 0.10` non couvert (cas réel *LRBA* `DG +0.47` devant `Boundary-crossing +0.12`, diagnostic partenaire `> 32.7 kb`, `rule4_exon_idx`, garde `top_1d_outside`, intra-insertion, `has_suppressed_jl`, isolation de signe dans `real_site_map`).
* `test_parse_spliceai2_record_harmonized_jlines_and_slines` (`L3272`, commit `cb6f209`) : formatage `_sai2_bp_offset` (`0 bp`, `+N bp`, `-N bp`), `jLines` 2 lignes sur pseudo-exon (généralisé à tout numéro d'exon `Ex10->PE` / `PE->Ex11`, tri décroissant), `sLines` plafonné à 2 lignes sur saut multi-exons, couverture de tous les chemins (`oob`, Règle 1, 2, 3, 4), zéro `o1`/`o2` dans les chaînes affichées.
* `test_spliceai2_mutyh_toe1_red_alert_cases` (`L3531`, commit `550d9d7`) : rejeu des cas réels *MUTYH*/*TOE1* `1-45340837-G-T` (sur *TOE1* sans alerte rouge) et `1-45340305-G-A` (alerte rouge sur *MUTYH* puis silence sur *TOE1*) en Mode 1 (`otherIds`, `ensgGenes == []`) ; le Mode 2 (`ENSG` + pseudo-VCF) est couvert dans `test_spliceai2_antisense_genes_and_builder` (`L1964`).
* `test_spliceai2_met_exon13_exon14_and_exon10_cases` (`L3609`, commit `550d9d7`) : validation des alertes jaunes *MET* exon 10 (`7-116759337-T-A` et `7-116759490-G-A`) et du silence attendu sur les derniers nucléotides des exons 13 et 14 (`chr7:116771654` et `chr7:116771989`) face aux géométries RefSeq identiques.

#### 2. `tests/test_spliceai2_seq.py` (22 tests pytest autonomes)

* `test_get_method_rejected_405` (1), `test_csrf_protection_enforced` (1), `test_invalid_params_return_400` (17 cas paramétrés), `test_exact_zero_based_slice_and_clamping` (1), `test_file_handle_fallback_closed_and_error_degradation` (1) et `test_parse_spliceai2_record_exposes_ref_alt_in_plot_data` (1).

#### 3. `tests/test_spliceai2_alt_tx.py` (45 tests pytest autonomes, commit `550d9d7`)

* Méthode HTTP `405` (1), CSRF manquant `400` (1), maintenance `503` (1), entrées invalides/malveillantes/Unicode non ASCII `400` (15 cas paramétrés), chromosome inconnu `400` + `close_db` (1), transcrit inconnu ou `variant_creation` désactivé `400` (1), court-circuit DB `already_exists: True` sans appel VV (1), création `NM_001127500.3` connecté (1) et anonyme sans mutation de `g.user` (1), utilisateur par défaut manquant `500` (1), indisponibilité/réseau/JSON VV `502` (1), `vv_internal_server_error` `502` (1), refus de substitution silencieuse de version RefSeq `422` (1), erreurs/exceptions/booléen de `create_var_vv` avec `rollback` + `close_db` (1), rejet des `variant_id <= 0` en DB et en création (1), réponses HTTP `4xx` de VV `502` (4 cas paramétrés : `401`/`403`/`404`/`429`), exception `get_vv_token()` `502` (1), entrée `vv_data[key]` non-dict `502` (4 cas paramétrés), rejet clé VV non ASCII (1), `mobidetails_error` vide/espaces/`None` `500` (3 cas paramétrés), erreur opérationnelle DB + `rollback` `500` (1), `get_db() is None` `503` (1) et vérification de parité entre la route Flask `api.variant` et `validVariantUrlRe` côté JS (1).

#### 4. `tests/test_spliceai2_acgt_js.js` (16 tests Node.js + contrôle statique ES5)

* Tests 1 à 12 : couleurs IGV, complément/revcomp, piste `A C G T` brins `+`/`-` (`GT`/`AG`) et `True Genomic Scale`, filtrage `>= 7.5 px/bp`, zoom `±45 bp` sur SNV et délétion 30 bp, contrôle `REF` à cheval sur la frontière `500 bp`, indels retournées, cache `500 bp` + CSRF + `503`, export SVG `980x400` avec filigrane, cadrage `coreRegion`/`autoRegion` + étiquette `Arial 9.5px`, ancrage `resolve_corner_anchor` sur `oid` fusionné `'o1,o2'`.
* Test 13 (`L820`, `cb6f209`) : en-tête SVG `Predicted junction usage (0-1)` sans mention `Cube-root scale`.
* Test 14 (`L864`, `cb6f209`) : `convert_dt` préserve les lignes `.sai2-cell-line` empilées avec `'\n'` et applique le code couleur SpliceAI2 selon le delta de la ligne 1.
* Test 15 (`L1085`, `550d9d7`) : `annotate_spliceai2_alt_tx` vérifie redirection 1-clic, garde anti-double-clic, listes blanches d'URLs, échappement anti-XSS DOM pur, et repli erreur avec réactivation du bouton.
* Test 16 (`L1343`, `9b4fa7a`) : règle A du cercle creux d'abolition 1D (`MET:c.2364G>A` `AL 0.83->0.03`, `SMCHD1` `0.70->0.04`, bornes exactes `ref=0.50 / alt=0.05`, conservation de barre sur `DL 0.92->0.07` et sur sites faibles/bruit, colocalisation gain+perte, et export SVG).

---

## 7. Deux modifications propres à `mddev`, à ne pas envoyer en production

La branche `spliceai2-visual` contient deux commits qui ne servent qu'à contourner des problèmes de droits Unix sur le serveur de développement `mddev`. Certains fichiers y appartiennent à `mobidetails:mobidetails` avec des droits `700`, et l'utilisateur `hakim` ne peut pas les lire.

| Commit SHA | Fichier et fonction | Modification (uniquement pour `mddev`) | Pourquoi c'était nécessaire sur `mddev` |
|---|---|---|---|
| **`0cd3b58`** | `MobiDetailsApp/md_utilities.py` -> `check_position_in_bed` (`L6618-6620`) | `except FileNotFoundError:` devient `except (FileNotFoundError, PermissionError):` | `/data/MobiDetails/resources/exons_enhancers/hg38_EE.bed` est en `-rwx------` (propriétaire `mobidetails`), ce qui faisait planter la page variant sous l'utilisateur `hakim`. |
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
# MobiDetailsApp/md_utilities.py:6618-6620 (commit 0cd3b58 - mddev-only)
    except (FileNotFoundError, PermissionError):
        print("Fichier {0} inaccessible.".format(bed_file_path))
        return False
```

> **À faire avant toute PR vers `vidboda/MobiDetails` (`master`)** :
> repartir de `origin/master` (`d38ec39`) pour créer une branche propre **sans** ces deux modifications (ou les annuler explicitement par un revert), puis découper la PR en **quatre commits** faciles à relire :
>
> 1. **Commit 1, le backend SpliceAI2 et les alertes** : `md_resources.yaml`, `md_utilities.py` (sans `0cd3b58` ni `28ad8ee`), `api.py`, `tests/test_md_utilities.py`.
> 2. **Commit 2, les tableaux harmonisés, les alertes et le Sashimi SVG côté navigateur** : `variant.html`, `base.html`, `md.css`, `md_variant.js` (hors piste ACGT et création 1-clic).
> 3. **Commit 3, la piste de séquence `A C G T`** : `ajax.py` (`/spliceai2_seq`), `ref`/`alt` dans `plotData`, la partie `A C G T` de `md_variant.js`, `tests/test_spliceai2_seq.py` et la partie `A C G T` de `tests/test_spliceai2_acgt_js.js`.
> 4. **Commit 4, la création directe 1-clic d'un autre transcrit `NM_`** : `ajax.py` (`/spliceai2_create_alt_tx`), bouton bleu dans `variant.html`, `annotate_spliceai2_alt_tx()` dans `md_variant.js`, et `tests/test_spliceai2_alt_tx.py`.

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
