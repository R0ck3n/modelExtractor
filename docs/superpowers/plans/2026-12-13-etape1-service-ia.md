# Étape 1 — Service IA (Python) : plan d'implémentation

> **Ce plan est réalisé par l'utilisateur lui-même, pour monter en compétence.** Claude n'écrit pas le code logique et n'installe pas les dépendances à sa place, sauf demande explicite. Les étapes sont des cases à cocher (`- [ ]`).

## Mode de travail

| Qui | Fait quoi |
|---|---|
| **Toi** | Installer les outils et les dépendances, écrire **tout le code logique** (domaine, adaptateurs, API, CLI), lancer les tests |
| **Claude** | Expliquer les notions de chaque tâche avant de commencer, fournir les **tests** (ils servent de contrat), relire ton code à chaque point d'arrêt, aider à déboguer, donner des indices plutôt que des solutions |
| **Claude, plus tard (étape 2, app Electron)** | Fournir la structure **HTML** et le **CSS** des écrans, et les corriger ; la logique React et TypeScript reste la tienne |

*Mes choix, modifiables :*
- **Les tests sont fournis** dans le plan. Tu les recopies dans les fichiers indiqués, ou tu me demandes de les créer, puis tu écris le code qui les fait passer. Si tu préfères écrire aussi les tests, dis-le : le plan donne alors seulement les cas à couvrir.
- Quand tu es bloqué, je donne d'abord **un indice** (la fonction de la bibliothèque à regarder, le concept en jeu). Le code complet ne vient que si tu le demandes explicitement.
- Chaque **point d'arrêt** est une relecture : tu me dis « tâche N finie », je relis ton code, je signale les problèmes et ce qui pourrait être plus idiomatique, et tu corriges.

Le projet prendra plus de temps ainsi, et c'est voulu.

**Objectif :** un service Python autonome qui va de la photo au fichier imprimable (photo → masque → RGBA → maillage 3D → préparation impression → STL / 3MF / GLB), utilisable en ligne de commande et par API HTTP, sans Electron.

**Architecture :** hexagonale légère (conception §5 bis). Un cœur `domaine/` sans dépendance technique, quatre ports (`Detoureur`, `Generateur3D`, `Exporteur`, `InfoGPU`), des adaptateurs entrants (FastAPI, CLI) et sortants (BiRefNet, TripoSR, trimesh, nvidia-smi). Tout le travail GPU passe par **un processus de travail unique** qui garde au plus un modèle en mémoire et qu'on tue pour annuler.

**Pile technique :** Python 3.12 (3.11 en repli), uv, PyTorch 2.5.1 + CUDA 12.4, transformers, TripoSR (code intégré au projet), trimesh, manifold3d, shapely, scikit-image, FastAPI, uvicorn, pytest.

**Conception :** [docs/conception.md](../../conception.md). Lire §3, §5, §5 bis, §6 (Écran 4, Section Socles), §7, §8 bis avant toute tâche.

## Langue du code (décision du 20/12/2026)

**Tout le code est en anglais** : dossiers, fichiers, classes, fonctions, variables, tests. Les textes affichés à l'utilisateur (messages d'erreur de l'API et de la CLI, interface) restent en **français**. Les noms français utilisés plus bas dans ce plan se traduisent ainsi :

| Dans le plan | Dans le code |
|---|---|
| `domaine/`, `adaptateurs/entrants/`, `adaptateurs/sortants/` | `domain/`, `adapters/inbound/`, `adapters/outbound/` |
| `socles.py`, `impression.py`, `parties_fines.py`, `rapport.py`, `travailleur.py` | `bases.py`, `printing.py`, `thin_parts.py`, `report.py`, `worker.py` |
| `Detoureur.detourer`, `Generateur3D.generer`, `Exporteur.exporter`, `InfoGPU.lire` | `BackgroundRemover.remove`, `MeshGenerator.generate`, `Exporter.export`, `GpuInfo.read` |
| `EtatGPU(disponible, nom, vram_go, pilote)` | `GpuStatus(available, name, vram_gb, driver)` |
| `Profil` (`FILAMENT`, `RESINE`, `seuil_fin_mm`) | `PrinterProfile` (`FILAMENT`, `RESIN`, `thin_threshold_mm`) |
| `Socle`, `FormeSocle` (`DISQUE`, `RECTANGLE`, `HEXAGONE`) | `Base`, `BaseShape` (`DISC`, `RECTANGLE`, `HEXAGON`) |
| champs de `Socle` : `largeur_mm`, `profondeur_mm`, `rayon_coins_mm`, `epaisseur_mm`, `chanfrein`, `libelle` | `width_mm`, `depth_mm`, `corner_radius_mm`, `thickness_mm`, `chamfer`, `label` |
| `Axe`, `OptionsImpression` (`hauteur_mm`, `profil`, `quarts_de_tour`, `coupe_a_plat`, `socle`, `reparer`) | `Axis`, `PrintOptions` (`height_mm`, `profile`, `quarter_turns`, `flat_cut`, `base`, `repair`) |
| `Conformite(conforme, depassement_mm)` | `BaseFit(fits, overflow_mm)` |
| `Rapport(etanche, dimensions_mm, nb_triangles, zones_fines, conformite_socle)` | `Report(watertight, dimensions_mm, triangle_count, thin_zones, base_fit)` |
| `ResultatImpression(maillage, faces_fines, rapport)` | `PrintResult(mesh, thin_faces, report)` |
| `FormatExport` (`STL`, `TROIS_MF`, `GLB`) | `ExportFormat` (`STL`, `THREE_MF`, `GLB`) |
| `MasqueVide`, `SocleNonConforme`, `GenerationEnCours` | `EmptyMaskError`, `BaseOverflowError`, `GenerationInProgressError` |
| `composer_rgba`, `construire_socle`, `contour_superieur` | `compose_rgba`, `build_base`, `top_outline` |
| `orienter`, `reparer`, `mettre_a_l_echelle`, `couper_a_plat` | `orient`, `repair`, `scale_to_height`, `cut_flat` |
| `empreinte_au_sol`, `verifier_conformite`, `souder_sur_socle` | `ground_footprint`, `check_base_fit`, `weld_to_base` |
| `detecter_faces_fines`, `compter_zones`, `etablir_rapport`, `preparer_impression` | `find_thin_faces`, `count_zones`, `build_report`, `prepare_for_print` |
| `Travailleur` (`detourer`, `lancer_generation`, `etat`, `resultat`, `annuler`, `arreter`), `EtatTache` | `Worker` (`remove_background`, `start_generation`, `status`, `result`, `cancel`, `stop`), `TaskStatus` |
| `charger_photo`, `masque_en_png`, `png_en_masque` | `load_photo`, `mask_to_png`, `png_to_mask` |
| classes d'adaptateurs : `DetoureurBiRefNet`, `GenerateurTripoSR`, `ExporteurTrimesh`, `InfoGPUNvidia` | `BiRefNetRemover`, `TripoSRGenerator`, `TrimeshExporter`, `NvidiaGpuInfo` |
| `fabrique_reelle`, `creer_service`, `creer_app` | `real_factory`, `create_service`, `create_app` |
| test `imports_interdits`, `DOSSIER_DOMAINE`, `INTERDITS` | `forbidden_imports`, `DOMAIN_DIR`, `FORBIDDEN` |

Les routes HTTP passent aussi en anglais (`/status`, `/background-removal`, `/generations`, `/preview`, `/export`, `/bases/export`) et les options JSON reprennent les noms de champs anglais. Les valeurs d'énumération JSON sont en minuscules (`"filament"`, `"disc"`, `"x"`).

## Contraintes globales

- Python **3.12**, celui déjà présent sur le poste, à essayer en premier (choix de l'utilisateur, 20/12/2026). C'est le **Python officiel de python.org** (3.12.10, dans `AppData\Local\Programs\Python\Python312`), vérifié le 20/12/2026 ; il était seulement appelé depuis un terminal MSYS2. Si les paquets PyTorch CUDA posent malgré tout problème, repli sur un Python géré par `uv` (`uv python install 3.12`). `requires-python = ">=3.11,<3.13"` accepte les deux versions.
- PyTorch **2.5.1**, roues **cu124** depuis `https://download.pytorch.org/whl/cu124`. Tout est épinglé dans `uv.lock`.
- **Aucune dépendance à compiler** (extension CUDA, MSVC) : le poste d'un ami n'a ni Visual Studio ni CUDA Toolkit. En particulier, pas de `torchmcubes`.
- Le cœur `src/model_extractor/domaine/` n'importe ni `torch`, ni `transformers`, ni `fastapi`, ni `PIL`, ni `model_extractor.adaptateurs`. Il peut importer `numpy`, `trimesh`, `manifold3d`, `shapely`.
- Unités : **millimètres**, axe **Z vers le haut**, plateau en Z = 0.
- Seuils des parties fines : **1,2 mm** (Filament), **0,5 mm** (Résine).
- Hauteur par défaut **100 mm**, socle compris. Enfoncement de la figurine dans le socle : **1 mm**. Marge de conformité au bord du socle : **1 mm**.
- Socles de départ (pour les tests et la CLI) : disques de **25, 32 et 40 mm**, épaisseur **3 mm**, chanfreinés.
- Modèles : `ZhengPeng7/BiRefNet` (MIT), `stabilityai/TripoSR` (MIT). Révision Hugging Face **épinglée** (hash de commit) pour chacun.
- Un seul modèle chargé à la fois sur le GPU.
- Identifiants du domaine en français, termes techniques en anglais (conception §5 bis).
- **Git** : c'est toi qui commites, quand tu le juges bon, idéalement à chaque point d'arrêt validé. Aucune mention de co-auteur IA dans les messages.

## Points de vigilance (Review Focus)

1. **Photo de téléphone tournée ou énorme** (EXIF d'orientation, 6000 × 4000 px) : l'image doit être redressée selon l'EXIF et ramenée à 2048 px maximum sur le grand côté avant tout traitement. Test : tâche 8.
2. **Masque vide** (rien détecté, ou tout effacé au pinceau) : la génération doit refuser avec « masque vide », sans planter. Test : tâches 10 et 11.
3. **Débris flottants** autour du modèle TripoSR : les petites pièces détachées (moins de 1 % du volume de la plus grande) doivent être supprimées à la réparation, sinon le trancheur les imprime en l'air. Test : tâche 3.
4. **Figurine posée sur deux pieds** : l'empreinte au sol est faite de plusieurs polygones, et la conformité doit tous les vérifier. Test : tâche 4.
5. **Chemin d'export avec accents ou espaces** (`C:\Users\Élodie\Mes impressions\`) : l'export doit écrire le fichier sans erreur d'encodage. Test : tâche 6.

---

## Structure des fichiers

```
modelExtractor/
├─ .gitignore
└─ service/
   ├─ pyproject.toml
   ├─ uv.lock
   ├─ src/model_extractor/
   │  ├─ __init__.py
   │  ├─ domaine/
   │  │  ├─ __init__.py
   │  │  ├─ types.py            tâche 1
   │  │  ├─ image.py            tâche 1
   │  │  ├─ socles.py           tâches 2 et 4
   │  │  ├─ impression.py       tâches 3 et 5
   │  │  ├─ parties_fines.py    tâche 5
   │  │  └─ rapport.py          tâche 5
   │  ├─ ports.py               tâche 1
   │  ├─ travailleur.py         tâche 10 (processus GPU)
   │  ├─ adaptateurs/
   │  │  ├─ entrants/
   │  │  │  ├─ images.py        tâche 8 (lecture photo, EXIF)
   │  │  │  ├─ api.py           tâche 11
   │  │  │  └─ cli.py           tâche 12
   │  │  └─ sortants/
   │  │     ├─ export_trimesh.py tâche 6
   │  │     ├─ gpu_nvidia.py    tâche 7
   │  │     ├─ birefnet.py      tâche 8
   │  │     └─ triposr.py       tâche 9
   │  └─ composition.py         tâche 12
   ├─ vendor/tsr/               tâche 9 (code TripoSR, licence MIT conservée)
   ├─ tests/
   │  ├─ conftest.py            fixtures communes, marqueur gpu
   │  ├─ unitaires/
   │  └─ integration/           marqueur @pytest.mark.gpu
   └─ photos-test/              5 photos fournies par l'utilisateur (tâche 12)
```

Les tests `integration/` sont **ignorés par défaut** et ne tournent qu'avec `uv run pytest -m gpu`.

---

### Tâche 0 : Socle du projet

**Notions :** gestionnaire de paquets `uv` et environnements virtuels, `pyproject.toml`, mise en page `src/`, index de paquets spécifique (roues PyTorch CUDA), marqueurs pytest, module `ast` pour lire du code Python.

**Fichiers :**
- Créer : `.gitignore`, `service/pyproject.toml`, `service/src/model_extractor/__init__.py`, `service/src/model_extractor/domaine/__init__.py`, `service/tests/conftest.py`
- Test : `service/tests/unitaires/test_regle_dependances.py`

**Interfaces :**
- Produit : le paquet `model_extractor` installé en mode éditable, la commande `uv run pytest` et le marqueur `gpu`.

- [ ] **Étape 1 : installer les outils.** `winget install --id=astral-sh.uv -e`, dans PowerShell. Vérifier : `uv --version` répond, et `uv python list` affiche le Python 3.12 déjà présent. Les éventuels problèmes de ce Python apparaîtront à l'étape 4 (`uv sync`), et le repli est décrit dans les contraintes globales.
- [ ] **Étape 2 : `git init`** à la racine `D:\modelExtractor`. `.gitignore` : `.venv/`, `__pycache__/`, `*.pyc`, `.pytest_cache/`, `service/sorties/`, `*.stl`, `*.3mf`, `*.glb` hors `tests/`.
- [ ] **Étape 3 : `service/pyproject.toml`.** Projet `model-extractor`, `requires-python = ">=3.11,<3.13"`, mise en page `src/`, script `model-extractor = "model_extractor.adaptateurs.entrants.cli:main"`. Dépendances : `numpy`, `trimesh`, `manifold3d`, `shapely`, `scikit-image`, `pillow`, `fastapi`, `uvicorn`, `python-multipart`, `transformers`, `huggingface_hub`, `einops`, `kornia`, `timm`, `omegaconf`, `torch==2.5.1`, `torchvision==0.20.1`. Index `pytorch-cu124` déclaré dans `[tool.uv.index]` avec `explicit = true`, et `torch`/`torchvision` rattachés à cet index par `[tool.uv.sources]`. Dépendances de dev : `pytest`, `httpx`. `[tool.pytest.ini_options]` : `markers = ["gpu: nécessite une carte NVIDIA et les modèles"]`, `addopts = "-m 'not gpu'"`.
- [ ] **Étape 4 : `uv sync`.** Attendu : `.venv` créé et `uv.lock` écrit. `uv run python -c "import torch; print(torch.__version__, torch.cuda.is_available())"` affiche `2.5.1+cu124 True` sur le poste de développement.
- [ ] **Étape 5 : écrire le test de la règle de dépendance.**

```python
# test_regle_dependances.py
INTERDITS = ("torch", "transformers", "fastapi", "PIL", "model_extractor.adaptateurs")

def test_le_domaine_n_importe_rien_de_technique():
    # parcourt domaine/*.py avec ast, collecte Import et ImportFrom
    violations = imports_interdits(DOSSIER_DOMAINE, INTERDITS)
    assert violations == []
```

- [ ] **Étape 6 : `uv run pytest`.** Attendu : 1 test passé, car le dossier `domaine/` est encore vide et le parcours ne trouve rien.
- [ ] **Étape 7 : point d'arrêt.** Montrer à l'utilisateur les fichiers créés. Ne pas committer sans son accord.

---

### Tâche 1 : Types du domaine, ports et composition image + masque

**Notions :** `dataclass(frozen=True)` et `Enum`, tableaux `numpy` (forme, `dtype`, empilement de canaux avec `np.dstack`), `typing.Protocol` pour décrire un port sans héritage, exceptions métier.

**Fichiers :**
- Créer : `domaine/types.py`, `domaine/image.py`, `ports.py`
- Test : `tests/unitaires/test_image.py`

**Interfaces :**
- Produit :
  - `class Profil(Enum)` : `FILAMENT`, `RESINE`, avec une propriété `seuil_fin_mm` qui vaut 1.2 ou 0.5.
  - `class FormeSocle(Enum)` : `DISQUE`, `RECTANGLE`, `HEXAGONE`.
  - `@dataclass(frozen=True) class Socle` : `forme: FormeSocle`, `largeur_mm: float` (diamètre, largeur, ou distance entre côtés opposés), `profondeur_mm: float | None` (rectangle seulement), `rayon_coins_mm: float = 2.0`, `epaisseur_mm: float = 3.0`, `chanfrein: bool = True`, `libelle: str = ""`.
  - `class Axe(Enum)` : `X`, `Y`, `Z`.
  - `@dataclass(frozen=True) class OptionsImpression` : `hauteur_mm: float = 100.0`, `profil: Profil = Profil.FILAMENT`, `quarts_de_tour: tuple[Axe, ...] = ()`, `coupe_a_plat: bool = False`, `socle: Socle | None = None`, `reparer: bool = True`.
  - `@dataclass(frozen=True) class Conformite` : `conforme: bool`, `depassement_mm: float`.
  - `@dataclass(frozen=True) class Rapport` : `etanche: bool`, `dimensions_mm: tuple[float, float, float]`, `nb_triangles: int`, `zones_fines: int`, `conformite_socle: Conformite | None`.
  - `@dataclass class ResultatImpression` : `maillage: trimesh.Trimesh`, `faces_fines: np.ndarray` (booléens, un par face), `rapport: Rapport`.
  - `class FormatExport(Enum)` : `STL`, `TROIS_MF`, `GLB`.
  - `class MasqueVide(ValueError)`, `class SocleNonConforme(ValueError)`.
  - `composer_rgba(photo: np.ndarray, masque: np.ndarray) -> np.ndarray` : photo `H×W×3 uint8`, masque `H×W uint8` (0 = fond, 255 = objet), résultat `H×W×4 uint8` dont le canal alpha est le masque. Lève `ValueError` si les tailles diffèrent, et `MasqueVide` si `masque.max() < 128`.
  - Dans `ports.py`, des `typing.Protocol` :
    - `Detoureur.detourer(photo: np.ndarray) -> np.ndarray` (masque) ;
    - `Generateur3D.generer(image_rgba: np.ndarray, signaler: Callable[[str], None]) -> trimesh.Trimesh` ;
    - `Exporteur.exporter(maillage: trimesh.Trimesh, format: FormatExport, chemin: Path) -> None` ;
    - `InfoGPU.lire() -> EtatGPU`, avec `@dataclass(frozen=True) EtatGPU(disponible: bool, nom: str | None, vram_go: float | None, pilote: str | None)` défini dans `types.py`.

- [ ] **Étape 1 : écrire les tests qui échouent.**

```python
def test_composer_rgba_met_le_masque_en_alpha():
    photo = np.full((4, 4, 3), 200, np.uint8)
    masque = np.zeros((4, 4), np.uint8); masque[1:3, 1:3] = 255
    rgba = composer_rgba(photo, masque)
    assert rgba.shape == (4, 4, 4)
    assert (rgba[..., 3] == masque).all()
    assert (rgba[..., :3] == 200).all()

def test_composer_rgba_refuse_un_masque_vide():
    with pytest.raises(MasqueVide):
        composer_rgba(np.zeros((4, 4, 3), np.uint8), np.zeros((4, 4), np.uint8))

def test_composer_rgba_refuse_des_tailles_differentes():
    with pytest.raises(ValueError):
        composer_rgba(np.zeros((4, 4, 3), np.uint8), np.full((5, 4), 255, np.uint8))

def test_seuils_des_profils():
    assert Profil.FILAMENT.seuil_fin_mm == 1.2
    assert Profil.RESINE.seuil_fin_mm == 0.5
```

- [ ] **Étape 2 :** `uv run pytest tests/unitaires/test_image.py`. Attendu : ÉCHEC, erreur d'import.
- [ ] **Étape 3 :** implémenter les types, `composer_rgba` et `ports.py` selon les interfaces ci-dessus.
- [ ] **Étape 4 :** `uv run pytest`. Attendu : tout passe, règle de dépendance comprise.
- [ ] **Étape 5 : point d'arrêt de relecture.**

---

### Tâche 2 : Construction des socles

**Notions :** géométrie 2D (sections, décalage de contour), extrusion 3D avec `manifold3d`, maillage « étanche » (*watertight*), bibliothèque `shapely`.

**Fichiers :**
- Créer : `domaine/socles.py`
- Test : `tests/unitaires/test_socles.py`

**Interfaces :**
- Consomme : `Socle`, `FormeSocle` (tâche 1).
- Produit :
  - `construire_socle(socle: Socle) -> trimesh.Trimesh` : socle étanche, centré en X/Y sur l'origine, face inférieure en Z = 0, face supérieure en Z = `epaisseur_mm`.
  - `contour_superieur(socle: Socle) -> shapely.Polygon` : la face supérieure plane, chanfrein déduit, centrée sur l'origine. Elle sert à la conformité (tâche 4).

**Approche :** une section 2D de la forme (sur 64 segments pour le disque), extrudée avec `manifold3d`.
- Le **disque** est un cercle de rayon `largeur/2`.
- L'**hexagone** a six sommets, avec `largeur_mm` comme distance entre deux côtés opposés ; le rayon aux sommets vaut `largeur / √3`.
- Le **rectangle** est un carré `(largeur − 2r) × (profondeur − 2r)` élargi de `r` avec des jointures rondes.
- **Chanfrein** : sa taille `c = min(1.0, epaisseur/2)` mm. On extrude sur `epaisseur − c`, puis on ajoute une tranche de hauteur `c` dont le dessus est réduit de `c` sur chaque bord (`scale_top`, calculé par axe pour le rectangle).
- Les noms exacts de l'API `manifold3d` (`CrossSection.circle`, `.offset`, `extrude`) dépendent de la version : vérifier avec la version verrouillée dans `uv.lock`, puis convertir en `trimesh.Trimesh` par `to_mesh()`.

- [ ] **Étape 1 : écrire les tests qui échouent.**

```python
@pytest.mark.parametrize("socle", [
    Socle(FormeSocle.DISQUE, 32.0, None),
    Socle(FormeSocle.HEXAGONE, 40.0, None),
    Socle(FormeSocle.RECTANGLE, 50.0, 30.0, rayon_coins_mm=3.0),
])
def test_socle_etanche_et_pose_sur_le_plateau(socle):
    m = construire_socle(socle)
    assert m.is_watertight
    assert m.bounds[0][2] == pytest.approx(0, abs=1e-6)
    assert m.bounds[1][2] == pytest.approx(socle.epaisseur_mm, abs=1e-6)

def test_disque_32_a_le_bon_diametre():
    m = construire_socle(Socle(FormeSocle.DISQUE, 32.0, None, chanfrein=False))
    assert m.extents[0] == pytest.approx(32.0, abs=0.1)

def test_hexagone_40_mesure_40_entre_cotes_opposes():
    m = construire_socle(Socle(FormeSocle.HEXAGONE, 40.0, None, chanfrein=False))
    assert min(m.extents[0], m.extents[1]) == pytest.approx(40.0, abs=0.1)

def test_le_chanfrein_reduit_le_dessus_de_1_mm_par_bord():
    s = Socle(FormeSocle.DISQUE, 32.0, None, epaisseur_mm=3.0, chanfrein=True)
    assert contour_superieur(s).bounds[2] == pytest.approx(15.0, abs=0.1)  # rayon 16 − 1
```

- [ ] **Étape 2 :** lancer les tests. Attendu : ÉCHEC.
- [ ] **Étape 3 :** implémenter `construire_socle` et `contour_superieur`.
- [ ] **Étape 4 :** `uv run pytest`. Attendu : tout passe.
- [ ] **Étape 5 : point d'arrêt de relecture.**

---

### Tâche 3 : Orientation, mise à l'échelle, réparation, coupe à plat

**Notions :** matrices de transformation 4×4 (`trimesh.transformations.rotation_matrix`), boîte englobante (`bounds`, `extents`), composantes connexes (`split`), réparation de maillage, coupe par un plan.

**Fichiers :**
- Créer : `domaine/impression.py`
- Test : `tests/unitaires/test_impression.py`

**Interfaces :**
- Consomme : `OptionsImpression`, `Axe` (tâche 1).
- Produit :
  - `orienter(m: trimesh.Trimesh, quarts: tuple[Axe, ...]) -> trimesh.Trimesh` : applique chaque quart de tour (+90°, dans l'ordre), puis pose le modèle sur Z = 0 et le centre en X/Y.
  - `reparer(m: trimesh.Trimesh) -> trimesh.Trimesh` : fusionne les sommets, supprime les faces dégénérées et les sommets inutilisés, corrige les normales, bouche les trous, et **supprime les composantes dont le volume (ou l'aire, si une pièce n'est pas fermée) est inférieur à 1 % de celui de la plus grande**.
  - `mettre_a_l_echelle(m: trimesh.Trimesh, hauteur_mm: float, socle: Socle | None) -> trimesh.Trimesh` : facteur `s = min(H/dx, H/dy, H_fig/dz)`, avec `H_fig = H − epaisseur + 1` si un socle est présent et `H_fig = H` sinon. Le résultat final, socle compris, a donc sa plus grande dimension égale à `H`.
  - `couper_a_plat(m: trimesh.Trimesh, hauteur_coupe_mm: float = 0.5) -> trimesh.Trimesh` : coupe sous le plan `Z = zmin + 0.5`, avec `trimesh.intersections.slice_mesh_plane(..., cap=True)`, puis repose le modèle sur Z = 0.

- [ ] **Étape 1 : écrire les tests qui échouent.**

```python
def test_un_quart_de_tour_sur_x_couche_un_pave_debout():
    pave = trimesh.creation.box((10, 20, 40))
    m = orienter(pave, (Axe.X,))
    assert m.extents == pytest.approx((10, 40, 20))
    assert m.bounds[0][2] == pytest.approx(0)

def test_echelle_sans_socle_plus_grande_dimension_egale_hauteur():
    m = mettre_a_l_echelle(trimesh.creation.box((1, 2, 4)), 100.0, None)
    assert max(m.extents) == pytest.approx(100.0)

def test_echelle_avec_socle_tient_compte_epaisseur_et_enfoncement():
    socle = Socle(FormeSocle.DISQUE, 40.0, None, epaisseur_mm=3.0)
    m = mettre_a_l_echelle(trimesh.creation.box((1, 1, 4)), 100.0, socle)
    assert m.extents[2] == pytest.approx(98.0)   # 100 − 3 + 1

def test_reparer_supprime_les_debris_flottants():
    principal = trimesh.creation.box((20, 20, 20))
    debris = trimesh.creation.box((1, 1, 1)); debris.apply_translation((40, 0, 0))
    m = reparer(trimesh.util.concatenate([principal, debris]))
    assert len(m.split(only_watertight=False)) == 1
    assert m.is_watertight

def test_couper_a_plat_donne_un_dessous_plan_et_etanche():
    sphere = trimesh.creation.icosphere(subdivisions=3, radius=10)
    m = couper_a_plat(orienter(sphere, ()))
    assert m.is_watertight
    dessous = m.vertices[np.isclose(m.vertices[:, 2], 0, atol=1e-6)]
    assert len(dessous) >= 3
```

- [ ] **Étape 2 :** lancer les tests. Attendu : ÉCHEC.
- [ ] **Étape 3 :** implémenter les quatre fonctions.
- [ ] **Étape 4 :** `uv run pytest`. Attendu : tout passe.
- [ ] **Étape 5 : point d'arrêt de relecture.**

---

### Tâche 4 : Conformité au socle et soudure

**Notions :** section d'un maillage par un plan, passage 3D → 2D (`to_planar` et sa matrice), opérations booléennes 3D (union), inclusion et distance entre polygones avec `shapely`.

**Fichiers :**
- Modifier : `domaine/socles.py`
- Test : `tests/unitaires/test_conformite.py`

**Interfaces :**
- Consomme : `construire_socle`, `contour_superieur` (tâche 2), `Conformite` (tâche 1).
- Produit :
  - `empreinte_au_sol(m: trimesh.Trimesh, hauteur_mm: float = 0.5) -> shapely.MultiPolygon` : la section du modèle au plan `Z = zmin + 0.5`, avec **tous** ses polygones, par `m.section(...)`, `to_planar()` et `polygons_full`. Les coordonnées sont en X/Y du monde, pas dans le repère local renvoyé par `to_planar` : appliquer la transformation renvoyée.
  - `verifier_conformite(m: trimesh.Trimesh, socle: Socle, marge_mm: float = 1.0) -> Conformite` : la zone utile est `contour_superieur(socle).buffer(-marge_mm)`. Conforme si l'empreinte est entièrement dans cette zone. Sinon, `depassement_mm` est la plus grande distance entre un sommet de l'empreinte et la zone utile, arrondie à 0,1 mm.
  - `souder_sur_socle(m: trimesh.Trimesh, socle: Socle, enfoncement_mm: float = 1.0) -> trimesh.Trimesh` : place le modèle centré en X/Y, avec sa base en `Z = epaisseur − enfoncement`, puis fait l'union booléenne avec le socle (`trimesh.boolean.union(..., engine="manifold")`). Lève `SocleNonConforme` si `verifier_conformite` n'est pas conforme.

- [ ] **Étape 1 : écrire les tests qui échouent.**

```python
def cylindre(rayon, hauteur=20):
    c = trimesh.creation.cylinder(radius=rayon, height=hauteur)
    c.apply_translation((0, 0, hauteur / 2)); return c

DISQUE_32 = Socle(FormeSocle.DISQUE, 32.0, None, epaisseur_mm=3.0, chanfrein=True)

def test_figurine_etroite_conforme():
    assert verifier_conformite(cylindre(10), DISQUE_32).conforme

def test_figurine_trop_large_non_conforme_avec_depassement():
    # zone utile : rayon 16 − 1 (chanfrein) − 1 (marge) = 14
    c = verifier_conformite(cylindre(17), DISQUE_32)
    assert not c.conforme
    assert c.depassement_mm == pytest.approx(3.0, abs=0.2)

def test_deux_pieds_sont_tous_les_deux_verifies():
    gauche = cylindre(3); gauche.apply_translation((-8, 0, 0))
    droit = cylindre(3); droit.apply_translation((12, 0, 0))   # bord à 15 > 14
    c = verifier_conformite(trimesh.util.concatenate([gauche, droit]), DISQUE_32)
    assert not c.conforme

def test_un_bras_qui_depasse_en_hauteur_est_accepte():
    corps = cylindre(5, 30)
    bras = trimesh.creation.box((40, 4, 4)); bras.apply_translation((15, 0, 25))
    assert verifier_conformite(trimesh.util.concatenate([corps, bras]), DISQUE_32).conforme

def test_soudure_donne_un_seul_maillage_etanche():
    m = souder_sur_socle(cylindre(10), DISQUE_32)
    assert m.is_watertight and len(m.split()) == 1
    assert m.bounds[0][2] == pytest.approx(0)

def test_soudure_refuse_un_socle_non_conforme():
    with pytest.raises(SocleNonConforme):
        souder_sur_socle(cylindre(17), DISQUE_32)
```

- [ ] **Étape 2 :** lancer les tests. Attendu : ÉCHEC.
- [ ] **Étape 3 :** implémenter les trois fonctions.
- [ ] **Étape 4 :** `uv run pytest`. Attendu : tout passe.
- [ ] **Étape 5 : point d'arrêt de relecture.**

---

### Tâche 5 : Parties fines, rapport et chaîne de préparation complète

**Notions :** lancer de rayons (*ray casting*), normales de faces, graphe d'adjacence des faces, composition de fonctions en chaîne de traitement.

**Fichiers :**
- Créer : `domaine/parties_fines.py`, `domaine/rapport.py`
- Modifier : `domaine/impression.py`
- Test : `tests/unitaires/test_preparation.py`

**Interfaces :**
- Consomme : tâches 1 à 4.
- Produit :
  - `detecter_faces_fines(m: trimesh.Trimesh, seuil_mm: float) -> np.ndarray` (booléens, un par face).
  - `compter_zones(m: trimesh.Trimesh, faces: np.ndarray) -> int` : nombre de groupes de faces fines **adjacentes**, avec `trimesh.graph.connected_components` sur `m.face_adjacency` restreint aux faces marquées.
  - `etablir_rapport(m, faces_fines, conformite) -> Rapport`.
  - `preparer_impression(m: trimesh.Trimesh, options: OptionsImpression) -> ResultatImpression`. Ordre : `reparer` (si `options.reparer`), puis `orienter`, puis `mettre_a_l_echelle`, puis `couper_a_plat` si `coupe_a_plat`. Avec un socle : `verifier_conformite`, puis `souder_sur_socle` **seulement si c'est conforme**. Si ce n'est pas conforme, le maillage renvoyé est la figurine posée sur le socle **sans union** (concaténation), pour l'aperçu, et le rapport porte la non-conformité. Enfin, `detecter_faces_fines` et `etablir_rapport`.

**Algorithme de détection des faces fines (épaisseur locale) :** pour chaque face, partir du centre décalé de 0,01 mm vers l'intérieur et lancer un rayon selon **−normale** (`m.ray.intersects_location`, avec `embree` s'il est disponible, sinon le moteur par défaut). La distance au premier point touché est l'épaisseur locale. La face est fine si cette épaisseur est inférieure au seuil. Au-delà de 200 000 faces, travailler sur un maillage simplifié (`simplify_quadric_decimation`) et reporter le résultat par plus proche voisin.

- [ ] **Étape 1 : écrire les tests qui échouent.**

```python
def test_plaque_de_0_8_mm_fine_en_filament_pas_en_resine():
    plaque = trimesh.creation.box((20, 20, 0.8))
    assert detecter_faces_fines(plaque, Profil.FILAMENT.seuil_fin_mm).any()
    assert not detecter_faces_fines(plaque, Profil.RESINE.seuil_fin_mm).any()

def test_deux_tiges_fines_separees_font_deux_zones():
    base = trimesh.creation.box((30, 30, 10)); base.apply_translation((0, 0, 5))
    t1 = trimesh.creation.cylinder(radius=0.4, height=10); t1.apply_translation((-8, 0, 15))
    t2 = trimesh.creation.cylinder(radius=0.4, height=10); t2.apply_translation((8, 0, 15))
    m = trimesh.util.concatenate([base, t1, t2])
    assert compter_zones(m, detecter_faces_fines(m, 1.2)) == 2

def test_preparer_avec_socle_conforme():
    opts = OptionsImpression(hauteur_mm=60, socle=Socle(FormeSocle.DISQUE, 40.0, None))
    r = preparer_impression(trimesh.creation.cylinder(radius=5, height=30), opts)
    assert r.rapport.conformite_socle.conforme
    assert r.rapport.etanche
    assert max(r.rapport.dimensions_mm) == pytest.approx(60, abs=0.2)

def test_preparer_avec_socle_trop_petit_renvoie_un_apercu_non_conforme():
    opts = OptionsImpression(hauteur_mm=60, socle=Socle(FormeSocle.DISQUE, 25.0, None))
    r = preparer_impression(trimesh.creation.cylinder(radius=20, height=10), opts)
    assert not r.rapport.conformite_socle.conforme
    assert r.rapport.conformite_socle.depassement_mm > 0

def test_preparer_sans_socle_n_a_pas_de_conformite():
    r = preparer_impression(trimesh.creation.box((10, 10, 10)), OptionsImpression())
    assert r.rapport.conformite_socle is None
```

- [ ] **Étape 2 :** lancer les tests. Attendu : ÉCHEC.
- [ ] **Étape 3 :** implémenter.
- [ ] **Étape 4 :** `uv run pytest`. Attendu : tout passe, règle de dépendance comprise.
- [ ] **Étape 5 : point d'arrêt de relecture.**

---

### Tâche 6 : Adaptateur d'export (STL, 3MF, GLB)

**Notions :** formats STL (binaire), 3MF et GLB, écriture de fichiers par `pathlib` et encodage des chemins sous Windows, tests paramétrés (`pytest.mark.parametrize`).

**Fichiers :**
- Créer : `adaptateurs/sortants/export_trimesh.py`
- Test : `tests/unitaires/test_export.py`

**Interfaces :**
- Consomme : port `Exporteur`, `FormatExport` (tâche 1).
- Produit :
  - `class ExporteurTrimesh` avec `exporter(maillage, format, chemin) -> None`. L'écriture passe par `chemin.write_bytes(maillage.export(file_type=...))`, jamais par une chaîne de chemin transmise à une bibliothèque native. Le STL est **binaire**. Le GLB garde les couleurs par sommet.
  - `exporter_octets(maillage, format) -> bytes`, utilisé par l'API.

- [ ] **Étape 1 : écrire les tests qui échouent.**

```python
@pytest.mark.parametrize("fmt", list(FormatExport))
def test_aller_retour_conserve_la_geometrie(tmp_path, fmt):
    cube = trimesh.creation.box((10, 20, 30))
    chemin = tmp_path / f"cube.{EXTENSIONS[fmt]}"
    ExporteurTrimesh().exporter(cube, fmt, chemin)
    relu = trimesh.load(chemin, force="mesh")
    assert relu.extents == pytest.approx((10, 20, 30), abs=1e-3)

def test_chemin_avec_accents_et_espaces(tmp_path):
    dossier = tmp_path / "Élodie" / "Mes impressions"; dossier.mkdir(parents=True)
    ExporteurTrimesh().exporter(trimesh.creation.box((1, 1, 1)), FormatExport.STL, dossier / "dé à coudre.stl")
    assert (dossier / "dé à coudre.stl").stat().st_size > 0
```

- [ ] **Étapes 2 à 4 :** échec, implémentation, succès (`uv run pytest`).
- [ ] **Étape 5 : point d'arrêt de relecture.**

---

### Tâche 7 : Adaptateur d'information GPU

**Notions :** lancer un programme externe avec `subprocess` (délai maximal, erreurs), lecture d'une sortie CSV, `monkeypatch` pour simuler un environnement dans les tests.

**Fichiers :**
- Créer : `adaptateurs/sortants/gpu_nvidia.py`
- Test : `tests/unitaires/test_gpu_nvidia.py`

**Interfaces :**
- Consomme : port `InfoGPU`, `EtatGPU` (tâche 1).
- Produit :
  - `lire_nvidia_smi(sortie: str) -> EtatGPU` : lit la sortie de `nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader,nounits` (première ligne seulement, VRAM en Mio convertie en Go, arrondie à 0,1).
  - `class InfoGPUNvidia` avec `lire() -> EtatGPU` : lance `nvidia-smi` (délai maximal de 5 s). Si l'outil est absent ou échoue, renvoie `EtatGPU(False, None, None, None)`. Sinon, `disponible` vaut `torch.cuda.is_available()`, importé dans la méthode.

- [ ] **Étape 1 : écrire les tests qui échouent.**

```python
def test_lecture_sortie_nvidia_smi():
    e = lire_nvidia_smi("NVIDIA GeForce RTX 4070 Ti, 12282, 566.36\n")
    assert e.nom == "NVIDIA GeForce RTX 4070 Ti"
    assert e.vram_go == pytest.approx(12.0, abs=0.1)
    assert e.pilote == "566.36"

def test_nvidia_smi_absent(monkeypatch):
    monkeypatch.setattr("shutil.which", lambda _: None)
    assert InfoGPUNvidia().lire() == EtatGPU(False, None, None, None)
```

- [ ] **Étapes 2 à 4 :** échec, implémentation, succès.
- [ ] **Étape 5 : point d'arrêt de relecture.**

---

### Tâche 8 : Lecture des photos et adaptateur BiRefNet

**Notions :** `Pillow` et métadonnées EXIF, inférence PyTorch (`torch.no_grad`, `.to(device)`, demi-précision `half()`), normalisation d'images, `transformers` avec `trust_remote_code` et ses risques, mémoire GPU (`empty_cache`).

**Fichiers :**
- Créer : `adaptateurs/entrants/images.py`, `adaptateurs/sortants/birefnet.py`
- Test : `tests/unitaires/test_images.py`, `tests/integration/test_birefnet.py`

**Interfaces :**
- Produit :
  - `charger_photo(octets: bytes, cote_max: int = 2048) -> np.ndarray` : `PIL.ImageOps.exif_transpose`, conversion en RGB (les PNG avec transparence sont aplatis sur fond blanc), réduction pour que le grand côté fasse au plus `cote_max`, sortie `H×W×3 uint8`.
  - `masque_en_png(masque) -> bytes` et `png_en_masque(octets) -> np.ndarray` (niveaux de gris, 0 à 255).
  - `class DetoureurBiRefNet` avec `charger(device: str) -> None`, `decharger() -> None` et `detourer(photo) -> masque`. Modèle `AutoModelForImageSegmentation.from_pretrained("ZhengPeng7/BiRefNet", trust_remote_code=True, revision=<hash épinglé>)` en fp16 sur CUDA. Entrée redimensionnée en 1024 × 1024 et normalisée ImageNet (moyennes 0.485/0.456/0.406, écarts-types 0.229/0.224/0.225). Sortie : `sigmoid` de la dernière carte, remise à la taille de la photo, puis multipliée par 255. `decharger` supprime le modèle et appelle `torch.cuda.empty_cache()`.
  - **Sécurité :** `trust_remote_code` exécute le code du dépôt Hugging Face. C'est pourquoi la révision est épinglée. Lire `birefnet.py` dans le dépôt à cette révision avant de l'épingler.

- [ ] **Étape 1 : écrire les tests qui échouent.**

```python
def test_photo_tournee_par_exif_est_redressee():
    octets = jpeg_avec_exif_orientation(largeur=40, hauteur=20, orientation=6)  # 90° horaire
    assert charger_photo(octets).shape == (40, 20, 3)

def test_grande_photo_reduite_a_2048():
    octets = jpeg_uni(6000, 4000)
    assert max(charger_photo(octets).shape[:2]) == 2048

def test_aller_retour_masque_png():
    m = np.random.default_rng(0).integers(0, 256, (30, 40), dtype=np.uint8)
    assert (png_en_masque(masque_en_png(m)) == m).all()

@pytest.mark.gpu
def test_birefnet_detoure_un_objet_sur_fond_uni():
    photo = image_synthetique_disque_rouge_sur_fond_blanc(512)
    d = DetoureurBiRefNet(); d.charger("cuda")
    masque = d.detourer(photo)
    assert masque.shape == photo.shape[:2]
    assert masque[256, 256] > 200 and masque[5, 5] < 50
```

- [ ] **Étapes 2 à 4 :** échec, implémentation, `uv run pytest` puis `uv run pytest -m gpu tests/integration/test_birefnet.py`. Attendu : tout passe.
- [ ] **Étape 5 : point d'arrêt de relecture.**

---

### Tâche 9 : Intégration de TripoSR et adaptateur

**Notions :** intégrer du code tiers sous licence MIT (*vendoring*), lire le code d'un modèle de recherche, algorithme *marching cubes*, prétraitement d'image propre à un modèle, repères 3D (axe vertical).

**Fichiers :**
- Créer : `vendor/tsr/` (copie du dossier `tsr/` du dépôt `VAST-AI-Research/TripoSR`, à un commit noté dans `vendor/tsr/PROVENANCE.md`, avec son `LICENSE` MIT), `adaptateurs/sortants/triposr.py`
- Modifier : `vendor/tsr/models/isosurface.py`
- Test : `tests/integration/test_triposr.py`

**Interfaces :**
- Consomme : port `Generateur3D` (tâche 1).
- Produit : `class GenerateurTripoSR` avec `charger(device: str) -> None`, `decharger() -> None` et `generer(image_rgba, signaler) -> trimesh.Trimesh`. Le maillage a des couleurs par sommet, Z vers le haut, et une taille quelconque (l'échelle est faite par le domaine).

**Décisions :**
- `torchmcubes` (extension CUDA à compiler) est **remplacé** dans `isosurface.py` par `skimage.measure.marching_cubes`, qui tourne sur le processeur avec la grille de densité ramenée sur le CPU. Le reste de `tsr` est inchangé, et la modification est notée dans `PROVENANCE.md`.
- `vendor/` est ajouté au `sys.path` par l'adaptateur seulement. Le domaine ne le voit pas.
- **Prétraitement** (reprend la logique de `tsr.utils.resize_foreground` sans importer `rembg`) : recadrer l'objet selon l'alpha, ajouter une marge pour que l'objet occupe **85 %** du cadre, placer sur fond **gris 0,5** pondéré par l'alpha, puis redimensionner en **512 × 512**.
- Appel : `TSR.from_pretrained("stabilityai/TripoSR", config_name="config.yaml", weight_name="model.ckpt", revision=<hash épinglé>)`, puis `renderer.set_chunk_size(8192)` et `model(image, device)` pour obtenir les `scene_codes`. On en extrait le maillage avec `has_vertex_color=True` et une résolution de **256**.
- `signaler` est appelé avec `"preparation"`, puis `"reconstruction"`, puis `"maillage"`.
- **Orientation :** appliquer une rotation constante pour passer du repère TripoSR à Z vers le haut. La valeur se détermine à l'étape 3 ci-dessous, sur une photo de mug, et se note en commentaire.

- [ ] **Étape 1 : écrire le test d'intégration qui échoue.**

```python
@pytest.mark.gpu
def test_triposr_produit_un_maillage_colore_debout():
    rgba = charger_rgba_test("photos-test/01-objet-simple.png")  # tâche 12, ou image de mug du dépôt TripoSR
    etapes = []
    g = GenerateurTripoSR(); g.charger("cuda")
    m = g.generer(rgba, etapes.append)
    assert len(m.faces) > 1000
    assert m.visual.kind == "vertex"
    assert etapes == ["preparation", "reconstruction", "maillage"]
    assert m.extents[2] == max(m.extents)  # un mug debout est plus haut que large
```

- [ ] **Étape 2 :** `uv run pytest -m gpu tests/integration/test_triposr.py`. Attendu : ÉCHEC.
- [ ] **Étape 3 :** intégrer `tsr`, remplacer `torchmcubes`, écrire l'adaptateur. Exporter le résultat en GLB, l'ouvrir dans la visionneuse 3D de Windows et vérifier que l'objet est debout. Corriger la rotation constante si besoin.
- [ ] **Étape 4 :** relancer. Attendu : tout passe. Noter le temps de génération (cible : moins de 10 s sur la RTX 4070 Ti).
- [ ] **Étape 5 : point d'arrêt de relecture.**

---

### Tâche 10 : Processus de travail GPU (un modèle à la fois, étapes, annulation)

**Notions :** `multiprocessing` sous Windows (démarrage `spawn`, objets sérialisables), files et tubes de communication entre processus, cycle de vie d'un processus (lancer, surveiller, tuer), machine à états d'une tâche.

**Fichiers :**
- Créer : `travailleur.py`
- Test : `tests/unitaires/test_travailleur.py`

**Interfaces :**
- Consomme : ports `Detoureur` et `Generateur3D`, `composer_rgba` (tâche 1).
- Produit :
  - `class Travailleur` avec :
    - `__init__(fabrique: Callable[[], tuple[Detoureur, Generateur3D]])` : la fabrique est appelée **dans le processus enfant**. Elle doit être importable (pas de lambda), à cause du démarrage `spawn` de Windows.
    - `detourer(photo) -> np.ndarray` (bloquant) ;
    - `lancer_generation(photo, masque) -> str` (identifiant de tâche) : lève `MasqueVide` immédiatement si le masque est vide, et `GenerationEnCours` si une génération tourne déjà ;
    - `etat(id) -> EtatTache` (`statut` parmi `en_attente`, `en_cours`, `terminee`, `annulee`, `erreur` ; `etape: str | None` ; `erreur: str | None`) ;
    - `resultat(id) -> trimesh.Trimesh` ;
    - `annuler(id) -> None` : tue le processus enfant. Le suivant est relancé à la demande suivante, et les poids sont rechargés ;
    - `arreter() -> None`.
  - Dans l'enfant : avant d'utiliser un modèle, décharger l'autre, de sorte qu'**un seul soit chargé à la fois**. Communication par `multiprocessing` (contexte `spawn`), avec des messages `("etape", nom)`, `("resultat", octets_glb)` et `("erreur", texte)`.

- [ ] **Étape 1 : écrire les tests qui échouent**, avec des faux adaptateurs (`tests/unitaires/faux.py` : `FauxDetoureur` qui renvoie un masque plein, `FauxGenerateur` qui renvoie un cube après `time.sleep(param)` en signalant les trois étapes, et une `fabrique_faux()` importable).

```python
def test_generation_complete_avec_faux_moteurs():
    t = Travailleur(fabrique_faux)
    id_ = t.lancer_generation(PHOTO_4x4, MASQUE_PLEIN)
    attendre(lambda: t.etat(id_).statut == "terminee", timeout=20)
    assert t.resultat(id_).is_watertight

def test_masque_vide_refuse_sans_lancer():
    with pytest.raises(MasqueVide):
        Travailleur(fabrique_faux).lancer_generation(PHOTO_4x4, MASQUE_VIDE)

def test_deuxieme_generation_pendant_la_premiere_refusee():
    t = Travailleur(fabrique_faux_lente)
    t.lancer_generation(PHOTO_4x4, MASQUE_PLEIN)
    with pytest.raises(GenerationEnCours):
        t.lancer_generation(PHOTO_4x4, MASQUE_PLEIN)

def test_annulation_puis_nouvelle_generation():
    t = Travailleur(fabrique_faux_lente)
    id1 = t.lancer_generation(PHOTO_4x4, MASQUE_PLEIN)
    t.annuler(id1)
    assert t.etat(id1).statut == "annulee"
    id2 = t.lancer_generation(PHOTO_4x4, MASQUE_PLEIN)
    attendre(lambda: t.etat(id2).statut in ("en_cours", "terminee"), timeout=20)
```

- [ ] **Étapes 2 à 4 :** échec, implémentation, succès.
- [ ] **Étape 5 : point d'arrêt de relecture.**

---

### Tâche 11 : API HTTP (FastAPI)

**Notions :** FastAPI (routes, modèles Pydantic, envoi multipart, réponses binaires, codes HTTP 202/409/422), injection des dépendances par paramètres de fonction, `TestClient`.

**Fichiers :**
- Créer : `adaptateurs/entrants/api.py`
- Test : `tests/unitaires/test_api.py`

**Interfaces :**
- Consomme : `Travailleur` (tâche 10), `preparer_impression`, `construire_socle` (tâches 2 à 5), `exporter_octets` (tâche 6), `InfoGPU` (tâche 7), `charger_photo`, `png_en_masque`, `masque_en_png` (tâche 8).
- Produit : `creer_app(travailleur: Travailleur, info_gpu: InfoGPU) -> FastAPI`, avec les routes suivantes. Les options d'impression sont en JSON et reprennent les champs de `OptionsImpression` et `Socle`, les énumérations en minuscules (`"filament"`, `"disque"`, `"x"`).

| Méthode et route | Entrée | Sortie |
|---|---|---|
| `GET /etat` | — | `{"version", "gpu": EtatGPU}` |
| `POST /detourage` | multipart `photo` | PNG du masque |
| `POST /generations` | multipart `photo`, `masque` (PNG) | `202 {"id"}` ; `422 {"detail": "masque vide"}` ; `409 {"detail": "génération déjà en cours"}` |
| `GET /generations/{id}` | — | `{"statut", "etape", "erreur"}` |
| `DELETE /generations/{id}` | — | `204` |
| `GET /generations/{id}/modele.glb` | — | GLB brut (pour le viewer) |
| `POST /generations/{id}/apercu` | JSON options | `{"rapport": Rapport, "glb_base64"}` : faces fines colorées en **#F2994A** |
| `POST /generations/{id}/export?format=stl\|3mf\|glb` | JSON options | fichier ; **`409 {"detail": "socle non conforme", "depassement_mm"}`** si non conforme (STL et 3MF seulement) ; GLB sans socle, jamais bloqué |
| `POST /socles/export?format=stl\|3mf` | JSON `Socle` | fichier |

Le service n'écoute que sur **127.0.0.1**. Le port est passé en argument, et Electron en choisira un libre.

- [ ] **Étape 1 : écrire les tests qui échouent** avec `fastapi.testclient.TestClient`, `Travailleur(fabrique_faux)` et une fausse `InfoGPU`.

```python
def test_generation_puis_export_stl(client):
    id_ = client.post("/generations", files=PHOTO_ET_MASQUE).json()["id"]
    attendre_statut(client, id_, "terminee")
    r = client.post(f"/generations/{id_}/export?format=stl", json={"hauteur_mm": 50})
    assert r.status_code == 200 and len(r.content) > 84

def test_masque_vide_422(client):
    r = client.post("/generations", files=PHOTO_ET_MASQUE_VIDE)
    assert r.status_code == 422 and r.json()["detail"] == "masque vide"

def test_export_bloque_si_socle_non_conforme(client_avec_cube_20mm_genere):
    c, id_ = client_avec_cube_20mm_genere
    opts = {"hauteur_mm": 60, "socle": {"forme": "disque", "largeur_mm": 25}}
    r = c.post(f"/generations/{id_}/export?format=stl", json=opts)
    assert r.status_code == 409 and r.json()["detail"] == "socle non conforme"
    assert c.post(f"/generations/{id_}/export?format=glb", json=opts).status_code == 200

def test_export_socle_seul(client):
    r = client.post("/socles/export?format=stl", json={"forme": "hexagone", "largeur_mm": 40})
    assert r.status_code == 200
```

- [ ] **Étapes 2 à 4 :** échec, implémentation, succès.
- [ ] **Étape 5 : point d'arrêt de relecture.**

---

### Tâche 12 : Câblage, ligne de commande et validation de l'étape 1

**Notions :** racine de composition (le seul endroit qui connaît les adaptateurs concrets), `argparse` et sous-commandes, codes de sortie d'un programme, tests de bout en bout, validation manuelle.

**Fichiers :**
- Créer : `composition.py`, `adaptateurs/entrants/cli.py`, `photos-test/LISEZMOI.md`
- Test : `tests/unitaires/test_cli.py`, `tests/integration/test_bout_en_bout.py`

**Interfaces :**
- Consomme : tout ce qui précède.
- Produit :
  - `composition.fabrique_reelle() -> tuple[DetoureurBiRefNet, GenerateurTripoSR]` (importable, pour le `Travailleur`), `composition.creer_service() -> FastAPI`.
  - CLI `model-extractor`, avec deux sous-commandes :
    - `fabriquer PHOTO --sortie FICHIER [--hauteur 100] [--profil filament|resine] [--socle disque:32] [--coupe-a-plat] [--quart x --quart z]` : détoure, génère, prépare, exporte selon l'extension de `--sortie`, puis affiche le rapport. Le code de sortie vaut **2** si le socle n'est pas conforme, avec un message en français ;
    - `servir --port N` : lance uvicorn sur 127.0.0.1.
  - Formats `--socle` : `disque:D`, `hexagone:D`, `rectangle:LxP`.

- [ ] **Étape 1 : écrire les tests qui échouent.** `test_cli.py` (avec les faux adaptateurs, par injection de la fabrique) : la commande `fabriquer` avec `--socle disque:25` sur un faux cube de 60 mm renvoie le code 2, et le message contient « déborde ». Sans socle, elle écrit un STL non vide.
- [ ] **Étape 2 : demander à l'utilisateur les 5 photos de test** décrites au §8 bis de la conception (objet simple, objet à anse, objet texturé, fond chargé, photo moyenne), à déposer dans `photos-test/` sous les noms `01-objet-simple.jpg` à `05-photo-moyenne.jpg`. `LISEZMOI.md` décrit chaque photo. **Ne pas inventer ces photos.**
- [ ] **Étape 3 : écrire `tests/integration/test_bout_en_bout.py`** (`@pytest.mark.gpu`, paramétré sur les 5 photos) : `fabriquer` sans socle produit un STL étanche selon trimesh.
- [ ] **Étapes 4 et 5 :** implémenter, puis `uv run pytest` et `uv run pytest -m gpu`. Attendu : tout passe.
- [ ] **Étape 6 : validation manuelle** (critère du §8 bis). Pour chaque photo, `uv run model-extractor fabriquer photos-test/0N-….jpg --sortie sorties/0N.stl --socle disque:40`. L'**utilisateur** ouvre les 5 STL dans **PrusaSlicer** et confirme qu'ils se tranchent sans réparation. Noter les temps de génération et les éventuels problèmes dans `docs/` (section historique de la conception ou nouveau fichier `docs/journal.md`).
- [ ] **Étape 7 : point d'arrêt final.** Présenter le bilan de l'étape 1 et attendre l'accord de l'utilisateur avant tout commit.
