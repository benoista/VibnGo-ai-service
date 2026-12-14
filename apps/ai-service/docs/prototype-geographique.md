# Prototype géographique VibnGo

## Proposition d’architecture

Une destination est une **enveloppe de collecte versionnée**, associée à des **zones qui décrivent différents usages**. Le point GeoNames reste la référence d’identité. Une zone reçoit autant d’étiquettes que nécessaire parmi `historique`, `vie_locale`, `anime` et `nature`. Dans ce pilote, les étiquettes sont des hypothèses éditoriales documentées dans la configuration. Elles servent à tester le modèle de données. Les zones sans étiquette restent dans les mesures.

| Périmètre | Méthode proposée |
|---|---|
| Ville continue | Partir de la commune ou de l’agglomération explicitement choisie pour le produit. Utiliser les quartiers ou districts publiés, puis tester si des pôles hors limite sont pertinents. |
| Destination multipôle | Assembler une sélection documentée de quartiers, de pôles et de zones connectées. Mesurer séparément la couverture des pôles choisis et justifier les espaces entre eux par leur accessibilité. |
| Île ou littoral | Définir si le produit représente la ville, l’île ou un corridor. Combiner secteurs urbains, plages, nature et liaisons utiles. Calculer la surface terrestre pour les densités terrestres et décrire à part l’accès au littoral ou aux activités nautiques. |
| Limites manquantes ou inutilisables | Utiliser des mailles ou des secteurs autour de repères sourcés et d’une accessibilité explicite. Marquer cette emprise comme approximative et mesurer sa sensibilité aux alternatives. |

Stocker pour chaque observation l’identifiant de destination, le type et la version du périmètre, l’identifiant de zone, sa géométrie ou sa référence, les étiquettes et leur provenance, la date de l’instantané PBF et les indicateurs de couverture. À l’échelle destination, conserver les agrégats de l’union et une distribution par zone, par exemple médiane et quartiles des densités. Les résultats à 2 km restent une série de référence distincte. Les étiquettes représentent des usages possibles. Un quartier peu fourni en POI touristiques peut être intéressant pour ses commerces locaux, ses espaces publics ou ses parcours calmes.

## Collecte réalisée

Le script réutilise le lecteur PyOsmium du pipeline local. Il compare le cercle historique de 2 km à l’union des polygones et mesure chaque zone dans la même lecture du PBF. L’emprise est contrôlée contre la boîte déclarée dans l’extrait. Le prototype garde les huit catégories d’origine et ajoute trois signaux indépendants de vie locale, les cafés, les marchés et certains commerces alimentaires.

Pour chaque catégorie, un objet est compté une fois dans l’union par couple `(type OSM, identifiant)`, même s’il intersecte plusieurs zones ou apparaît comme chemin et comme surface. Un objet peut figurer dans plusieurs fiches de zone. Les surfaces sont projetées en Lambert azimutale équivalente locale, découpées par zone et fusionnées par classe pour éviter l’addition de surfaces superposées. Les résultats distinguent espaces verts avec accès explicite, accès restreint et accès indéterminé, ainsi que surfaces résidentielles taguées, eau cartographiée et plages. Les classes de surface peuvent se chevaucher entre elles.

| Destination | Emprise testée et source |
|---|---|
| Paris | Union des 20 arrondissements de Paris Data. [Ville de Paris](https://opendata.paris.fr/explore/dataset/arrondissements/) |
| Barcelone | Union des 10 districts CartoBCN, géométries WGS84. [Ajuntament de Barcelona](https://datos.gob.es/en/catalogo/l01080193-unidades-administrativas-de-la-ciudad-de-barcelona) |
| Lisbonne | Union des 24 freguesias de la couche municipale. [Service cartographique](https://services.arcgis.com/1dSrzEWVQn5kHHyK/arcgis/rest/services/Limite_Cartografia/FeatureServer) · [Documentation municipale](https://www.lisboa.pt/fileadmin/portal/temas/urbanismo/planeamento_urbano/REOT/REOT_2022_julho_2024.pdf) |
| Dubaï | Huit communautés sélectionnées dans une couche ArcGIS publique, dont Burj Khalifa, Marsa Dubai, Naif, Al Ras et Al Mamzar. Cette union est une couverture multipôle partielle. Le millésime et la provenance administrative de la couche sont à confirmer avant usage en production. [Couche Dubai Community](https://services3.arcgis.com/0pBX8TMDnwUXStzC/ArcGIS/rest/services/Dubai_Community/FeatureServer/0) · [Quartiers de Visit Dubai](https://www.visitdubai.com/en/) |

## Résultats

Les **32 comptages historiques** des quatre villes sont reproduits exactement. Les densités ci-dessous divisent par la surface du polygone, qui peut inclure de l’eau. Cette colonne mesure une densité d’emprise et doit rester séparée d’une densité terrestre ou accessible.

| Destination | Surface km², cercle → emprise | Restaurants, cercle → emprise | Restaurants/km², cercle → emprise | Hébergements, cercle → emprise |
|---|---:|---:|---:|---:|
| Paris | 12,60 → 105,40 | 2 540 → 9 113 | 201,5 → 86,5 | 498 → 1 868 |
| Barcelone | 12,58 → 101,77 | 2 213 → 3 889 | 175,9 → 38,2 | 528 → 779 |
| Lisbonne | 12,57 → 100,03 | 1 458 → 2 759 | 115,9 → 27,6 | 532 → 746 |
| Dubaï, huit communautés | 12,54 → 32,77 | 40 → 411 | 3,2 → 12,5 | 0 → 160 |

- **Paris.** Popincourt signale à la fois une vie locale et une offre animée, avec 243 cafés et 276 lieux de sortie. Reuilly affiche environ 10,14 km² de surfaces vertes dont le statut d’accès reste indéterminé dans les tags utilisés. Les usages diffèrent à l’intérieur de la même destination.
- **Barcelone.** Ciutat Vella illustre la coexistence des quatre usages. Les zones de Sants-Montjuïc et Sarrià-Sant Gervasi ajoutent des expériences que le cercle central décrit peu. L’addition des inventaires locaux aurait ajouté **20 appartenances** à la catégorie « Parcs et jardins » au-delà du total unique.
- **Lisbonne.** Misericórdia compte 166 lieux de sortie, Campo de Ourique 39 cafés et Belém une autre combinaison de patrimoine et d’espaces verts. L’union écarte **34 appartenances supplémentaires** pour « Parcs et jardins » et **3** pour les attractions.
- **Dubaï.** Marsa Dubai compte 171 restaurants et 57 hébergements. Naif compte 48 restaurants et 62 hébergements. Al Mamzar représente un autre type d’espace. Le témoin compte 30 objets `amenity=marketplace` contre 9 dans l’union des communautés. Cela mérite une inspection des objets et de leurs regroupements avant d’utiliser les marchés comme indicateur. La hausse observée des autres catégories s’applique aux huit communautés sélectionnées.

Le détail des 62 zones, des surfaces, des densités et des empreintes des fichiers sources est disponible dans [les résultats JSON](prototype-geographique-resultats.json).

## Qualité et validation avant extension

1. **Valider le périmètre produit.** Comparer les quatre enveloppes sur carte avec des partenaires locaux ou des cartes officielles. Vérifier qu’elles couvrent plusieurs types d’expérience et documenter les exclusions. Pour Dubaï, confirmer la couche de communautés et tester d’autres secteurs urbains ou naturels avant de déclarer une couverture de destination.
2. **Vérifier les géométries et l’extrait.** Contrôler les trous, chevauchements, limites d’extrait et écarts de millésime. L’en-tête PBF est une boîte englobante et ne prouve pas la complétude des données. Confirmer que la géométrie réelle de l’extrait couvre les zones, puis conserver empreinte et date. Traiter les géométries incomplètes et les limites de représentation des relations comme des signaux de qualité.
3. **Tester la comparabilité des surfaces.** Valider un masque terre/eau et une surface accessible ou bâtie adaptée à chaque indicateur. L’eau taguée du pilote ne couvre pas toutes les eaux ni les littoraux. Comparer les densités sur des zones de taille différente et sur une maille standard. À Barcelone, environ 23,04 km² d’espaces verts ont un accès indéterminé et 17,24 km² entrent dans la classe restreinte selon les tags. Contrôler ces classes sur des échantillons avant usage. Une petite surface avec accès explicitement tagué ne décrit que ce que les tags permettent de confirmer. [Polygones terrestres OSM](https://osmdata.openstreetmap.de/data/land-polygons.html) · [Tags OSM d’accès](https://wiki.openstreetmap.org/wiki/Access)
4. **Contrôler la qualité des signaux.** Inspecter des exemples de complexes, marchés, jardins et sites culturels. Un lieu réel peut avoir plusieurs identifiants OSM. Tester le dédoublonnage sémantique local sur nom, géométrie et catégorie. Vérifier la couverture par zone avec des sources locales, et distinguer un zéro observé d’un indicateur non mesurable.
5. **Valider la stabilité.** Répéter les comparaisons à 2 km et sur l’union avec un autre millésime ou une autre découpe. Vérifier les écarts et documenter les indicateurs sensibles à l’échelle. Le pilote a validé le dédoublonnage sur une fixture OSM avec deux zones qui se chevauchent et deux polygones de parc identiques. Le catalogue historique se vérifie séparément par son empreinte SHA-256.

## Impact sur les cinq dimensions

| Dimension | Informations à conserver pour la suite |
|---|---|
| **urbanite** | Densité bâtie et connectivité du réseau, avec un signal distinct de nature accessible. La surface résidentielle taguée renseigne l’usage du sol, avec des variations de couverture OSM. |
| **intensite** | Concentration de sites distincts et variété d’activités par zone. Les horaires et temps de trajet pourront préciser le nombre d’activités effectivement accessibles. |
| **social** | Répartition des restaurants, cafés, marchés et lieux de sortie. Distinguer les pôles animés de la vie de quartier et conserver les variations entre zones. |
| **confort** | Répartition des types d’hébergement, accès aux transports et services. Ajouter prix, gamme et accessibilité quand les sources le permettent. |
| **decouverte** | Coexistence de patrimoine connu, de vie locale et d’expériences naturelles. Les étiquettes du pilote et la fréquence des tags ne mesurent pas la notoriété ou l’authenticité. |

Le futur profil destination pourra combiner le contexte d’ensemble, la diversité des zones et la part d’expériences accessibles à un profil donné. Les indicateurs doivent refléter une zone calme par ses caractéristiques observées, et ses données manquantes par un état de couverture. Le pilote livre les mesures brutes et le plan de validation.

## Reproduire le pilote

Le fichier [de configuration](../src/enrichment/geography_prototype_config.json) indique les noms de fichiers, URLs des couches, identifiants de zone et étiquettes retenues. Utiliser les quatre PBF d’origine, soit environ **616 Mio** au total, plus quelques Mio de limites. Le calcul complet en une exécution a pris environ **29,5 secondes** sur cette machine, hors téléchargement. Les trois premiers PBF viennent de BBBike, celui de Dubaï de Geofabrik. Les empreintes des fichiers utilisés figurent dans le JSON. [BBBike](https://download.bbbike.org/osm/bbbike/) · [Geofabrik](https://download.geofabrik.de/) · [© contributeurs OpenStreetMap](https://www.openstreetmap.org/copyright)

Depuis `apps/ai-service`, avec `osmium`, `pyproj` et `shapely>=2.1` installés dans l’environnement Python du projet :

```bash
python -m src.enrichment.geography_prototype --input-dir /chemin/extraits-et-limites
```

Le script écrit le JSON sur la sortie standard. L’option `--city dubai_ae` limite le calcul à une ville. Un extrait régional réutilisé peut alimenter plusieurs zones dans le même passage. Avant extension aux 100 destinations, mesurer le temps, la mémoire et la complétude sur un lot de périmètres côtiers, insulaires et multipôles.
