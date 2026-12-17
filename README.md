# C++BLEND

**C++BLEND 2.2.1** relie Blender 5.2 à des scènes C++ Motion Guide sous Windows. Modifie un travelling, déplace un personnage ou ajoute un maillage dans Blender. Le pont écrit les corrections dans le projet C++, puis le moteur Direct3D 11 produit le MP4.

![Aquarium et étoile de mer exportée depuis Blender](MotionBridgeV2/Controle.png)

## Installation sous Windows x64

1. Clone ce dépôt ou décompresse son archive complète dans un dossier accessible en écriture.
2. Installe Blender 5.2, Python 3.11 ou plus récent, Zig 0.14.1 et FFmpeg avec libx264 et FFprobe. Les commandes `python`, `zig`, `ffmpeg` et `ffprobe` doivent être accessibles dans le PATH de Blender. Tu peux aussi placer Zig avec son dossier lib dans `Outils/zig/` et les deux exécutables vidéo dans `Outils/`.
3. Dans Blender, ouvre **Préférences → Add-ons → Installer depuis le disque**, sélectionne [C++BLEND-2.2.1.zip](MotionBridgeV2/C++BLEND-2.2.1.zip), puis active **C++BLEND**.
4. Dans la vue 3D, appuie sur **N** et choisis **C++BLEND**. Sélectionne [le film de l’aquarium](cpp-motion-guide/films/aquarium_v2/film.cpp) ou [la variante étoile de mer](cpp-motion-guide/films/aquarium_etoile/film.cpp). Clique sur **Importer le film**.

Le ZIP contient l’extension. Garde le reste du dépôt pour la compilation. Le premier import prépare environ 1 Go de caches par exemple. Le projet Blender se reconstruit localement. Sauvegarde le .blend après l’import.

**Utilise uniquement des projets locaux de confiance.** L’import et la synchronisation compilent et exécutent du C++ et des scripts du projet.

## Travailler dans la scène

- Clique sur **Activer la synchro**. En mode Objet, lecture arrêtée, le pont attend que les modifications se stabilisent avant de publier.
- Les corrections de caméra et d’objets sont relatives aux trajectoires C++. La focale est additive. Une correction de +3 mm sur une caméra de 14 mm donne 17 mm.
- Ajoute des maillages avec **Maj+A**. Les nouveaux objets dont le rendu est activé sont exportés sous forme de triangles indexés avec des couleurs unies et des transformations échantillonnées. Les matériaux complexes et les déformations animées ne sont pas transférés. Les modificateurs sont figés à l’image de publication.
- Le retour C++ actualise la scène ouverte. **C++ → Actualiser ici** permet de le déclencher manuellement. En cas de conflit, la synchronisation se suspend. Sauvegarde tes modifications et utilise **Importer une copie séparée** pour comparer.
- **Destination du MP4** définit le dossier de sortie. Laisse le champ vide pour utiliser `cpp-motion-guide/renders/<film>/`. Clique sur **Publier et rendre le MP4**, puis sur **Dossier du dernier rendu**. Les exports sont datés.

Les fichiers `edits.hpp` contiennent les corrections et les objets publiés. Conserve-les avec `film.cpp`, `bridge.hpp` et `assets.hpp`. Pour créer un film compatible, duplique un dossier d’exemple sous un nom court en minuscules. Le pont repose sur les groupes et identifiants déclarés dans `bridge.hpp`. Les fichiers C++ arbitraires ne sont pas pris en charge.

## Commandes PowerShell

Depuis la racine du dépôt, pour vérifier la compilation et rendre une vidéo sans ouvrir Blender :

```powershell
python motion.py aquarium_v2 --info
python motion.py aquarium_etoile
```

Pour ouvrir directement la démo avec la synchronisation active après installation du ZIP :

```powershell
& "$env:ProgramFiles\Blender Foundation\Blender 5.2\blender.exe" --addons motion_guide_v2 --python .\MotionBridgeV2\ouvrir.py
```

Pour tester le ZIP et les deux sens de synchronisation, lance `.\Test.ps1`. Le script ouvre une instance Blender isolée avec un profil temporaire. Il vérifie notamment les actualisations sans nouvelle scène, la caméra, l’ajout et la suppression d’une étoile animée, les conflits et le rendu de 120 images. Le chemin du rapport JSON est indiqué au démarrage. L’exécution nécessite une session graphique et un GPU Direct3D 11.

## Sources

Le code de l’extension se trouve dans [motion_guide_v2](MotionBridgeV2/motion_guide_v2). Ce nom interne assure la compatibilité avec les scènes V2 existantes.

Le lanceur et les fichiers du moteur inclus dans `cpp-motion-guide` proviennent de [Chase AI, cpp-motion-guide, révision 59217c6](https://github.com/cth9191/cpp-motion-guide/tree/59217c675c8528a8ebcd5c2c71b4d9f5f5cad00d). Leur [licence MIT](cpp-motion-guide/LICENSE) est conservée. Les exécutables de Blender, Python, Zig et FFmpeg ne sont pas distribués ici.
