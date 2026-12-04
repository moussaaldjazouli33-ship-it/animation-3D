# Évolution express, épisode 1 : du chat au léopard des neiges

Format : skill `tiktok-evolution-animaux`. Anglais, 9:16, environ 1:00 (202 mots, voix rapide).

## 1. Script (version resserrée de l'histoire de l'utilisateur, 225 → 202 mots)
Voir `script.txt`. Changements par rapport à l'original :
- phrases raccourcies pour tenir en 1 minute ;
- « five-inch » et « thirty feet » écrits en toutes lettres, pour que la voix les prononce bien.

## 2. Évolution du personnage (états successifs)
| État | Apparence | Utilisé dans les plans |
|---|---|---|
| E0 | Chat noir domestique, poils courts, grands yeux jaunes | 01, 02, 03 (début) |
| E1 | Fourrure grise fumée épaisse avec taches sombres en rosettes, petites pattes | 03 (fin), 04, 05 (début) |
| E2 | E1 avec de grandes pattes larges et poilues | 05 (fin), 06–10 (début) |
| E3 | E2 avec des pattes arrière musclées | 10 (fin), 11–13 (début) |
| E4 | Léopard des neiges complet, avec la longue queue épaisse | 13 (fin), 14–16 |

Références à générer : **C1** chat noir (E0) et **C2** léopard des neiges (E4), en fiches 3 vues. Les états intermédiaires sont obtenus en modifiant l'image de départ du plan précédent.

## 3. Bloc de style (au début de chaque prompt image)
`3D animated feature film still, stylized cartoon animal with soft detailed fur, big expressive eyes, exaggerated funny facial expression, simple empty snowy mountain landscape, bright high-key daylight, soft blue-white palette, falling snow particles, high-end 3D render, vertical 9:16, no text`

Négatif : `realistic photo, human, person, text, letters, numbers, watermark, logo, extra legs, extra tail, two heads, deformed, morphing face, blurry, low quality`

## 4. Découpage (16 vidéos Kling)
Légende : I2V = Image to Video (une image de départ). SE = Start + End Frame (morphing).

| # | Texte | Visuel | Type | Habillage (au montage) |
|---|---|---|---|---|
| 01 | If a cat were abandoned… Mount Everest | Le chat noir tombe dans le cadre, atterrit dans la neige au sommet, regarde autour de lui | I2V | « ? », carte « MOUNT EVEREST / 29,032 FT » |
| 02 | …freeze solid like an ice cube | Le chat grelotte et se couvre de givre jusqu'à geler | SE | ⚠️ FREEZING, thermomètre bleu |
| 03 | So its body would start to evolve… thermal blanket | Fourrure noire qui devient épaisse, grise et tachetée | SE | ✅ THERMAL BLANKET, cote « 5 IN » |
| 04 | But its tiny paws would still sink… | Il s'enfonce dans la neige jusqu'au ventre | I2V | ⚠️ SINKING, flèches rouges vers les pattes |
| 05 | So they'd grow wider… snowshoes | Gros plan : petites pattes qui deviennent larges et poilues | SE | ✅ SNOWSHOES |
| 06 | Now it walks across the snow without sinking | Il marche sur la neige sans s'enfoncer | I2V | |
| 07 | But every breath is dangerous… lungs to ice | Corps translucide en rayons X, poumons qui givrent en bleu | I2V | ⚠️ FREEZING AIR, étiquette LUNGS |
| 08 | So its nose would become a natural heater… | Rayons X : le nez rougeoie, l'air chaud descend vers les poumons | I2V | ✅ NATURAL HEATER, étiquette NOSE |
| 09 | But now it needs food… wild sheep… steep cliffs | Mouflons sur une falaise abrupte, le chat lève la tête, affamé | I2V | ⚠️ NO FOOD |
| 10 | So its back legs would turn into powerful springs | Gros plan : pattes arrière qui deviennent musclées | SE | étiquette SPRINGS |
| 11 | …launching it nearly thirty feet through the air | Saut immense d'un rocher à l'autre | I2V | ✅ 30 FT |
| 12 | But how does it keep its balance midair? | En plein saut, il bascule et agite les pattes | I2V | ⚠️ « ? » |
| 13 | Its tail would grow as long as its body… | La queue courte devient longue et épaisse | SE | ✅ BALANCING POLE |
| 14 | And when it drops to minus forty… | Nuit bleue, il s'enroule et cache son visage dans sa queue | I2V | thermomètre « -40° » |
| 15 | Now, even in a blizzard… catches its prey | Blizzard : il bondit sur le mouflon | I2V | ✅ DINNER |
| 16 | Evolution complete. You've just created a real snow leopard! | Gros plan final : le léopard des neiges, grimace fière ou drôle | I2V | |

Coût : 16 vidéos × 125 = 2 000 crédits, plus les images.
