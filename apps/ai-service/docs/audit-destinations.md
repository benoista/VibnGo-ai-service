# Audit du catalogue des destinations VibnGo

**Conclusion.** Les 100 destinations passent les contrôles d’intégrité. Les recomptages montrent néanmoins que plusieurs rayons couvrent un secteur peu représentatif de l’offre touristique. Pour préparer les indicateurs, je retiens **82 destinations pour des essais exploratoires, 4 avec des restrictions par dimension et 14 à revoir avant leur inclusion dans un classement touristique comparable**. Cette répartition est une décision d’audit et reste révisable selon le périmètre produit choisi.

## 1. Intégrité et provenance

| Contrôle | Résultat |
|---|---:|
| Destinations, identifiants VibnGo, identifiants GeoNames et rangs uniques | 100 de chaque |
| Fiches concordantes avec le référentiel Euromonitor 2024 | 100 |
| Coordonnées dans les bornes et paires latitude/longitude distinctes | 100 |
| Identifiant, code pays, coordonnées et population concordants avec le même export GeoNames | 100 |
| Populations entières positives | 100 |
| Rayon de 2 000 m et huit catégories exactes | 100 |
| Comptages entiers non négatifs | 800 sur 800 |
| Clés JSON dupliquées, champs obligatoires manquants ou dates de collecte invalides | 0 |
| Sources déclarées PBF | 100 |
| URL du PBF absente de la fiche | 3 |

Les trois URL absentes concernent les collectes initiales de Paris, Barcelone et Lisbonne. Les comptages sont complets et la provenance BBBike est documentée dans le README. Les 97 autres fiches référencent 48 extraits de ville BBBike et des extraits régionaux Geofabrik pour 49 destinations. Une URL en `-latest` identifie la source, mais pas durablement le millésime du fichier. Pour les prochaines collectes, conserver l’URL datée ou l’empreinte du PBF et la date de l’instantané. La comparaison GeoNames vérifie la fidélité à l’archive de l’import, avec les périmètres de population propres à chaque entrée. [GeoNames](https://www.geonames.org/) · [BBBike](https://download.bbbike.org/osm/bbbike/) · [Geofabrik](https://download.geofabrik.de/)

## 2. Distribution et signaux statistiques

Les comptes sont asymétriques et comportent des zéros. Pour chaque catégorie, j’ai calculé les quartiles inclusifs de `log(1 + n)` et signalé les observations strictement hors de l’intervalle de Tukey, `[Q1 − 1,5 × IQR, Q3 + 1,5 × IQR]`. La transformation réduit l’influence de la longue queue des grandes densités. J’ai aussi appliqué le même test aux valeurs brutes comme contrôle de sensibilité et relevé les villes cumulant au moins deux zéros. Un signal ouvre une vérification de périmètre, de couverture ou de définition des tags.

| Catégorie | Min | Q1 | Médiane | Q3 | Max | Zéros | Signaux log | Signaux bruts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Restaurants | 0 | 157 | 432 | 723,25 | 4 929 | 1 | 2 | 6 |
| Bars et sorties | 0 | 20,75 | 142 | 260 | 1 152 | 7 | 0 | 6 |
| Musées | 0 | 8 | 22 | 44,25 | 99 | 8 | 0 | 1 |
| Monuments | 0 | 11,75 | 47 | 115,5 | 1 368 | 12 | 0 | 13 |
| Attractions | 0 | 8,5 | 22 | 41,25 | 145 | 8 | 8 | 4 |
| Parcs et jardins | 0 | 65,25 | 155,5 | 284,75 | 7 523 | 1 | 5 | 9 |
| Hébergements | 0 | 71,75 | 116,5 | 250 | 969 | 1 | 6 | 7 |
| Lieux culturels | 0 | 8 | 30 | 60,25 | 192 | 4 | 0 | 5 |

Le test sur logarithmes donne **21 signaux dans 13 villes**. Le test brut donne 51 signaux, tous du côté élevé. Les deux lectures sont complémentaires. Par exemple, les huit zéros d’« Attractions » franchissent de très peu la borne basse logarithmique, qui équivaut à environ 0,0017 objet. Ce résultat est fragile au choix des quartiles. Les onze villes qui cumulent au moins deux zéros sont Dubaï, Vancouver, Abou Dhabi, Cancún, Hô Chi Minh-Ville, Marne-la-Vallée, Médine, Riyad, La Mecque, Punta Cana et Zhuhai.

| Catégorie signalée sur log | Destinations et valeurs |
|---|---|
| Restaurants, bas | Punta Cana 0, Zhuhai 9 |
| Attractions, bas | Cancún, Hô Chi Minh-Ville, Marne-la-Vallée, La Mecque, Punta Cana, Riyad, Vancouver et Zhuhai, toutes à 0 |
| Parcs et jardins, bas | La Mecque 0, Punta Cana 3, Phuket 5 |
| Parcs et jardins, haut | New York 3 261, Édimbourg 7 523 |
| Hébergements, bas | Dubaï 0, Punta Cana 1, Honolulu 2, Vancouver 7, Zhuhai 9, Marne-la-Vallée 10 |

**Édimbourg et New York.** Le recomptage des tags confirme une limite de la catégorie « Parcs et jardins ». À Édimbourg, les 7 523 objets incluent 7 498 jardins, 24 parcs et une réserve. Au moins 7 251 jardins portent explicitement `access=private`. À New York, 3 120 des 3 261 objets sont des jardins, dont 3 063 sans valeur renseignée pour `access` ni `garden:type`. Leur statut public reste indéterminé. Conserver les comptages comme données brutes et mesurer séparément la surface verte accessible, après contrôle de l’accès et fusion des polygones qui se chevauchent. [Documentation OSM sur l’accès](https://wiki.openstreetmap.org/wiki/Access) · [Documentation OSM sur les jardins résidentiels](https://wiki.openstreetmap.org/wiki/Tag%3Agarden%3Atype%3Dresidential)

**Valeurs faibles encore indéterminées.** À Zhuhai, 9 restaurants et 9 hébergements justifient de vérifier le point de départ, les pôles touristiques et les tags avant interprétation. À Riyad, cinq catégories sont à zéro. À La Mecque, 459 hébergements coexistent avec zéro attraction, zéro lieu de sortie et zéro parc ou jardin. Cette asymétrie justifie des vérifications par catégorie et l’ajout éventuel de tags de patrimoine ou de tourisme religieux. Les données seules ne permettent pas d’attribuer ces écarts à la géographie, à la taxonomie ou à une couverture incomplète. Contrôler un échantillon de points d’intérêt nommés contre des sources locales avant de conclure.

## 3. Effet du périmètre touristique

J’ai recalculé le rayon de 2 km au point GeoNames et autour de repères touristiques approximatifs, avec le même fichier PBF et les mêmes filtres pour chaque paire. Les onze recomptages au point GeoNames reproduisent exactement les huit valeurs du catalogue. Les treize points alternatifs servent à mesurer la sensibilité. Les chiffres indiquent les objets tagués dans chaque zone. Comparer deux zones du même PBF établit l’influence du centre sur le résultat, avec une couverture cartographique qui peut encore varier d’un quartier à l’autre.

| Destination | Point GeoNames | Scénarios à 2 km | Décision proposée |
|---|---|---|---|
| Dubaï | 40 restaurants, 0 sortie, 0 hébergement | Downtown 159 / 21 / 69. Marina 231 / 39 / 66. | Tester un périmètre à plusieurs pôles. Retenir Downtown et Marina comme candidats et évaluer Deira. [Visit Dubai](https://www.visitdubai.com/en/explore-dubai/dubai-neighbourhoods/downtown-dubai) · [Dubai Marina](https://www.visitdubai.com/explore-dubai/dubai-neighbourhoods/dubai-marina) |
| Punta Cana | 0 restaurant, 0 sortie, 1 hébergement | Bávaro 66 / 24 / 63. Cap Cana 1 / 0 / 3. | La zone touristique est un corridor littoral. Inclure Bávaro et vérifier la couverture des complexes à Cap Cana avec les listes de l’office de tourisme. [Go Dominican Republic](https://www.godominicanrepublic.com/destinations/punta-cana) |
| Cancún | 18 restaurants, 2 sorties, 22 hébergements | Punta Cancún, dans la zone hôtelière, 37 / 15 / 46. | Comparer le centre urbain à la zone hôtelière. La municipalité distingue les deux périmètres et documente une zone hôtelière qui longe le boulevard Kukulcán. [Municipalité de Cancún](https://transparencia.cancun.gob.mx/uploads/24/24/29%20Sesion%20Ordinaria.pdf) |
| Hô Chi Minh-Ville | 16 restaurants, 0 sortie, 11 hébergements et 0 attraction | Bến Thành 826 / 151 / 504 et 34 attractions. | Tester un périmètre touristique autour de Bến Thành et de Nguyễn Huệ. C’est le cas le plus net de sensibilité au centre parmi les quatre destinations prioritaires. [Vietnam Tourism](https://vietnam.travel/place-to-go/southeastern-vietnam/ho-chi-minh-city/) |
| Vancouver | 209 restaurants, 7 hébergements, 0 attraction | Downtown–Waterfront 521 / 90 / 12. | Comparer le centre touristique, le front de mer et les secteurs reliés par traversée. [Destination Vancouver](https://www.destinationvancouver.com/plan-your-trip/getting-around/listings/false-creek-ferries) |
| Marne-la-Vallée | 0 attraction, 10 hébergements | Chessy 51 attractions et 21 hébergements. | Fixer la définition du produit entre agglomération et secteur touristique Chessy–Val d’Europe. Les objets d’un même parc peuvent être nombreux et méritent un dédoublonnage par site. [Disneyland Paris](https://www.disneylandparis.com/en-int/guest-services/getting-to-disneyland-paris-from-paris) |

### Îles, villes littorales et destinations composites

- **Phuket.** Le cercle actuel décrit Phuket Town. Patong passe de 160 à 298 restaurants, de 36 à 122 sorties et de 87 à 399 hébergements. Pour une offre à l’échelle insulaire, documenter au minimum le pôle historique et le littoral. Les cinq parcs et jardins de Phuket Town ne mesurent pas l’accès aux plages ou à la nature. [Tourism Authority of Thailand, Patong](https://www.tourismthailand.org/Articles/10-things-to-do-in-phuket)
- **Rhodes.** Le cercle urbain contient 229 restaurants et 134 hébergements. Lindos en compte respectivement 62 et 25. Le centre actuel est exploitable pour la ville médiévale, avec un second périmètre à définir si le produit couvre l’île et ses stations. [Visit Greece](https://www.visitgreece.gr/en/islands/Dodecanese/Rhodes)
- **Pattaya–Chonburi.** Les 941 sorties et 969 hébergements du cercle de Pattaya contrastent avec 173 et 191 à Jomtien. Ce signal est compatible avec des pôles aux offres différentes. Garder l’identité composite et décider si elle désigne Pattaya et ses plages voisines ou un ensemble plus large dans Chonburi. [Tourism Authority of Thailand](https://www.tourismthailand.org/Destinations/Provinces/Chon-Buri/464)
- **Honolulu et Denpasar.** Waikīkī passe de 2 à 84 hébergements et de 3 à 39 attractions par rapport au centre d’Honolulu. Sanur passe de 53 à 205 restaurants, de 0 à 25 sorties et de 68 à 170 hébergements par rapport au centre de Denpasar. Conserver un périmètre distinct pour la ville et les pôles balnéaires quand les deux sont pertinents, avec un libellé explicite pour éviter la confusion entre ville et île. [Go Hawaii](https://www.gohawaii.com/islands/oahu/regions/honolulu/Waikiki) · [Indonesia Travel](https://www.indonesia.travel/us/en/destination/bali-nusa-tenggara/bali/pantai-sanur)
- **Palma, Macao, Hong Kong et Singapour.** Les cercles sont utilisables pour une lecture locale. Une couverture insulaire ou territoriale demanderait des périmètres explicites. À Palma, vérifier notamment la distinction vieux centre–Playa de Palma. À Macao, distinguer le centre historique et les pôles touristiques éloignés. Pour Hong Kong et Singapour, le rayon décrit une zone du territoire et une normalisation par surface terrestre mérite un test. [Visit Palma](https://visitpalma.com/en/palma-in-3-days/) · [UNESCO, centre historique de Macao](https://whc.unesco.org/en/list/1110)
- **Delhi et Jérusalem.** Garder le centre actuel pour un prototype local. Documenter le périmètre métropolitain visé à Delhi et les limites administratives retenues à Jérusalem avant toute agrégation régionale.

**Règle de correction proposée.** Conserver le point GeoNames comme référence d’identité. Valider un ou plusieurs pôles avec une source locale et enregistrer à part géométrie, méthode et version. Comparer le rayon initial et les périmètres candidats avant décision. Pour des aires multiples, dédupliquer les objets dans l’union et comparer les densités par surface terrestre ou accessible mesurée, avec une mesure distincte des activités littorales. Un périmètre plus vaste augmente mécaniquement le volume brut. Éviter de choisir un repère sur la seule base du maximum de comptages.

## 4. Exploitabilité proposée

| Statut | Destinations | Usage proposé |
|---|---|---|
| À revoir avant classement touristique comparable, **14** | Dubaï, Punta Cana, Cancún, Hô Chi Minh-Ville, Vancouver, Marne-la-Vallée, Honolulu, Denpasar, Phuket, Rhodes, Pattaya–Chonburi, Zhuhai, Riyad, La Mecque | Les onze premières ont un test de sensibilité documenté. Les trois dernières demandent une vérification de périmètre et de tags avant interprétation. |
| Exploitables pour exploration avec restrictions, **4** | Édimbourg, New York, Abou Dhabi, Médine | Suspendre l’usage de « Parcs et jardins » pour Urbanité à Édimbourg et New York. Vérifier les zéros d’Abou Dhabi pour musées et monuments et de Médine pour sorties et monuments avant de s’appuyer sur ces champs. |
| Exploitables pour exploration au niveau du quartier, **82** | Les autres destinations du catalogue | Tester les indicateurs candidats, en conservant les avertissements locaux sur le périmètre et la couverture. Les nombres bruts restent des observations de quartier. |

Ces statuts sont des priorités de travail pour le prototype. Les 100 fiches restent intégralement dans le catalogue. Les résultats des tests géographiques sont dépendants du périmètre choisi, y compris lorsqu’ils sont élevés.

## 5. Indicateurs à préparer pour les cinq dimensions

| Dimension | Signal OSM actuel | Indicateur à préparer et données complémentaires |
|---|---|---|
| **urbanite** | Restaurants et lieux de sortie comme signaux d’activité. Parcs et jardins comme inventaire de formes vertes. | Part de surface bâtie, densité des intersections piétonnes et accès aux transports. Calculer séparément la part d’espaces verts accessibles et les distances aux plages, bois ou sentiers. Ajouter polygones, accès et masque terre/eau. |
| **intensite** | Musées, monuments, attractions, lieux culturels. | Mesurer le nombre de sites distincts et accessibles dans un temps de trajet, leur concentration et la variété d’activités possibles. Ajouter horaires, réseau piéton/transports et événements. Les objets cartographiés ne décrivent que partiellement les activités faisables en une journée. |
| **social** | Restaurants et bars, pubs et discothèques groupés. | Densité et diversité des lieux publics de rencontre par surface accessible. Séparer cafés, marchés, lieux communautaires et sorties nocturnes, puis intégrer horaires et contexte culturel. Une densité de lieux ne mesure pas les interactions entre voyageurs. |
| **confort** | Hébergements cartographiés, tous types confondus. | Ventiler hôtels, auberges, appartements et complexes. Ajouter gamme de prix, équipement, accessibilité, capacité et proximité des transports ou services. Vérifier les étoiles OSM lorsqu’elles existent et compléter par des sources autorisées. Le nombre d’adresses ne mesure ni la qualité ni la disponibilité. |
| **decouverte** | Musées, monuments, attractions et lieux culturels. | Distinguer incontournables et lieux de vie locale, conformément au questionnaire. Ajouter patrimoine protégé, marchés, quartiers et sites de culte visitables. Utiliser des listes officielles ou des signaux de fréquentation pour mesurer la notoriété. Dédoublonner les sites déjà utilisés pour Intensité. |

Un champ OSM à zéro décrit l’absence d’objet correspondant aux filtres dans le fichier et le rayon interrogés. Pour les futurs indicateurs, conserver à part la source, le périmètre, le degré de couverture et les décisions de validation. Éviter de remplacer un signal incertain par un zéro de préférence.

## Reproduire les contrôles

Le [script d’audit](../src/enrichment/audit_destinations.py) fonctionne en lecture seule. Depuis `apps/ai-service`, utiliser l’interpréteur du projet. L’option GeoNames prend l’archive originale et le contrôle PBF optionnel requiert `osmium`, `shapely` et les mêmes instantanés. Le JSON émis détaille tous les signaux statistiques et les huit résultats par scénario.

```bash
python -m src.enrichment.audit_destinations
python -m src.enrichment.audit_destinations --geonames-export /chemin/cities500.zip
python -m src.enrichment.audit_destinations --geonames-export /chemin/cities500.zip --pbf-dir /chemin/extraits
```

Empreinte SHA-256 du catalogue audité

```text
6b4a5d3c9a72caa43c1dcbd179c62fd136c0b8b271df7bea7e196d3f90acb01a
```
