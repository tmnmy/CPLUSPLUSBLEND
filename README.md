# C++BLEND

**C++BLEND 2.3.0** relie Blender 5.2 à des scènes C++ Motion Guide sur **Mac Apple Silicon** et **Windows x64**. Modifie un travelling, déplace un personnage ou ajoute un maillage dans Blender. Le pont écrit les corrections dans le projet C++ et actualise la scène ouverte quand le code change.

![Aquarium et étoile de mer exportée depuis Blender](MotionBridgeV2/Controle.png)

## Installation

1. [Télécharge le projet complet 2.3.0](https://github.com/tmnmy/CPLUSPLUSBLEND/archive/refs/tags/v2.3.0.zip) et décompresse-le dans un dossier accessible en écriture. Si tu as cloné ce dépôt, utilise directement ta copie.
2. Installe Blender 5.2 et les outils de ta plateforme indiqués ci-dessous. Le premier import prépare environ 1 Go de caches par exemple.
3. Dans Blender, ouvre **Préférences → Add-ons → Installer depuis le disque**, sélectionne le fichier **MotionBridgeV2/[CPLUSPLUSBLEND-2.3.0.zip](MotionBridgeV2/CPLUSPLUSBLEND-2.3.0.zip)** sans décompresser ce ZIP intérieur. Active **C++BLEND**.
4. Dans la vue 3D, appuie sur **N** et choisis **C++BLEND**. Sélectionne [le film de l’aquarium](cpp-motion-guide/films/aquarium_v2/film.cpp) ou [la variante étoile de mer](cpp-motion-guide/films/aquarium_etoile/film.cpp). Clique sur **Importer le film** et sauvegarde ton .blend.

Le [ZIP de la release](https://github.com/tmnmy/CPLUSPLUSBLEND/releases/tag/v2.3.0) contient uniquement l’extension. Garde le projet complet avec `motion.py` pour compiler et rendre les films.

**Mise à jour depuis la 2.2.1** — Sauvegarde tes scènes et tes sources, puis remplace l’extension et redémarre Blender. Sur Mac, utilise aussi le projet 2.3.0. Pour transférer un film entre machines, copie son dossier complet sous `cpp-motion-guide/films/` sur la nouvelle machine et réimporte son `film.cpp`. Les anciens chemins absolus du .blend et les caches locaux ne sont pas portables.

**Utilise uniquement des projets locaux de confiance.** L’import et la synchronisation compilent et exécutent du C++ et des scripts du projet.

### macOS sur Apple Silicon

Installe les outils de développement Apple avec `xcode-select --install` si nécessaire. Avec [Homebrew](https://brew.sh/), installe Python 3 et FFmpeg avec libx264 et FFprobe. Lance les commandes suivantes depuis la racine du projet après l’installation des outils Apple.

```bash
brew install python ffmpeg
python3 motion.py --check
python3 motion.py aquarium_v2 --info
python3 motion.py aquarium_etoile --frames 1
```

Le lanceur utilise Apple Clang. Il essaie Metal puis passe au CPU si Metal est indisponible. Pour imposer un moteur, ajoute `--renderer cpu` ou `--renderer metal` à la commande vidéo. Pour le faire depuis Blender, lance-le dans le Terminal avec la variable d’environnement `CPLUSPLUSBLEND_RENDERER=cpu` ou `metal`. Le test `--check` vérifie les outils, le rendu d’une image vérifie le moteur.

Blender lancé depuis le Finder recherche aussi les outils dans `/opt/homebrew/bin` et `/usr/local/bin`. Python 3.9 minimum sur Mac. Pour imposer un interpréteur, indique son chemin absolu dans la variable d’environnement `CPLUSPLUSBLEND_PYTHON` avant de lancer Blender.

### Windows x64

Installe Python 3.11 ou plus récent, Zig 0.14.1 et FFmpeg avec libx264 et FFprobe. Les commandes `python`, `zig`, `ffmpeg` et `ffprobe` doivent être accessibles dans le PATH de Blender. Tu peux aussi placer Zig avec son dossier lib dans `Outils/zig/` et les deux exécutables vidéo dans `Outils/`. Le rendu nécessite un GPU Direct3D 11.

## Travailler dans la scène

- Clique sur **Activer la synchro**. En mode Objet, lecture arrêtée, le pont attend que les modifications se stabilisent avant de publier.
- Les corrections de caméra et d’objets sont relatives aux trajectoires C++. La focale est additive. Une correction de +3 mm sur une caméra de 14 mm donne 17 mm.
- Ajoute des maillages avec **Maj+A**. Les nouveaux objets dont le rendu est activé sont exportés sous forme de triangles indexés avec des couleurs unies et des transformations échantillonnées. Les matériaux complexes et les déformations animées ne sont pas transférés. Les modificateurs sont figés à l’image de publication.
- Le retour C++ actualise la scène ouverte. **C++ → Actualiser ici** permet de le déclencher manuellement. En cas de conflit, la synchronisation se suspend. Sauvegarde tes modifications et utilise **Importer une copie séparée** pour comparer.
- **Destination du MP4** définit le dossier de sortie. Laisse le champ vide pour utiliser `cpp-motion-guide/renders/<film>/`. Clique sur **Publier et rendre le MP4**, puis sur **Dossier du dernier rendu**. Les exports sont datés.

Les fichiers `edits.hpp` contiennent les corrections et les objets publiés. Conserve-les avec `film.cpp`, `bridge.hpp` et `assets.hpp`. Pour créer un film compatible, duplique un dossier d’exemple sous un nom court en minuscules. Le pont repose sur les groupes et identifiants déclarés dans `bridge.hpp`. Les fichiers C++ arbitraires ne sont pas pris en charge.

## Commandes PowerShell sous Windows

Depuis la racine du dépôt, pour vérifier la compilation et rendre une vidéo sans ouvrir Blender, exécute ces commandes.

```powershell
python motion.py aquarium_v2 --info
python motion.py aquarium_etoile
```

Pour ouvrir directement la démo avec la synchronisation active après installation du ZIP, utilise cette commande.

```powershell
& "$env:ProgramFiles\Blender Foundation\Blender 5.2\blender.exe" --addons motion_guide_v2 --python .\MotionBridgeV2\ouvrir.py
```

## Tests de synchronisation

Depuis la racine, lance `bash Test.command` sous macOS ou `.\Test.ps1` dans PowerShell sous Windows. Sur Mac, définis `BLENDER` si l’exécutable diffère de `/Applications/Blender.app/Contents/MacOS/Blender`.

Chaque test installe le ZIP dans un profil temporaire et travaille sur une copie de l’aquarium. Il vérifie l’ajout d’une étoile animée, les matériaux, le déplacement du coffre, les modifications de la caméra et du poisson, les mises à jour sans nouvelle scène, la suppression d’objet, les conflits et le rendu de 120 images. Le dossier indiqué au démarrage contient `tests.json`, `result.log` et la vidéo sous `Rendus aquarium/`.

Sous Windows, le test utilise l’interface et les minuteries de Blender. Le [test macOS sur GitHub Actions](https://github.com/tmnmy/CPLUSPLUSBLEND/actions/workflows/aquarium.yml) utilise Blender en arrière-plan et appelle la même fonction de synchronisation sur le thread principal. Il essaie le moteur automatique pour une image et impose le CPU pour le film de cinq secondes.

Pour reconstruire le ZIP après avoir modifié les sources Python, lance `python3 MotionBridgeV2/package_addon.py` ou `python MotionBridgeV2/package_addon.py` sur Windows. Ajoute `--check` pour contrôler son contenu sans le modifier.

## Sources

Le code de l’extension se trouve dans [motion_guide_v2](MotionBridgeV2/motion_guide_v2). Ce nom interne assure la compatibilité avec les scènes V2 existantes.

Le lanceur et les fichiers du moteur inclus dans `cpp-motion-guide` proviennent de [Chase AI, cpp-motion-guide, révision 59217c6](https://github.com/cth9191/cpp-motion-guide/tree/59217c675c8528a8ebcd5c2c71b4d9f5f5cad00d). Leur [licence MIT](cpp-motion-guide/LICENSE) est conservée. Les exécutables de Blender, Python, Zig et FFmpeg ne sont pas distribués ici.
