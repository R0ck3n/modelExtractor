# modelExtractor — Conception

*Rédigé le 13 décembre 2026. Projet personnel, hors contexte professionnel.*

## 1. Intention

Une application de bureau Windows qui transforme **une photo d'objet** en :

1. une **image détourée** (PNG à fond transparent) ;
2. un **modèle 3D** prévisualisable dans l'application ;
3. un **fichier prêt pour l'impression 3D** (STL ou 3MF).

### Pourquoi

- **Apprendre** : découvrir Electron (utile au travail) et progresser en React et TypeScript. Le code de l'interface doit donc rester lisible et idiomatique : c'est un terrain d'apprentissage, pas seulement un outil. **L'auteur du projet écrit lui-même tout le code logique et installe lui-même les dépendances.** Claude fournit les explications, les tests, la structure HTML et le CSS, et relit le code. Le projet prendra plus de temps, et c'est voulu.
- **Partager** : fournir un `.exe` à des amis qui veulent tester ou imprimer en 3D.
- **Comprendre l'IA locale** : faire tourner de petits modèles Hugging Face sur sa propre carte graphique, sans API payante.

## 2. Objectifs, non-objectifs, anti-objectifs

### Objectifs (v1)

- Charger une photo (glisser-déposer ou sélecteur de fichier).
- Détourer automatiquement, puis **corriger le détourage au pinceau**.
- Télécharger l'image détourée en PNG.
- Générer un modèle 3D et le faire tourner dans un viewer.
- Créer, enregistrer et imprimer des **socles** (disque, rectangle, hexagone) avec libellé et commentaire, dans une section dédiée.
- Exporter pour l'impression : taille réelle en mm, profil Filament ou Résine, dessous coupé à plat, socle enregistré soudé (avec blocage si la figurine déborde), maillage réparé, STL ou 3MF. Export `.glb` coloré en plus.
- Installer l'application sur le PC d'un ami avec une carte NVIDIA.

### Non-objectifs (v1)

- Pas de **bibliothèque** de créations : une photo à la fois. Ce qui n'est pas téléchargé est perdu quand on passe à la photo suivante ou qu'on ferme l'app.
- Pas de **version web hébergée**, pas de comptes utilisateurs.
- Pas d'exécution sur **processeur (CPU), carte AMD ou Intel, ni Mac**. Les modèles s'appuient sur CUDA, propre à NVIDIA. Le portage vers AMD (ROCm, DirectML) et un mode lent sur processeur ont été écartés.
- Pas de **photogrammétrie** (plusieurs photos d'un objet).
- Pas de **moteur Qualité** (Stable Fast 3D) : reporté en v1.1. Ses poids sont en accès restreint sur Hugging Face (compte et acceptation des conditions), et ses extensions compilées ne sont pas garanties sous Windows. La v1 sort avec TripoSR seul.
- Pas d'édition du **modèle 3D** dans l'app (sculpture, découpe). Pour ça, il y a Blender.
- Pas de **couleur à l'impression** : STL et 3MF exportés en géométrie seule.

### Anti-objectifs (ce qui ferait de la v1 un échec même si elle « marche »)

- Une installation qui échoue chez un ami **sans message compréhensible**.
- Un fichier STL exporté qui **ne passe pas dans un trancheur** (Cura, PrusaSlicer, Bambu Studio) sans que l'app ait prévenu.
- Une interface figée pendant une génération, sans indication de progression ni moyen d'annuler.
- Un code d'interface tellement couplé ou « magique » qu'il n'apprend rien sur React et Electron.

## 3. Contraintes

| Contrainte | Détail |
|---|---|
| Matériel de référence | NVIDIA RTX 4070 Ti, **12 Go de VRAM** |
| Matériel des amis | NVIDIA avec **au moins 8 Go de VRAM**, pilote récent |
| Système | Windows 10/11, 64 bits |
| Hors ligne | Après la première installation, tout tourne en local, sans réseau |
| Licences | Uniquement des modèles utilisables légalement en France et redistribuables entre amis (voir §7) |
| Poids de l'installateur | Raisonnable : les composants IA (~4 à 6 Go) sont téléchargés au premier lancement, pas inclus dans le `.exe` |

## 4. Approches envisagées

### Forme de l'application

| Approche | Pour | Contre | Retenue ? |
|---|---|---|---|
| Site web hébergé, GPU serverless (Modal, RunPod…) | Rien à installer pour les utilisateurs | Coût à l'usage, infrastructure à gérer, pas l'objectif d'apprentissage | Non (possible plus tard) |
| **Electron + React, service Python local** | Apprend Electron et React, `.exe` partageable, interface réutilisable en web plus tard | Packaging Python + CUDA pénible | **Oui** |
| Tauri + React | Application légère (~10 Mo) | Rust à apprendre, n'apprend pas Electron | Non |
| PySide6 (tout en Python) | Un seul langage | Ni Electron ni React, interface non réutilisable en web | Non |

Electron est retenu parce qu'il sert l'objectif d'apprentissage. Le découpage interface / service HTTP laisse la porte ouverte à une version web : seul le service Python changerait d'hôte.

### Correction du détourage

| Approche | Retenue ? |
|---|---|
| Automatique seulement (relancer ou changer de photo) | Non |
| **Retouche au pinceau sur le masque** | **Oui** : meilleur résultat 3D sur les photos difficiles, et un bon exercice React / canvas |

### Persistance

| Approche | Retenue ? |
|---|---|
| **Une photo à la fois** | **Oui** : simple, pas de stockage à gérer |
| Bibliothèque de créations | Non en v1 |

## 5. Architecture

```
┌─────────────────────────── App Electron ───────────────────────────┐
│ Processus principal (Node)                                         │
│   • lance et arrête le service Python                              │
│   • premier lancement : installe les composants IA                 │
│   • dialogues fichiers (ouvrir, enregistrer)                       │
│                                                                    │
│ Interface (React + TypeScript + Vite)                              │
│   • écrans : Accueil → Détourage/retouche → 3D → Export, + Socles  │
│   • viewer 3D : react-three-fiber (Three.js)                       │
│   • pinceau : <canvas> natif                                       │
│                          │ HTTP sur localhost                      │
│ Service IA (Python, FastAPI)                                       │
│   • détourage : BiRefNet                                           │
│   • image → 3D : TripoSR (Stable Fast 3D prévu en v1.1)            │
│   • impression : trimesh + manifold3d (réparation, échelle, base)  │
└────────────────────────────────────────────────────────────────────┘
```

### Choix techniques décidés

- **Interface** : Electron, React, TypeScript, Vite via `electron-vite`.
- **Service IA** : Python, FastAPI, PyTorch avec CUDA. Environnement géré par **`uv`**.
- **Communication** : HTTP sur `localhost`. Le service Python ne connaît pas Electron et peut être lancé seul en ligne de commande pour le développement et les tests.
- **Blender n'est pas une dépendance** de l'application. Les traitements d'impression se font en Python (trimesh, manifold3d). Blender reste un outil personnel pour retoucher un modèle exporté.

### Précisions de fonctionnement *(choix faits à la conception, modifiables)*

- **Entrée de la 3D** : l'image envoyée au moteur 3D est toujours l'image RGBA (photo d'origine + masque retouché en canal alpha). Le recadrage, la marge autour de l'objet et le redimensionnement propres à chaque moteur se font dans le service Python, pas dans l'interface.
- **Mémoire GPU** : un seul modèle chargé à la fois. BiRefNet est déchargé avant la génération 3D, et inversement. La demi-précision (fp16) est autorisée là où elle ne dégrade pas le résultat. Objectif : tenir dans 8 Go de VRAM.
- **Progression** : par étapes (préparation, chargement du modèle, reconstruction, maillage), pas en pourcentage fin, car les modèles n'exposent pas d'avancement interne.
- **Annulation** : la génération tourne dans un processus de travail séparé. Annuler tue ce processus, le service HTTP reste en vie. Le rechargement des poids au lancement suivant est accepté.
- **Couleurs du `.glb`** : TripoSR produit des couleurs par sommet, de qualité modeste. C'est accepté. Une vraie texture arrivera avec le moteur Qualité en v1.1.
- **Orientation** : les modèles générés n'ont pas de « haut » fiable. L'écran Export propose des rotations par quarts de tour sur les trois axes, et le socle (ou la coupe à plat du dessous) est appliqué sous le modèle *après* l'orientation choisie.

## 5 bis. Architecture en ports et adaptateurs

On applique l'**architecture hexagonale** (*Ports & Adapters*), **en version légère**.

**Principe** : au centre, le **cœur** contient la logique de l'application en code pur, sans dépendance technique. Ce dont il a besoin à l'extérieur est décrit par des **ports** (des interfaces). Des **adaptateurs** les implémentent avec une technique précise. On remplace une technique en écrivant un nouvel adaptateur, sans toucher au cœur.

### Pourquoi ici

- **Remplacer un moteur** : Stable Fast 3D en v1.1 est un nouvel adaptateur du port `Generateur3D`.
- **Tester sans GPU** : un faux générateur renvoie un cube, et toute la préparation à l'impression se teste en une seconde.
- **Plusieurs entrées** : l'API HTTP (pour l'app) et la ligne de commande (pour l'étape 1 et le débogage) appellent le même cœur.
- **Version web possible un jour** : seul l'hébergement de l'adaptateur d'entrée change.

### Les ports

Côté **service Python** (interfaces en `typing.Protocol`) :

| Port | Rôle | Adaptateur v1 | Adaptateur de test |
|---|---|---|---|
| `Detoureur` | image RGB → masque | BiRefNet | masque fixe |
| `Generateur3D` | image RGBA → maillage coloré | TripoSR | cube |
| `Exporteur` | maillage → fichier STL, 3MF ou GLB | trimesh | écriture en mémoire |
| `InfoGPU` | carte, VRAM, pilote, disponibilité | PyTorch + `nvidia-smi` | valeurs fixes |

Côté **interface React**, un seul port : `ClientIA`, qui regroupe toutes les demandes au service (détourer, générer, exporter, état). Il a deux implémentations : `ClientHttp`, le vrai, et `ClientFactice`, qui répond instantanément avec des fichiers d'exemple. Ce dernier permet de développer les écrans sans lancer Python. **Les composants React n'appellent jamais `fetch` directement.**

### La règle de dépendance

Le cœur (`domaine/`) n'importe **rien** de technique : ni `torch`, ni `fastapi`, ni les adaptateurs. Il manipule des tableaux (`numpy`) et des maillages (`trimesh`). Ces deux bibliothèques de calcul sont admises dans le cœur, car elles ne lient à aucun matériel ni aucun service. Ce sont les adaptateurs qui dépendent du cœur, jamais l'inverse. Un test automatique peut vérifier cette règle.

### Ce qu'on ne fait pas

- Pas de couches *application / domaine / infrastructure* à la DDD, pas de bus de commandes, pas d'injection de dépendances par framework.
- Le câblage (quel adaptateur pour quel port) tient dans **un seul fichier**, `composition.py`, écrit à la main.
- Pas de port tant qu'il n'y a pas au moins deux implémentations réelles ou un vrai besoin de test : quatre ports côté Python, un côté interface.

### Structure des dossiers

```
modelExtractor/
├─ docs/                          conception, artefacts
│
├─ service/                       service IA (Python, géré par uv)
│  ├─ pyproject.toml
│  ├─ uv.lock                     versions figées
│  ├─ src/model_extractor/
│  │  ├─ domaine/                 LE CŒUR : aucune dépendance technique
│  │  │  ├─ types.py              Maillage, Masque, OptionsExport, Rapport…
│  │  │  ├─ image.py              composition photo + masque → RGBA
│  │  │  ├─ impression.py         échelle, orientation, réparation
│  │  │  ├─ socles.py             disque, rectangle, hexagone, coupe à plat,
│  │  │  │                        soudure, conformité de l'empreinte au sol
│  │  │  ├─ parties_fines.py      détection selon le profil d'imprimante
│  │  │  └─ rapport.py
│  │  ├─ ports.py                 Detoureur, Generateur3D, Exporteur, InfoGPU
│  │  ├─ adaptateurs/
│  │  │  ├─ entrants/
│  │  │  │  ├─ api.py             FastAPI : routes, tâches, annulation
│  │  │  │  └─ cli.py             ligne de commande
│  │  │  └─ sortants/
│  │  │     ├─ birefnet.py
│  │  │     ├─ triposr.py
│  │  │     ├─ export_trimesh.py
│  │  │     └─ gpu_nvidia.py
│  │  └─ composition.py           câblage : quel adaptateur pour quel port
│  ├─ tests/
│  │  ├─ unitaires/               cœur + faux adaptateurs, sans GPU, rapides
│  │  └─ integration/             vrais modèles, GPU requis, lancés à la main
│  └─ photos-test/                le jeu des 5 photos de validation
│
└─ app/                           application Electron (TypeScript, electron-vite)
   ├─ package.json
   ├─ electron.vite.config.ts
   ├─ electron-builder.yml        installateur
   ├─ build/installer.nsh         détection NVIDIA dans l'installateur
   └─ src/
      ├─ main/                    processus principal (Node)
      │  ├─ service.ts            lancer, surveiller, arrêter le service Python
      │  ├─ installation.ts       premier lancement : uv, dépendances, modèles
      │  ├─ dialogues.ts          ouvrir et enregistrer des fichiers
      │  └─ socles/
      │     ├─ base.ts            ouverture de socles.db, migrations (PRAGMA user_version)
      │     └─ depot.ts           lister, créer, modifier, dupliquer, supprimer un socle
      ├─ preload/                 pont sécurisé entre main et interface
      └─ renderer/                interface React
         ├─ api/
         │  ├─ ClientIA.ts        le port (interface TypeScript)
         │  ├─ ClientHttp.ts      implémentation réelle
         │  └─ ClientFactice.ts   implémentation de développement
         ├─ ecrans/               Accueil, Retouche, Modele3D, Export, Socles
         └─ composants/           Pinceau (canvas), Viewer3D, Rapport…
```

*Mes choix :*
- **Un seul dépôt** pour le service et l'app : ils évoluent ensemble, et le contrat d'API change des deux côtés en même temps.
- **Noms du domaine en français** (`Detoureur`, `socles.py`), dans la langue du projet. Les termes techniques gardent leur nom d'origine (`api.py`, `ClientHttp`).

## 6. Parcours utilisateur

Maquette des cinq écrans : [parcours d'écrans (artefact)](https://claude.ai/artifact/RHD7wLCdKLwVCrrYqQrbzF). Source dans `docs/artefacts/parcours/`.

### Écran 1 — Accueil

- Zone de glisser-déposer et bouton « Choisir une photo » (JPG, PNG, WebP).
- Au premier lancement, ou si un composant manque : écran d'installation à la place (voir §8).
- Si aucun GPU compatible n'est détecté : message clair, fonctions IA désactivées. Quand tout va bien, la carte graphique n'est **pas affichée** : l'information n'apporte rien à l'usage.

### Écran 2 — Détourage et retouche

- Le détourage automatique démarre dès le chargement de la photo.
- Affichage de l'objet sur un fond en damier (transparence).
- Outils : **Garder** (repeindre de l'objet), **Enlever** (effacer du fond), taille du pinceau, zoom et déplacement, annuler / rétablir.
- Option d'affichage : voir le masque en superposition sur la photo d'origine, pour repérer ce qui manque.
- Actions : **Télécharger le PNG**, **Générer la 3D →**.

**Principe** : on corrige le **masque** (niveaux de gris : blanc = objet, noir = fond), jamais les pixels de la photo. L'image détourée est toujours recalculée à partir de la photo d'origine et du masque. La retouche est donc réversible et sans perte.

### Écran 3 — Modèle 3D

- Barre de progression pendant la génération, bouton **Annuler**.
- Viewer : rotation, zoom, éclairage neutre, affichage optionnel du maillage en fil de fer.
- Bouton **Régénérer** (même moteur, TripoSR). Le choix Rapide / Qualité arrive en v1.1.
- Retour à l'écran 2 pour corriger le masque et régénérer.

### Écran 4 — Export

Les mêmes options valent pour tout objet, mug ou personnage. Il n'y a pas de mode « Personnage » : les valeurs par défaut conviennent aux objets simples, et on choisit un socle pour une figurine.

- **Pour l'impression** :
  - **profil d'imprimante** : *Filament* (défaut) ou *Résine*. Il fixe le seuil des parties fines : ~1,2 mm en filament, ~0,5 mm en résine ;
  - taille de la plus grande dimension en **mm** (100 mm par défaut), socle compris ;
  - **orientation** : rotation par quarts de tour sur X, Y et Z ;
  - **dessous coupé à plat** (case à cocher) : coupe le bas du modèle pour qu'il tienne debout ou qu'on puisse le coller sur un socle imprimé à part ;
  - **socle** : une liste avec **Aucun** (défaut), puis les **socles enregistrés** dans la section Socles (voir plus bas). Un socle choisi est **toujours soudé** : le modèle s'enfonce de ~1 mm dans le socle, et les deux sont fusionnés en **un seul maillage étanche**. Pour un socle séparé à coller, on l'imprime depuis la section Socles et on choisit ici « Aucun » avec le dessous coupé à plat ;
  - **conformité au socle (bloquante)** : avec un socle choisi, l'**empreinte au sol** de la figurine (la section du modèle à sa base, une fois orienté et mis à l'échelle) doit tenir entièrement sur la face supérieure du socle, avec une **marge de 1 mm** au bord, et en retirant le chanfrein s'il y en a un. Seul le contact au sol compte : un bras ou une épée qui dépasse en hauteur est accepté. **Tant que ce n'est pas conforme, les boutons d'export STL et 3MF sont désactivés**, avec la raison affichée (« la figurine dépasse du socle de 6 mm : choisis un socle plus grand ou réduis la hauteur ») et le dépassement montré en rouge sur l'aperçu. L'app ne modifie jamais d'elle-même la taille de la figurine ou du socle ;
  - réparation automatique du maillage (étanchéité, normales, faces dégénérées) ;
  - format **STL** ou **3MF** : un fichier, socle inclus s'il y en a un (« Enregistrer STL (avec socle) ») ;
  - **rapport** affiché : maillage étanche ou non, dimensions finales, nombre de triangles, conformité au socle, nombre de zones plus fines que le seuil du profil. *Mon choix :* ces zones sont aussi **colorées en orange sur l'aperçu**, pour voir tout de suite si ce sont les doigts ou l'épée qui posent problème.
- **Pour l'affichage** : `.glb` avec couleurs ou texture, sans socle. Il n'est jamais bloqué par la conformité au socle.
- Le viewer montre l'aperçu après traitement (échelle, orientation et socle appliqués) avant l'enregistrement.
- Les réglages d'impression propres à la machine (supports, hauteur de couche, remplissage, adhérence) restent dans le **trancheur**. L'app ne les gère pas.
- **Supports d'impression** : ni réglage, ni génération, ni modèle « pré-supporté » dans l'app. Placer des supports est un problème géométrique (surplombs, îlots) que les trancheurs résolvent déjà, avec un aperçu et une retouche manuelle. Les réglages vus dans un trancheur résine (pointes de contact, cônes, renforts, radeau) dépendent de l'imprimante, de la résine et de l'orientation : ils n'ont pas leur place à la création du modèle. Aucun petit modèle IA libre ne fait mieux que les supports automatiques des trancheurs.

### Section Socles

Accessible à tout moment par l'onglet **Socles** de l'en-tête, à droite des étapes du parcours photo. Elle ne dépend pas d'une photo : on peut y créer et imprimer des socles sans jamais générer de figurine.

- **Liste « Mes socles »** à gauche, regroupée par forme. Bouton **+ Nouveau**, et pour chaque socle : modifier, dupliquer, supprimer.
- **Édition** à droite :
  - **forme** : Disque, Rectangle (coins arrondis) ou Hexagone ;
  - **dimensions** en mm : diamètre pour le disque, largeur × profondeur et rayon des coins pour le rectangle, distance entre deux côtés opposés pour l'hexagone ;
  - **épaisseur** (3 mm par défaut) ;
  - **bord** : droit ou chanfreiné ;
  - **libellé** (obligatoire, ex. « Disque 32 mm ») et **commentaire** libre (ex. « figurines de jeu de plateau, imprimé en noir ») ;
  - plusieurs socles de la même forme sont possibles, avec des dimensions différentes.
- **Aperçu 3D** du socle (le même viewer que pour la figurine).
- **Exporter le socle seul** en STL ou 3MF, pour l'imprimer à part et y coller une figurine.
- *Mon choix :* au premier lancement, l'app propose **trois socles de départ** courants pour les figurines (disques de 25, 32 et 40 mm, épaisseur 3 mm, chanfreinés). On peut les modifier ou les supprimer.
- Les socles sont enregistrés **sur le PC**, dans une base **SQLite** (`socles.db`) placée dans le dossier de données de l'app. Ce ne sont pas des créations mais des réglages : cela ne contredit pas l'absence de bibliothèque.

#### Base SQLite des socles

- **Qui y accède** : uniquement le **processus principal d'Electron** (`app/src/main/socles/`). L'interface React passe par le pont `preload` (IPC), et le service Python n'y touche jamais : il reçoit les dimensions du socle à chaque export et reste sans état.
- **Table `socles`** :

  | Colonne | Type | Contrainte |
  |---|---|---|
  | `id` | INTEGER | clé primaire |
  | `forme` | TEXT | `disque`, `rectangle` ou `hexagone` (CHECK) |
  | `largeur_mm` | REAL | > 0 |
  | `profondeur_mm` | REAL | NULL sauf pour le rectangle |
  | `rayon_coins_mm` | REAL | défaut 2, rectangle seulement |
  | `epaisseur_mm` | REAL | > 0, défaut 3 |
  | `chanfrein` | INTEGER | 0 ou 1, défaut 1 |
  | `libelle` | TEXT | NOT NULL, non vide |
  | `commentaire` | TEXT | facultatif |
  | `cree_le`, `modifie_le` | TEXT | date ISO 8601 |

- **Création** : au premier lancement, la base est créée et reçoit les trois socles de départ (disques de 25, 32 et 40 mm).
- **Évolutions du schéma** : numéro de version dans `PRAGMA user_version`, avec une migration par version, appliquée au démarrage.
- **Bibliothèque Node** : le module intégré **`node:sqlite`** (décision du 13/12/2026). Il n'y a rien à installer ni à compiler, alors que `better-sqlite3` est un module natif à recompiler pour chaque version d'Electron. À vérifier au démarrage de l'étape 2 : la version de Node embarquée par l'Electron choisi propose `node:sqlite` sans option expérimentale.
- **Supprimer un socle** ne touche pas aux fichiers déjà exportés.

Les choix précédents, avec un socle à taille automatique, un mode soudé ou séparé selon le profil, et une empreinte des pieds dans le socle séparé, sont **abandonnés** au profit de cette section, plus simple. Un socle imprimé à part est générique et ne porte pas d'empreinte.

### Changement de photo

Charger une nouvelle photo efface la session en cours. Si quelque chose n'a pas été téléchargé, l'app demande une confirmation.

## 7. Modèles et licences

| Rôle | Modèle | VRAM | Licence |
|---|---|---|---|
| Détourage | `ZhengPeng7/BiRefNet` | ~2 Go | MIT |
| 3D rapide (défaut) | `stabilityai/TripoSR` | ~6 Go | MIT |
| 3D qualité (v1.1) | `stabilityai/stable-fast-3d` | ~6 Go | Stability AI Community License : gratuit pour usage personnel et sous 1 M$ de CA |

**Exclus** :
- `briaai/RMBG-1.4` et `RMBG-2.0` : licence non commerciale, accord Bria requis. Évités par prudence pour un logiciel redistribué.
- `tencent/Hunyuan3D-2` : licence qui exclut l'Union européenne.
- `microsoft/TRELLIS` : ~16 Go de VRAM et installation difficile sous Windows. Piste pour plus tard.

Avant d'ajouter un modèle, vérifier le fichier `LICENSE` de la version précise.

## 8. Installation et premier lancement

- **Installateur** léger produit par `electron-builder` (NSIS), non signé. Les amis passeront l'avertissement SmartScreen « éditeur inconnu ».
- **Configuration minimale annoncée** avant l'installation (premier écran de l'installateur et fichier « lisez-moi ») : Windows 10/11 64 bits, carte NVIDIA avec 8 Go de VRAM, ~10 Go d'espace disque, connexion internet pour le premier lancement.
- **Détection automatique dans l'installateur**, avant de copier quoi que ce soit :
  - il lance `nvidia-smi`, l'outil fourni avec le pilote NVIDIA, pour lire le nom de la carte, sa VRAM et la version du pilote. *Mon choix :* `nvidia-smi` plutôt que la liste des cartes de Windows (WMI), qui plafonne la mémoire affichée à 4 Go ;
  - **pas de carte NVIDIA** : message « Cette application nécessite une carte NVIDIA avec au moins 8 Go de mémoire vidéo. Aucune n'a été détectée sur ce PC. » L'installation s'arrête ;
  - **carte NVIDIA avec moins de 8 Go** : avertissement « La génération risque d'échouer », et l'utilisateur peut continuer ;
  - **pilote trop ancien** : message avec le lien de téléchargement des pilotes NVIDIA, et l'utilisateur peut continuer.
- L'app refait la vérification à chaque démarrage, cette fois avec PyTorch (`torch.cuda.is_available()`). Elle couvre ainsi un pilote désinstallé ou une carte changée depuis l'installation.
- **Premier lancement** :
  1. vérifier la présence d'un GPU NVIDIA et sa VRAM ;
  2. installer `uv`, puis l'environnement Python et ses dépendances (PyTorch CUDA compris) ;
  3. télécharger les poids des modèles depuis Hugging Face ;
  4. afficher la progression de chaque étape, permettre la reprise après une coupure, et donner un message d'erreur exploitable en cas d'échec (avec un journal à copier).
- Les composants IA sont installés dans le dossier de données de l'utilisateur, hors du dossier de l'application, pour qu'une mise à jour de l'app ne les retélécharge pas.
- **Mises à jour** : pas de mise à jour automatique en v1. On réinstalle la nouvelle version par-dessus. La désinstallation propose de supprimer aussi les composants IA.
- **Versions figées** : Python, PyTorch et les dépendances sont épinglés (fichier de verrouillage `uv`). Les dépendances qui demandent une compilation (extensions CUDA) doivent être installées depuis des binaires précompilés (*wheels*). Un ami n'aura ni Visual Studio ni le CUDA Toolkit.

## 8 bis. Critères de validation

- Un **jeu de 5 photos de test** (objet simple, objet à anse, objet texturé, fond chargé, photo moyenne) versionné dans le projet.
- Étape 1 terminée quand, pour ces photos, le service produit un STL **étanche selon trimesh** et que ce STL **s'ouvre et se tranche dans PrusaSlicer** sans réparation (vérification manuelle).

## 8 ter. Idées pour plus tard

- Moteur Qualité (Stable Fast 3D) : v1.1.
- **Texte gravé** dans le socle (nom du personnage).
- **Évidage** pour la résine (modèle creux avec trous d'évacuation).
- **Découpage en pièces** à coller (tête, bras, corps) pour les grands modèles.
- **Supports d'impression visibles et éditables** (génération automatique, puis ajout ou retrait au clic, export pré-supporté). Écarté pour l'instant car trop lourd : algorithme de génération, éditeur 3D, dépendance à l'orientation (inclinaison libre en résine), et conflit avec les supports du trancheur. Si on y revient, commencer par la version la plus légère : colorer sur l'aperçu les **zones qui auront besoin de supports** (surplombs, îlots).
- TRELLIS, si le matériel le permet.

## 9. Ordre de construction

Chaque étape donne quelque chose qui fonctionne.

1. **Service IA seul** : photo → masque → 3D → STL réparé, testable en ligne de commande et via l'API HTTP.
2. **Application Electron + React** : les cinq écrans, branchés sur le service lancé à la main.
3. **Intégration** : Electron lance et arrête le service, gère les erreurs et l'annulation.
4. **Packaging** : installateur, premier lancement, détection du GPU, test sur un deuxième PC.

## 10. Laissé à l'appréciation de celui qui construit

- Le découpage fin en composants React et les fichiers à l'intérieur des dossiers prévus au §5 bis.
- Le contrat précis de l'API HTTP (routes, formats), du moment que le service reste utilisable sans Electron.
- La gestion d'état côté React (état local, contexte, ou une petite bibliothèque comme Zustand).
- La bibliothèque de test, côté Python comme côté TypeScript.
- Les seuils exacts de détection des parties fines et de réparation.
