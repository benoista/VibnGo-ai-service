# Collecte géographique VibnGo, format v1

## Décision d’architecture

Le catalogue d’identité demeure dans `destinations.json`. La collecte géographique produit une fiche JSON par destination dans un répertoire indépendant. Une fiche représente une version de périmètre et un ensemble d’instantanés. Pour conserver plusieurs versions, utiliser un répertoire de sortie distinct par publication du lot.

| Champ | Rôle |
|---|---|
| `schema_version`, `destination_id` | Version du format et jointure avec le catalogue |
| `inputs`, `sources` | Empreintes du PBF, de la définition, des limites et du masque terrestre, empreinte de la fiche catalogue et version de la méthode |
| `historical_2km` | Copie du bloc OSM historique, avec ses métadonnées |
| `reference_recount_2km` | Comparaison recalculée à 2 km avec le PBF du lot |
| `perimeter` | Version, type, portée explicite, géométrie GeoJSON WGS84 et indicateurs de l’union |
| `zones` | Zones par identifiant stable. Chaque zone a une géométrie, un libellé, des catégories cumulables et des indicateurs |
| `quality` | Statut des limites, contrôle de l’étendue du PBF, validation de sa complétude, méthode du masque et comparaison des comptes historiques |

Les indicateurs contiennent la surface de l’emprise, la surface terrestre selon le masque côtier, les comptages OSM, leurs densités et les surfaces taguées par classe. Une densité d’emprise rapporte les objets de l’emprise à sa surface totale. Une densité terrestre utilise uniquement les objets qui intersectent la part terrestre et divise par la surface de cette même part. Une surface terrestre nulle donne une densité `null`. Chaque catégorie est dédupliquée par type et identifiant OSM dans l’union. Les surfaces taguées sont fusionnées par classe. Des catégories distinctes peuvent se recouvrir. Les champs d’écart entre la somme des zones et l’union signalent les chevauchements surfaciques et les appartenances multiples.

## Méthode de délimitation

1. Définir l’entité VibnGo et documenter l’échelle retenue avant d’ouvrir les comptages. Pour une ville, partir des quartiers ou districts publiés. Pour une île, distinguer la ville-port, les villages, le littoral et les espaces naturels. Pour un corridor littoral, échantillonner centre, front de mer et liaisons. Pour une destination multipôle, documenter les pôles retenus et la continuité ou les liaisons entre eux.
2. Utiliser en priorité des polygones administratifs ou d’aménagement sourcés et datés. Quand les limites opérationnelles restent à valider, inscrire les repères, la source, la géométrie de travail et le statut approximatif dans le manifeste. Les fenêtres du présent lot sont des rectangles de test WGS84, avec des coordonnées d’emprise explicites. Les guides et documents locaux justifient le choix des secteurs. Ils ne valident pas ces rectangles.
3. Étiqueter les zones à partir des usages documentés, avec plusieurs catégories possibles. Échantillonner aussi les secteurs peu touristiques, résidentiels ou naturels en s’appuyant sur les cartes officielles, les liaisons et l’usage du sol. Examiner ensuite la couverture OSM. Un total faible déclenche une vérification ciblée selon le secteur.
4. Contrôler l’emprise sur carte et comparer les résultats avec le rayon historique. En cas de doute sur la représentativité ou la couverture, garder la fiche en statut de revue et conserver les mesures actuelles comme observations.
5. Avant standardisation, confirmer le masque d’eau intérieure, les limites de l’extrait PBF, les identités de lieux étiquetées plusieurs fois et la comparabilité entre dénominateurs. Distinguer les zones échantillonnées d’une couverture exhaustive de la destination.

## Nouveau lot

Les trois périmètres sont des **échantillons géographiques**. Le calcul réutilise les PBF du catalogue, avec un masque côtier OSM en WGS84. Les 24 mesures historiques ont été reproduites.

| Destination | Emprise totale → terre (km²) | Restaurants à 2 km → union | Restaurants/km² terrestre à 2 km → union | Hébergements à 2 km → union |
|---|---:|---:|---:|---:|
| Rhodes, île | 27,82 → 20,83 | 229 → 298 | 24,47 → 14,26 | 134 → 266 |
| Cancún, littoral | 46,15 → 30,70 | 18 → 159 | 1,44 → 5,18 | 22 → 193 |
| Pattaya–Chonburi, multipôle | 62,37 → 39,78 | 515 → 742 | 60,98 → 18,66 | 969 → 1 285 |

- **Rhodes.** Vieille ville, Ialyssos, Lindos et vallée des Papillons. La zone naturelle compte zéro restaurant dans l’extrait. Sa contribution se lit à travers les surfaces, les accès et les activités de nature, à valider localement. Le masque retire aussi un objet restaurant du numérateur terrestre de l’union. Le périmètre insulaire exhaustif reste à valider. [Visit Greece](https://www.visitgreece.gr/en/islands/Dodecanese/Rhodes)
- **Cancún.** Le centre urbain et trois secteurs du corridor hôtelier sont mesurés séparément. Le masque fait passer la surface de 46,15 à 30,70 km², soit environ un tiers de surface retranchée. L’union évite une addition excédentaire de 7 hébergements. Le contour des secteurs, les lagunes et la continuité du corridor restent à vérifier. [Municipalité de Cancún](https://transparencia.cancun.gob.mx/uploads/24/24/29%20Sesion%20Ordinaria.pdf)
- **Pattaya–Chonburi.** Centre de Pattaya, Na Kluea, Jomtien et Bang Saen. Additionner les zones donnerait 781 restaurants et 1 331 hébergements, soit 39 et 46 de plus que l’union. Bang Saen ajoute un pôle distinct. Le lien de mobilité et la portée de la destination composite restent à valider. [Tourism Authority of Thailand](https://www.tourismthailand.org/Destinations/Provinces/Chon-Buri/464)

La surface terrestre comptée plusieurs fois par une somme des zones serait de 1,86 km² à Cancún et 1,03 km² à Pattaya–Chonburi. L’union retire ce chevauchement. Les surfaces, les numérateurs terrestres et leurs densités ont été vérifiés pour les 12 zones et les trois unions.

Le masque côtier exclut la mer selon le trait de côte de l’instantané, avec une éventuelle différence de millésime par rapport aux PBF. Les eaux intérieures restent à corriger et la classe d’eau OSM cartographiée demeure un indicateur indépendant. Le contrôle de la boîte PBF vérifie l’étendue déclarée. La complétude des éléments et la qualité d’étiquetage restent à valider. [Masque côtier OSM](https://osmdata.openstreetmap.de/data/land-polygons.html) · [© contributeurs OpenStreetMap](https://www.openstreetmap.org/copyright)

## Inventaire et priorités

Le rapport de lot recense les 100 destinations. Les trois du nouveau lot sont configurées. Quatre disposent d’un prototype antérieur. Les **93 autres** attendent une définition dans un manifeste. Cela décrit l’état de préparation du pipeline, indépendamment de la disponibilité des sources locales.

- **Périmètres à revoir.** Dubaï, Punta Cana, Cancún, Hô Chi Minh-Ville, Vancouver, Marne-la-Vallée, Honolulu, Denpasar, Phuket, Rhodes et Pattaya–Chonburi. Les trois fiches de ce lot donnent des mesures comparables à examiner. Le statut approximatif reste visible.
- **Catégories OSM à contrôler.** Zhuhai, Riyad, La Mecque, Abou Dhabi et Médine nécessitent une vérification ciblée des catégories faibles ou nulles. Édimbourg et New York demandent une vérification de l’accès aux jardins. Ces signaux reprennent [l’audit de qualité](audit-destinations.md). Un contrôle de terrain ou par source locale reste à faire avant de conclure à une insuffisance OSM.

## Exécution et reprise

Utiliser les trois PBF listés dans le [manifeste](../src/enrichment/geography_batch_config.json) et le [shapefile côtier WGS84 découpé](https://osmdata.openstreetmap.de/download/land-polygons-split-4326.zip) avec ses fichiers `.shx`, `.dbf` et `.prj`. Les trois PBF représentent environ 1,23 Gio. Le masque utilisé représente environ 888 Mio compressé et 1,26 Gio décompressé. Dépendances Python du lot : `osmium`, `shapely>=2.1`, `pyproj` et `pyshp`.

Depuis `apps/ai-service` :

```bash
python -m src.enrichment.geography_batch \
  --pbf-dir /chemin/extraits \
  --land-shapefile /chemin/land_polygons.shp \
  --output-dir /chemin/resultats
```

`--city` permet de cibler des destinations. Un autre `--manifest` peut fournir des rectangles de test ou référencer un fichier de limites et ses champs. Chaque réussite est écrite atomiquement. À la relance, une fiche dont les empreintes d’entrée et les versions concordent est réutilisée. Les échecs sont inscrits dans `run-report.json` et le lot les signale par un code de sortie non nul. Les autres villes continuent. Le lot complet a pris environ 61 secondes hors téléchargement. Un test avec le PBF de Cancún absent a isolé cet échec et réutilisé les deux autres fiches. Avec les trois fichiers disponibles, la relance a réutilisé les trois fiches à l’identique. Mettre à jour la version de la méthode lors d’un changement des conventions de calcul et la version du périmètre lors d’un changement de définition géographique.

Le passage aux 100 destinations requiert une revue des géométries et des preuves de couverture, puis une validation par lots. Le [lot livré](geographie-lot-v1/run-report.json) est un résultat de préparation du dataset.
