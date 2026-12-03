# Épisode 2 — « The Other Plane » (1:00 – 1:05, même voix, ANGLAIS, fin A/B)

Suite directe de l'épisode 1 (même univers NOCTÉA, vol NX 0347, mêmes personnages et fiches
`../ep01-vol-de-nuit/references/`). Structure « épisode suivant » du skill :
rappel du choix → branche A (fatale) → **Let's rewind.** ⏪ → branche B → nouveau choix A/B.

## 1. Script voix off (175 mots → ~1:03 avec « Adam – Radio Announcer », comme l'ép. 1)

À coller tel quel dans ElevenLabs (mêmes réglages que l'ép. 1) :

```
Did you rip off your mask… or look out the window?
If you ripped off your mask… the light hits your eyes, and every passenger is already turned toward you.
Masks off. Black faces. Glowing eyes. All smiling.
The flight attendant leans in: "Welcome to the crew."
In the dark window, your own reflection stares back… with glowing eyes.
Let's rewind.
If you looked out the window… there is no ocean.
Just another plane, flying right beside yours. Window to window.
And in the seat across from you… is you. Asleep. Mask on.
The little girl whispers: "That's the real flight. Your body is still over there."
The speakers crackle: "Passenger in seat thirty-two C… please remain seated."
The lights go out. Footsteps in the aisle. Faster this time.
The girl presses something into your hand. A boarding pass.
Your name… already crossed out. In red.
The flashlight finds your row. Then your seat.
Two choices. Knock on the window to wake yourself up… or follow the girl to the cockpit. What would you do?
```

Lore ajouté : l'avion de l'ép. 1 est un « double » ; le vrai vol (et ton vrai corps) vole à côté.
Ceux qui enlèvent leur masque deviennent l'équipage (tête noire, yeux lumineux). Ton siège : **32C**.

## 2. Découpage (16 blocs) — ♻️ = plan de l'ép. 1 réutilisé · 🎬 = vidéo Kling · 🖼️ = image fixe animée au montage

| # | Voix | Plan | Source | Son |
|---|---|---|---|---|
| 01 | Did you rip off your mask… or look out the window? | Plan 19 de l'ép. 1 + étiquettes A/B qui réapparaissent | ♻️ plan19 | Note tenue |
| 02a | If you ripped off your mask… the light hits your eyes | Gros plan héros qui arrache son masque, flash blanc | 🖼️ **I1** | Arrachement + flash |
| 02b | and every passenger is already turned toward you. | Rangées de passagers tournés vers la caméra | 🎬 **V1** | Boom grave |
| 03 | Masks off. Black faces. Glowing eyes. All smiling. | Suite de V1 (masques tombés, têtes noires, yeux blancs) | 🎬 **V1** | Drone qui monte |
| 04 | The flight attendant leans in: "Welcome to the crew." | Hôtesse penchée, yeux qui brillent | ♻️ plan11 | Chuchotement réverb |
| 05 | In the dark window, your own reflection… glowing eyes. | Reflet du héros dans le hublot : tête NOIRE, yeux blancs | 🖼️ **I2** (zoom lent) | Boom + coupure |
| 06 | Let's rewind. | Effet VHS ⏪ : plans 05→01 en accéléré inversé | montage | Bande qui rembobine |
| 07 | If you looked out the window… there is no ocean. | Le hublot de l'ép. 1 | ♻️ plan06 (2 s) | Vent qui s'arrête |
| 08 | Just another plane, flying right beside yours. Window to window. | Un 2ᵉ avion NOCTÉA collé au nôtre, hublots éclairés | 🖼️ **I3** (pan lent) | Réacteurs lointains |
| 09 | And in the seat across from you… is you. Asleep. Mask on. | À travers les deux hublots : le héros endormi masqué, la fillette à côté | 🎬 **V2** | Battement cardiaque |
| 10 | The little girl whispers: "That's the real flight…" | La fillette relève son masque, yeux ouverts | ♻️ plan18 | Chuchotement proche |
| 11 | The speakers crackle: "Passenger in seat 32C… remain seated." | Haut-parleur | ♻️ plan07 | Voix radio |
| 12 | The lights go out. Footsteps in the aisle. Faster this time. | Bandeaux qui s'éteignent (plan 08 inversé) → hôtesse dans l'allée | ♻️ plan08 ⟲ + plan09 (accéléré) | Clacs + pas rapides |
| 13 | The girl presses something into your hand. A boarding pass. | Moufle blanche qui glisse une carte dans la main grise | 🎬 **V3** | Papier |
| 14 | Your name… already crossed out. In red. | Carte d'embarquement vierge ; j'incruste le texte + rature rouge animée | 🖼️ **I4** | Trait de stylo + boom |
| 15 | The flashlight finds your row. Then your seat. | Faisceau qui balaie les rangées | ♻️ plan10 | Clic de lampe |
| 16 | Two choices. Knock on the window… or follow the girl to the cockpit. | Plan large : héros au hublot, fillette dans l'allée qui montre l'avant | 🖼️ **I5** + étiquettes A/B | Montée puis coupure |

Étiquettes finales : **A · KNOCK ON THE WINDOW** (cible : hublot) / **B · FOLLOW THE GIRL** (cible : fillette).
Pendant chaque branche, l'étiquette du choix en cours reste en haut au centre.

## 3. Kling — à générer (≈ 3 vidéos + 8 images)

Mêmes règles que l'ép. 1 : **bloc de style** au début de chaque prompt, **une seule image de
référence** (celle du personnage principal), tête décrite en premier, pas de texte dans l'image,
format **9:16**, vidéo **5 s, 720p, audio OFF**, 1 variante.

**Bloc de style :**
```
3D animated film still, minimalist vinyl toy characters with glossy white spherical heads, simple black dot eyes and line mouth, mitten hands, cinematic low-key lighting, cold desaturated blue-grey palette, deep blacks, rare saturated accents, shallow depth of field, soft volumetric haze, high-end 3D render, vertical 9:16.
```

**Prompt négatif :**
```
realistic humans, human skin, detailed faces, nose, ears, hair, extra limbs, extra fingers, morphing, face distortion, melting, flicker, text, letters, subtitles, watermark, logo text, bright colorful cartoon, low quality, blurry
```

### Images fixes (Kling Images, 9:16) — je les anime au montage

| Code | Réf. | Prompt IMAGE (après le bloc de style) |
|---|---|---|
| **I1** | R1 | close-up of a small white vinyl toy figure with a perfectly round glossy white ball head, no skin, no hair, no nose, charcoal grey hoodie with white drawstrings, pulling a navy sleep mask with two silver crescent moons off his face with one mitten hand, eyes squinting, harsh white flashlight glare from the right, dark airplane cabin behind |
| **I2** | R1 | reflection in a dark airplane window at night: a vinyl toy figure in a charcoal grey hoodie with white drawstrings, but his round head is matte black with two glowing cold-white eyes, rain droplets on the glass, black night sky behind, eerie, close-up |
| **I3** | R4 | view from an airplane window at night: a second identical passenger airplane flying extremely close beside ours, wingtip almost touching, its row of oval windows warmly lit from inside, dark clouds below, moonlight, no ocean |
| **I4** | — | macro of a blank paper boarding pass held in a grey mitten hand, navy and silver design with a small crescent moon logo, empty white fields, no text, no letters, dim blue cabin light |
| **I5** | R1 | wide shot inside a dark airplane cabin: a small white vinyl toy figure with a round glossy white ball head in a charcoal grey hoodie sitting by the window, one mitten hand raised against the glass; in the aisle, a small white vinyl toy figure with a round glossy white ball head in a mustard-yellow raincoat holding a grey knitted rabbit, pointing toward the front of the plane; flashlight glow at the far end of the aisle |

### Images de départ des 3 vidéos

| Code | Réf. | Prompt IMAGE | Prompt MOUVEMENT |
|---|---|---|---|
| **V1** | R3 | dark airplane cabin seen from a seat, rows of passengers in navy seats all turned around facing the camera; passengers are vinyl toys with matte black spherical heads and two glowing cold-white eyes and thin glowing white smiles, no human heads, navy sleep masks hanging around their necks, flight attendant (chunky vinyl toy proportions, burgundy uniform) standing in the aisle | the passengers slowly tilt their heads in unison, their eyes and smiles glow brighter, very slow push-in, nobody else moves |
| **V2** | R1 | through our airplane window into the window of another plane flying right beside it, inside: a small white vinyl toy figure with a perfectly round glossy white ball head, no skin, no hair, charcoal grey hoodie, asleep against the window with a navy sleep mask with two silver crescent moons over his eyes; next to him a smaller white ball-head vinyl toy figure in a mustard-yellow raincoat, also masked; both cabins dark blue | slow push-in through both windows toward the sleeping figure, the other plane drifts slightly up and down, the sleeper does not move |
| **V3** | R2 | macro shot: a small white mitten hand from a mustard-yellow raincoat sleeve placing a navy and silver paper boarding pass into a larger grey mitten hand on an armrest, dim blue cabin light, no text on the card | the small hand slowly slides the card into the bigger hand and pulls away, the bigger hand closes gently |

Négatif supplémentaire pour **V1** : `white heads, sleep masks on eyes, human faces, open mouths, teeth`.
Si V1 rate (têtes blanches) : je peux noircir les têtes au montage, comme le plan 14 de l'ép. 1.

**Budget estimé** : 3 vidéos × 125 = 375 crédits + ~8 images (I1–I5 + 3 images de départ).
Le reste vient de l'ép. 1 (8 plans réutilisés).

## 4. Étapes

1. **Toi** : génère la voix dans ElevenLabs (même voix, mêmes réglages) → envoie-moi le MP3.
2. **Toi** : génère I1–I5 et les 3 images de départ ; envoie-les-moi **avant** de lancer les vidéos.
3. **Moi** : je valide (tête, masque, pas de visage humain) ou je corrige le prompt.
4. **Toi** : lance V1, V2, V3 (5 s, 720p, audio OFF) → envoie-les-moi.
5. **Moi** : alignement de la voix, montage (rembobinage VHS, carte d'embarquement avec ton nom
   raturé, étiquettes A/B), sound design, export 1080×1920 → `export/ep02-the-other-plane.mp4`.
