# VibnGo · Lot géographique de dix destinations

## Résultats et contrôle

**10 fiches livrées, 269 zones mesurées, 64 étiquetées à titre exploratoire.** Les 80 comptages historiques à 2 km ont été reproduits. Les polygones retenus sont entièrement dans les boîtes PBF et dans les polygones de découpe publiés par BBBike. Cette vérification couvre les limites annoncées de l’extrait. Elle ne mesure pas la complétude des objets OSM. Les 269 zones ont au moins un objet dans les catégories observées et chacune des onze catégories apparaît à l’échelle de chaque emprise.

| Destination | Zones | Emprise km² | Terre selon le masque km² | Restaurants | Restaurants/km² terrestre | Hébergements |
|---|---:|---:|---:|---:|---:|---:|
| [New York](geographie-lot-10/new_york_city_us.json) | 5 | 782,56 | 774,03 | 7 958 | 10,27 | 783 |
| [Londres](geographie-lot-10/london_gb.json) | 33 | 1 573,80 | 1 573,80 | 9 142 | 5,81 | 1 825 |
| [Berlin](geographie-lot-10/berlin_de.json) | 12 | 891,12 | 891,12 | 4 747 | 5,33 | 955 |
| [Vienne](geographie-lot-10/vienna_at.json) | 23 | 414,87 | 414,87 | 3 011 | 7,26 | 576 |
| [Prague](geographie-lot-10/prague_cz.json) | 57 | 496,27 | 496,27 | 2 622 | 5,28 | 867 |
| [Vancouver](geographie-lot-10/vancouver_ca.json) | 22 | 118,85 | 114,59 | 1 476 | 12,85 | 123 |
| [Amsterdam](geographie-lot-10/amsterdam_nl.json) | 9 | 243,69 | 243,69 | 2 050 | 8,41 | 603 |
| [Helsinki](geographie-lot-10/helsinki_fi.json) | 31 | 210,37 | 164,99 | 1 176 | 7,12 | 91 |
| [Sydney](geographie-lot-10/sydney_au.json) | 28 | 26,21 | 26,21 | 938 | 35,79 | 206 |
| [Singapour](geographie-lot-10/singapore_sg.json) | 49 | 573,59 | 566,62 | 4 553 | 8,03 | 612 |

**Chevauchements.** Vancouver présente environ 0,0143 km² en excédent dans la somme des zones, dont 0,0138 km² sur le masque terrestre. Les neuf autres écarts d’aire sont nuls à 0,0001 km² près. Une géométrie OSM peut tout de même intersecter plusieurs zones adjacentes. À Londres, l’union retire 10 appartenances supplémentaires pour les restaurants et 8 pour les hébergements. Les égalités entre les sommes et les unions ont été vérifiées pour chaque catégorie, avec et sans masque.

**Anomalies et limites.** Le masque côtier récent retranche 8,53 km² à New York alors que le DCP décrit sa couche comme terrestre. Il faut rapprocher les traits de côte et les millésimes avant d’interpréter cet écart. À Helsinki, 45,38 km² de l’emprise retenue sont retranchés par le masque, en plus des trois districts exclus du lot. Les densités de Sydney décrivent les 28 secteurs de la couche centrale. Une comparaison à Greater London exige d’abord une échelle commune. Les eaux intérieures restent incluses dans la mesure côtière lorsque le masque les représente comme terre.

**Valeurs faibles et accès aux espaces verts.** Sept zones n’ont aucun restaurant cartographié par les filtres, dont Centennial Park à Sydney, deux subdivisions de Prague et quatre planning areas de Singapour. Ce résultat mérite une lecture par usage de zone. À Berlin, la surface verte à accès indéterminé atteint 232,80 km² contre 0,28 km² d’accès explicitement public selon les tags retenus. Cette asymétrie justifie de vérifier les accès et le contexte local. New York conserve également le signal d’audit sur les jardins et leur accès.

**Contrôle technique et reprise.** Les géométries livrées sont valides et leurs unions ont été recalculées pour contrôle. Les surfaces, numérateurs, densités et recouvrements ont été vérifiés pour toutes les zones, unions et références. Le lot a révélé un défaut de topologie après projection à Helsinki. La méthode 1.1 valide désormais les polygones projetés et consigne les erreurs de topologie par ville. Les dix PBF déjà disponibles représentent environ 1 Gio. Les trois sous-lots parallèles ont pris entre 69 et 94 secondes chacun, hors téléchargement des limites. La relance a réutilisé les dix fiches. L’empreinte du catalogue d’identité est inchangée.

[Bilan chiffré](geographie-lot-10/controle-qualite.json) · [Journal de reprise](geographie-lot-10/run-report.json) · [Polygones publiés par BBBike](https://download.bbbike.org/osm/bbbike/)

## Décisions avant généralisation

1. **Fixer l’échelle par destination.** Distinguer limites municipales complètes, périmètres métropolitains et zones partielles. Prévoir des mailles ou une résolution de quartier standard pour les comparaisons entre villes et des étiquettes revues localement.
2. **Compléter les couvertures partielles.** Chercher des PBF couvrant les neuf unités exclues à Helsinki et Singapour. Valider la couche de Sydney et décider si la destination vise le centre ou l’agglomération. Conserver les preuves de couverture et les millésimes.
3. **Normaliser la mesure eau/terre.** Aligner les traits de côte, traiter l’eau intérieure avec des polygones validés et conserver la version de chaque source. Examiner les deltas sur les côtes aménagées.
4. **Valider des échantillons OSM par catégorie.** Contrôler les espaces verts accessibles, les établissements multi-objets, les zones à zéros et les différences de couverture auprès de sources locales. Documenter ce qui reste indéterminé.
5. **Étendre par lots.** Préparer un manifeste versionné, vérifier la couverture avant calcul, conserver le cache PBF et le journal d’erreur. Examiner chaque lot avant de l’ajouter au dataset géographique.

## Sélection et limites

Les dix destinations complètent les deux prototypes précédents. Le lot comprend des métropoles, des villes historiques, des villes littorales, des secteurs naturels et des destinations multipôles. Les zones sont les polygones des couches sources. Les exemples d’étiquettes ont été choisis pour représenter différents usages avant calcul. Toutes les zones retenues entrent dans les indicateurs, y compris celles dont les étiquettes restent à compléter. Une étiquette décrit une hypothèse d’usage pour un secteur, avec une validation locale à faire.

| Destination | Couche et portée retenue | Exemples de zones | Exclusions et confiance |
|---|---|---|---|
| New York | 5 boroughs terrestres, Department of City Planning | Manhattan pour le patrimoine et l’animation, Queens et Staten Island pour la vie locale et la nature | Hors commune, dont New Jersey. Confiance élevée au niveau borough, trop grossier pour un profil de quartier. [NYC Open Data](https://data.nyc.gov/City-Government/Borough-Boundaries/gthc-hcne) |
| Londres | 32 boroughs et City of London, déc. 2025 | Westminster et City pour le patrimoine, Hackney pour la vie locale, Richmond et Waltham Forest pour la nature | Hors Greater London. Confiance élevée pour la délimitation administrative. Les polygones BGC sont généralisés. [Office for National Statistics](https://www.data.gov.uk/dataset/e2f256dc-9313-487b-8190-46b0da8c2798/local-authority-districts-december-2025-boundaries-uk-bgc) |
| Berlin | 12 Bezirke, republication du cadastre ALKIS 2024 | Mitte, Neukölln, Marzahn-Hellersdorf, Treptow-Köpenick | Brandebourg et Potsdam. Confiance élevée pour le périmètre du Land, avec une republication intermédiaire. [ALKIS Berlin](https://www.arcgis.com/home/item.html?id=9f5d82911d4545c4be1da8cab89f21ae) |
| Vienne | 23 Bezirke, couche municipale OGD | Innere Stadt, Favoriten, Ottakring, Hietzing, Donaustadt | Basse-Autriche et secteurs du Wienerwald hors commune. Confiance élevée sur la limite administrative. [Couches OGD de Vienne](https://cdn.basemap.at/ArcGIS-Integration.pdf) |
| Prague | 57 subdivisions municipales, IPR Praha | Praha 1, Praha 3 et 7, Praha 11, Troja et Klánovice | Hors Prague municipale. Confiance élevée pour le découpage et contrôle local des étiquettes à prévoir. [IPR Praha, catalogue national](https://data.gov.cz/dataset?iri=https://data.gov.cz/zdroj/datové-sady/70883858/f197f73c3094eb6291e61da50a03893d) |
| Vancouver | 22 zones de planification municipales | Downtown, Grandview-Woodland, Killarney, Marpole et Kitsilano | Communes voisines et secteurs absents de la couche. Confiance élevée pour la portée des zones municipales. [City of Vancouver](https://opendata.vancouver.ca/explore/dataset/local-area-boundary/) |
| Amsterdam | 9 entités fournies par la couche stadsdelen | Centrum, Noord, Zuidoost, Nieuw-West et Weesp | Communes de la métropole hors Amsterdam. Confiance élevée pour l’emprise de la couche. [Ville d’Amsterdam](https://api.data.amsterdam.nl/v1/docs/datasets/gebieden%40v1.html) |
| Helsinki | 31 des 34 districts de la couche peruspiiri | Vironniemi, Kallio, Malmi, Lauttasaari, Vuosaari et Vanhakaupunki | Ullanlinna, Laajasalo et Östersundom débordent du PBF en cache. Confiance élevée sur les limites retenues, couverture partielle de la ville. [Helsinki Region Infoshare](https://hri.fi/data/en_GB/dataset/helsingin-piirijako) |
| Sydney | 28 secteurs groupés de la couche publique City of Sydney | The Rocks, Redfern, Erskineville, Glebe, Centennial Park | Greater Sydney, Bondi et Blue Mountains. Confiance moyenne, vérifier la correspondance avec le découpage municipal en vigueur. [Couche publique des secteurs](https://services3.arcgis.com/TUZOXGJ0VXTtmQu3/ArcGIS/rest/services/Suburb_Boundaries_%28City_of_Sydney%29/FeatureServer/0) · [Carte de la municipalité](https://www.cityofsydney.nsw.gov.au/areas-of-service) |
| Singapour | 49 des 55 planning areas terrestres, URA Master Plan 2019 | Downtown Core, Singapore River, Toa Payoh, Bedok, Tampines, Bukit Timah et Central Water Catchment | Changi, Changi Bay, North-Eastern Islands, Southern Islands, Tuas et Western Islands débordent du cache. Confiance élevée sur les limites retenues, couverture partielle de la cité-État. [Urban Redevelopment Authority](https://data.gov.sg/datasets?resultId=d_4765db0e87b9c86336792efe8a1f7a66) |

Les niveaux de confiance concernent la géométrie fournie pour son usage administratif ou statistique. La représentativité touristique et la complétude OSM demandent une validation indépendante.

## Reproduire le lot

Le [manifeste](../src/enrichment/geography_lot10_config.json) fixe les fichiers, les liens de téléchargement, les identifiants retenus et les étiquettes. Télécharger les petites couches de limites sous le nom indiqué par `boundary`. Pour Singapour, le lien `source_download` renvoie un JSON contenant l’URL effective dans `data.url`. Déposer les fichiers auprès des PBF déjà en cache, ou utiliser des liens symboliques. Le calcul utilise le même masque côtier WGS84 et les mêmes dépendances que le [lot précédent](stabilisation-geographique.md). [Masque terrestre OSM](https://osmdata.openstreetmap.de/data/land-polygons.html) · [© contributeurs OpenStreetMap](https://www.openstreetmap.org/copyright)

Depuis `apps/ai-service` :

```bash
python -m src.enrichment.geography_batch \
  --manifest src/enrichment/geography_lot10_config.json \
  --pbf-dir /chemin/cache-et-limites \
  --land-shapefile /chemin/land_polygons.shp \
  --output-dir /chemin/lot-10
```

`--city` sélectionne une ou plusieurs villes. Le cache du pipeline réutilise les fiches dont les empreintes d’entrée concordent et la collecte poursuit les autres villes si une entrée est en échec. Les fichiers du lot n’ont aucun effet sur le catalogue d’identité. 
