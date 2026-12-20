# modelExtractor

Application de bureau Windows qui transforme **la photo d'un objet** en **fichier imprimable en 3D**, avec de petits modèles d'IA qui tournent en local sur la carte graphique.

```
Photo  →  Détourage  →  Retouche au pinceau  →  Modèle 3D  →  Export STL / 3MF
          (BiRefNet)                            (TripoSR)      (socle, échelle, réparation)
```

Projet personnel, avec un objectif d'apprentissage : Electron, React et TypeScript, et intégration de modèles Hugging Face dans une application.

## Fonctionnalités prévues (v1)

- Détourage automatique de la photo, puis correction du masque au pinceau (garder / enlever).
- Téléchargement de l'image détourée en PNG transparent.
- Génération d'un modèle 3D et aperçu en rotation libre.
- Export pour l'impression 3D :
  - hauteur réelle en mm, orientation par quarts de tour ;
  - profil Filament ou Résine (seuil des parties trop fines) ;
  - dessous coupé à plat ;
  - socle soudé, choisi parmi ses socles enregistrés, avec blocage si la figurine déborde ;
  - maillage réparé et rapport (étanchéité, dimensions, zones trop fines) ;
  - formats STL, 3MF, et GLB pour l'affichage.
- Section **Socles** : créer et enregistrer ses socles (disque, rectangle, hexagone) avec un libellé et un commentaire, et les imprimer seuls.

## État du projet

| Étape | Contenu | État |
|---|---|---|
| Conception | Besoin, architecture, maquettes | ✅ |
| 1 | Service IA en Python (photo → STL), ligne de commande et API HTTP | En cours |
| 2 | Application Electron + React | À venir |
| 3 | Intégration : Electron lance le service Python | À venir |
| 4 | Installateur, premier lancement, détection du GPU | À venir |

## Configuration requise

- Windows 10 ou 11, 64 bits.
- Carte graphique **NVIDIA** avec au moins **8 Go** de mémoire vidéo et un pilote récent. Les cartes AMD, Intel et les Mac ne sont pas pris en charge.
- Environ 10 Go d'espace disque.
- Une connexion internet au premier lancement, pour télécharger les composants IA.

## Organisation du dépôt

```
modelExtractor/
├─ docs/       conception, plans d'implémentation, maquettes
├─ service/    service IA en Python (étape 1)
└─ app/        application Electron + React (étape 2)
```

Le service Python suit une architecture **hexagonale légère** : un cœur métier sans dépendance technique, et des adaptateurs pour les modèles IA, les fichiers et l'API. Détails dans la conception, section 5 bis.

## Documentation

- [Conception](docs/conception.md) : besoin, choix techniques, parcours, licences.
- [Plan de l'étape 1](docs/superpowers/plans/2026-12-13-etape1-service-ia.md) : service IA, tâche par tâche.
- [Maquettes des écrans](https://claude.ai/artifact/RHD7wLCdKLwVCrrYqQrbzF) : source dans `docs/artefacts/parcours/`.

## Développement

Le service se lance avec [uv](https://docs.astral.sh/uv/), qui installe lui-même les dépendances (dont PyTorch avec CUDA) :

```powershell
cd service
uv sync
uv run pytest            # tests rapides, sans GPU
uv run pytest -m gpu     # tests avec les vrais modèles (carte NVIDIA requise)
```

*Ces commandes seront disponibles une fois la tâche 0 de l'étape 1 terminée.*

## Modèles et licences

| Rôle | Modèle | Licence |
|---|---|---|
| Détourage | [ZhengPeng7/BiRefNet](https://huggingface.co/ZhengPeng7/BiRefNet) | MIT |
| Image → 3D | [stabilityai/TripoSR](https://huggingface.co/stabilityai/TripoSR) | MIT |

Les poids des modèles ne sont pas inclus dans le dépôt : ils sont téléchargés depuis Hugging Face.
