# VibnGo · Généralisation géographique aux 100 destinations

## Bilan global

**100 fiches v1, 904 zones mesurées et aucun échec restant.** Les 83 destinations supplémentaires ont été traitées en sept lots. La relance sur les manifestes définitifs a réutilisé les 83 fiches. Le catalogue d’identité garde son empreinte SHA-256 `6b4a5d3c9a72caa43c1dcbd179c62fd136c0b8b271df7bea7e196d3f90acb01a`. Les 800 comptages historiques à 2 km ont été reproduits par le recalcul et leurs valeurs d’origine sont conservées dans les fiches.

**50 fiches décrivent une portée partielle**, dont 43 dans les sept nouveaux lots. Elles fournissent des mesures pour les secteurs documentés. La portée des 50 autres est celle de l’unité géographique décrite. Le jeu fournit une base de travail pour les indicateurs OSM et réserve la comparaison entre villes à des périmètres et des couvertures compatibles.

La validation a contrôlé les identifiants, les géométries, l’union des zones, les surfaces et densités, et les égalités entre sommes des zones et décomptes de l’union. La surface terrestre s’étend de 0,4434 km² pour le quartier retenu à Médine à 3 353,7917 km² pour la municipalité de Hanoï. Le masque retranche environ 1 384 km² à Fukuoka et 1 244 km² à Busan. Ces écarts justifient de comparer dans le futur les densités calculées sur terre et sur l’emprise totale.

Quatre fiches ont un excédent d’aire mesurable lorsqu’on additionne les zones. Il atteint 2,0011 km² à Cancún, 1,6805 à Pattaya–Chonburi, 0,0143 à Vancouver et 0,0050 à Palma. Les agrégats utilisent l’union. Sept destinations ont au moins une catégorie sans objet recensé à l’échelle de l’emprise. Médine en a neuf et Riyad sept sur onze. Leur portée très restreinte impose une vérification locale avant d’utiliser ces zéros dans des comparaisons.

## Fichiers livrés

- [Fiches v1 par destination](geographie-100/fiches-v1.zip). Extraire l’archive pour accéder à `fiches/<destination_id>.json`. Les champs `historical_2km` et `reference_recount_2km` distinguent la collecte historique et le recalcul. Les mesures du nouveau périmètre se trouvent dans `perimeter` et dans `zones`.
- [Index de qualité des 100 destinations](geographie-100/index.json). Il donne le statut, les sources, la portée, les surfaces, les densités, les recouvrements et les catégories OSM sans objet recensé.
- [Manifestes, géométries et preuves de couverture](geographie-100/entrees-collecte.zip). Les sept manifestes fixent les identifiants, les fichiers à utiliser et les exclusions. Les preuves contiennent les polygones de découpe et les boîtes déclarées dans les PBF. Les extraits OSM restent dans le cache local.

## Suivi des lots

| Lot | Destinations | Périmètres partiels | Rapport |
|---|---:|---:|---|
| 1 | 12 | 6 | [Rapport 01](geographie-100/lot-01-rapport.json) |
| 2 | 12 | 4 | [Rapport 02](geographie-100/lot-02-rapport.json) |
| 3 | 12 | 6 | [Rapport 03](geographie-100/lot-03-rapport.json) |
| 4 | 12 | 6 | [Rapport 04](geographie-100/lot-04-rapport.json) |
| 5 | 12 | 4 | [Rapport 05](geographie-100/lot-05-rapport.json) |
| 6 | 12 | 8 | [Rapport 06](geographie-100/lot-06-rapport.json) |
| 7 | 11 | 9 | [Rapport 07](geographie-100/lot-07-rapport.json) |

Les nouveaux calculs ont réutilisé **68 PBF**, soit **10,06 Gio**. Les polygones sélectionnés ont été vérifiés contre les entêtes des PBF et les emprises publiées. Les 17 fiches antérieures regroupent les 13 fiches v1 reprises et les quatre mesures historiques du prototype recalculées au format v1 sur leurs géométries approuvées. Le niveau de preuve de couverture de ces 17 fiches dépend du lot d’origine.

## Sélection géographique

La sélection privilégie les couches publiques disponibles et les relations administratives du millésime PBF lorsque ces dernières sont suffisantes. Le manifeste distingue l’origine de la géométrie et la portée de la destination. Les limites administratives complètes restent relatives à l’unité indiquée. Une unité administrative peut couvrir un territoire plus large qu’un noyau urbain ou exclure des lieux utiles dans les communes voisines. Les fractions conservées dans le manifeste sont calculées en aire angulaire. Les surfaces en km² des fiches sont calculées séparément en projection locale. [Relations administratives OSM](https://wiki.openstreetmap.org/wiki/Tag:boundary%3Dadministrative)

Quand des subdivisions compatibles existent, la préparation des manifestes retient les contours administratifs les plus larges admissibles et conserve le reste de l’emprise comme zone. Un autre cas utilise les districts explicitement sélectionnés ou une seule zone si la subdivision est insuffisante. Les comptages OSM n’interviennent pas dans la sélection. Les 83 nouvelles fiches laissent les étiquettes d’usage vides. Les étiquettes des 17 fiches précédentes restent exploratoires.

Copenhague, Los Angeles, San Francisco et Urban Honolulu utilisent respectivement les districts municipaux, la limite de la ville, des quartiers statistiques et le CDP du Census Bureau. Le Caire utilise un échantillon de districts centraux de la couche CAPMAS/OCHA. Punta Cana couvre le district de Verón–Punta Cana. Les autres pôles sont signalés par le champ de portée. [Ville de Copenhague](https://wfs-kbhkort.kk.dk/k101/ows) · [Limite de Los Angeles](https://catalog.data.gov/dataset/city-boundary-of-los-angeles) · [Quartiers DataSF](https://catalog.data.gov/dataset/analysis-neighborhoods) · [US Census Bureau](https://tigerweb.geo.census.gov/tigerwebmain/Files/tab20/tigerweb_tab20_cdp_2020_hi.html) · [Limites du Caire](https://data.humdata.org/dataset/egypt-administrative-boundaries-levels-0-3) · [GéoDOM](https://geodom.adatar.do/sf/) · [District de Verón–Punta Cana](https://municipalidadentusmanos.gob.do/junta-municipal/junta-de-distrito-municipal-de-veron-punta-cana-d-m/?tab_active=gestion)

## Périmètres à revoir en priorité

- Los Angeles et Le Caire ont conservé respectivement **54,875 %** et **48,843 %** de l’aire angulaire de leurs géométries de départ après découpe. Le second pourcentage porte sur une sélection de districts centraux. Copenhague conserve **99,967 %** de la couche sélectionnée. [Limite municipale de Los Angeles](https://catalog.data.gov/dataset/city-boundary-of-los-angeles) · [Limites du Caire](https://data.humdata.org/dataset/egypt-administrative-boundaries-levels-0-3) · [Ville de Copenhague](https://wfs-kbhkort.kk.dk/k101/ows)
- Tokyo, Hong Kong et Istanbul demandent une décision sur les secteurs exclus. Le périmètre d’Istanbul couvre les districts européens retenus. Le choix de Hong Kong se limite à l’île. La fiche de Phuket couvre la ville, tandis que Patong et les autres pôles insulaires sont à documenter.
- Hô Chi Minh-Ville associe Tây Thạnh, Sài Gòn et Bến Thành. Marne-la-Vallée couvre Lognes, Chessy, Serris et Coupvray. Pour ces emprises multipôles, définir les connexions et les autres secteurs pertinents avant de tirer une conclusion globale.
- Les résultats de Riyad, Médine, La Mecque, Jérusalem et Zhuhai décrivent une sélection de quartiers. Leurs comptes et densités s’interprètent à l’échelle de cette sélection. Le bilan conserve les catégories sans objet cartographié, qui peuvent refléter le périmètre, les usages ou l’étiquetage OSM.

## Lire les contrôles

- `measured` indique une fiche calculée avec des contrôles d’intégrité réussis. `partial_administrative` indique une portée réduite, une approximation de la destination par une unité administrative ou un découpage selon l’extrait. Le champ `scope` donne la raison. Une fiche bloquée conserve sa référence historique et expose la cause d’échec.
- Le contrôle PBF compare les limites effectivement mesurées aux polygones publiés et aux boîtes déclarées. La complétude OSM reste indéterminée. Un zéro signale l’absence d’objet correspondant aux filtres dans cet extrait. [Documentation des extraits Geofabrik](https://download.geofabrik.de/technical.html) · [Extraits et polygones BBBike](https://download.bbbike.org/osm/bbbike/)
- Les densités terrestres utilisent la surface et les POI retenus par le même masque côtier. Les eaux intérieures et les écarts de millésime côtier restent à vérifier. Les surfaces associées à plusieurs familles de tags peuvent se croiser. [Masque côtier OSM](https://osmdata.openstreetmap.de/data/land-polygons.html)
- Le décompte global utilise l’union des zones. Les membres supplémentaires mesurent les objets OSM comptés dans plusieurs zones. Un objet peut aussi chevaucher une frontière sans recouvrement des surfaces. Les contrôles portent sur les identifiants des objets OSM. Un même lieu réel peut être cartographié par plusieurs objets.

## Reproduire et reprendre

Utiliser les PBF répertoriés dans `preuves-pbf/sources-pbf.json` et le masque côtier WGS84 avec les fichiers `.shp`, `.shx`, `.dbf` et `.prj`. Depuis `apps/ai-service`, avec `osmium`, `shapely>=2.1`, `pyproj` et `pyshp` disponibles, extraire les entrées et placer les PBF en cache, ou leurs liens symboliques, dans `limites/`.

```bash
python -m src.enrichment.geography_generalization \
  --manifest-dir /chemin/entrees/manifestes \
  --pbf-dir /chemin/entrees/limites \
  --land-shapefile /chemin/land_polygons.shp \
  --output-dir /chemin/resultats \
  --workers 4
```

Les lots sont traités dans l’ordre des manifestes. Chaque fiche est écrite atomiquement et réutilisée si les empreintes d’entrée concordent. Chaque échec d’exécution est relancé une fois avec un nouveau groupe de workers et le traitement se poursuit. Les erreurs sont consignées par lot et le code de sortie non nul signale les échecs restants. Le test avec un PBF absent vérifie deux tentatives et la conservation d’une autre fiche valide en cache. Les versions précédentes sont documentées dans le [premier lot v1](stabilisation-geographique.md) et le [lot de dix](geographie-lot-10.md). [© contributeurs OpenStreetMap](https://www.openstreetmap.org/copyright)
