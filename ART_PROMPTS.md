# Art prompts: Ottokeirkhof (what is still missing)

Every prompt below is complete: paste the `STYLE` block, then the prompt. Put the result at the path in its header;
I cut it up where needed and hook it up when you deliver. Missing files fall back to the built-in look, so nothing
breaks while you work.

```text
STYLE =
Low-poly 3D game art, flat-shaded faceted geometry, clean simple shapes, toy-like proportions, soft warm light with
gentle shadows, warm saturated colours (rust orange #E8553A, hazard yellow #FFC23D, mud brown #A47F57, grass green
#8CC063, charcoal #2A2C30), worn paint, rust patches, dents and rivets, no outlines, no photorealism, no watermark,
no text, no logos, no brand badges.
```

## Already done (no prompt needed)
Logo, loading and menu art, garage backdrop, arena dirt, pack banners, menu renders of all 7 cars, all 25 part
icons, HUD icons, fuel gauge and needle, pump icon, pump pad, jerrycan, hay bales, fire trail, and the five-view
sheets of the Zwerfotto, Roestbak and Lijkotto. Built in 3D in code (no art needed): gas pump (healthy, burning,
wrecked), pallets, radio tower, tyre piles, cones, ramps, oil puddles, crane and wrecking ball.

| # | What | Files | Used for |
|---|---|---|---|
| 1 | Five-view sheets of the 4 pack cars (player cars) | `assets/sheets/<car>.png` | the car in the race **and** the garage view |
| 2 | Enemy and boss skins | `assets/skins/<id>-top.png` + `-side.png` | painting the enemies in the race |
| 3 | Gauge faces | `assets/ui/cluster-speedo.png`, `cluster-nitro.png` | the speed/nitro dials |
| 4 | Pit entry | `assets/pit/gate.png`, `assets/pit/driveway.jpg` | the driveway into the arena |
| 5 | Optional: enemy showcase renders | `assets/cars/<id>.png` | a future "wanted" board |

---

## 1. Player cars: five-view sheets (race + garage)

Only the **player cars** need all perspectives. Zwerfotto, Roestbak and Lijkotto are done; the four expansion-pack
cars are still missing. Deliver one sheet per car, laid out like the ones you sent:

- **Row 1:** right side (nose pointing RIGHT) · front view
- **Row 2:** left side (nose pointing LEFT) · back view
- **Row 3 (or a column on the right):** top view, straight down
- All views **orthographic** (no perspective), the same scale, wheels drawn, plain white or transparent background,
  a clear gap between the views.
- **Nothing on the roof**: no turret, guns, light bars or roof racks. The game adds its own turret and roof parts,
  and anything painted there has to be painted out (that's what blurred the roofs of the first three).

```text
=== assets/sheets/mini.png · Mini Cooper (Britland pack) · about 1450×1100 ===
STYLE + Orthographic five-view vehicle turnaround sheet on a plain white background, same scale in every view,
clear gaps between views: row 1 right side view (nose pointing right) and front view, row 2 left side view (nose
pointing left) and back view, row 3 top view seen straight down. The car: a small red classic Mini rebuilt as a
demolition-derby car, faded Union Jack paint on the bonnet, cream racing number 11 in a circle on the doors and
bonnet, mesh welded over the rear windows, a stubby steel bumper bar, a mismatched primer-grey wing, rust patches and
dents, chunky little wheels. Nothing mounted on the roof: clean empty roof.

=== assets/sheets/taxi.png · London taxi (Britland pack) · about 1450×1100 ===
STYLE + Orthographic five-view vehicle turnaround sheet on a plain white background, same scale in every view,
clear gaps between views: row 1 right side view (nose pointing right) and front view, row 2 left side view (nose
pointing left) and back view, row 3 top view seen straight down. The car: a black London cab rebuilt as a
demolition-derby car, a checkered yellow-and-black stripe along the sides, big chrome grille with a welded bull bar,
mesh over the windows, cream racing number 32 in a circle, dents, scratched paint and rust on the sills. Nothing
mounted on the roof (no TAXI light): clean empty roof.

=== assets/sheets/f1.png · Formula 1 (Da rappe wè pack) · about 1450×1100 ===
STYLE + Orthographic five-view vehicle turnaround sheet on a plain white background, same scale in every view,
clear gaps between views: row 1 right side view (nose pointing right) and front view, row 2 left side view (nose
pointing left) and back view, row 3 top view seen straight down. The car: a battered red open-wheel formula racer,
long pointed nose, front and rear wings with hazard-yellow end plates, a halo over the cockpit, exposed suspension
arms, fat slick tyres, cream number 1, scuffed panels and a few bolted-on repair plates. Nothing mounted above the
cockpit besides the halo.

=== assets/sheets/safety.png · Safety Car (Da rappe wè pack) · about 1450×1100 ===
STYLE + Orthographic five-view vehicle turnaround sheet on a plain white background, same scale in every view,
clear gaps between views: row 1 right side view (nose pointing right) and front view, row 2 left side view (nose
pointing left) and back view, row 3 top view seen straight down. The car: a silver sports saloon turned derby safety
car, yellow-and-black hazard chevrons along the sides and rear, a low bolted-on rear spoiler, a steel front bumper
bar, cream number 0 in a circle, dents and scrapes. Nothing mounted on the roof (no light bar): clean empty roof.
```

## 2. Enemy and boss skins (race only: top + side)

Enemies are only seen from above in the race, so they need two images each:
- **Top** `1024 × about 512`, straight down, nose pointing RIGHT, the car filling the frame, transparent background.
- **Side** `1024 × about 330`, straight side profile, nose pointing RIGHT, **wheels drawn**, transparent background.
- The same car in both, same paint and number.

```text
=== assets/skins/rust-top.png + rust-side.png · enemy: rammer ===
STYLE + Orthographic game car texture, nose pointing right, no perspective, fills the frame, transparent background.
A rusty olive-green (#7F8F3A) 1980s compact sedan rebuilt as a rammer: a heavy steel ram bar bolted across the nose,
a mismatched primer-grey door, cracked windows, number 13 in a cream circle, mud splashes on the lower half.
[TOP: seen straight from above] / [SIDE: straight side profile with wheels]

=== assets/skins/spit-top.png + spit-side.png · enemy: gunner ===
STYLE + Orthographic game car texture, nose pointing right, no perspective, fills the frame, transparent background.
A teal (#3F8A8F) boxy station wagon turned into a gunner car: welded mesh over the side windows, a mounting plate and
a stubby purple-tinted gun on the roof, ammo boxes strapped to the rack, purple paint splashes, number 07.
[TOP: seen straight from above] / [SIDE: straight side profile with wheels]

=== assets/skins/thief-top.png + thief-side.png · enemy: fuel thief ===
STYLE + Orthographic game car texture, nose pointing right, no perspective, fills the frame, transparent background.
A lime-green (#5FBF4A) small hot hatch with racing stripes, a red siphon hose coiled on the roof, two stolen jerrycans
strapped to the back, a cartoon masked fuel-drop sticker, number 66.
[TOP: seen straight from above] / [SIDE: straight side profile with wheels]

=== assets/skins/brute-top.png + brute-side.png · enemy: brute ===
STYLE + Orthographic game car texture, nose pointing right, no perspective, fills the frame, transparent background.
A mustard-yellow (#E0A92A) huge old pickup truck with armour plates welded over the doors, a cage over the windows, a
massive steel front bumper, chains in the bed, hazard stripes on the tailgate, number 99.
[TOP: seen straight from above] / [SIDE: straight side profile with wheels]

=== assets/skins/harvester-top.png + harvester-side.png · boss: De Pikdorser ===
STYLE + Orthographic game vehicle texture, nose pointing right, no perspective, fills the frame, transparent
background. A golden-yellow (#E0B040) rusty combine harvester, enormous, a wide header in front with saw blades bolted
to the reel, straw stuck everywhere, a cab with cracked glass, hazard stripes on the corners.
[TOP: seen straight from above] / [SIDE: straight side profile with wheels]

=== assets/skins/monster-top.png + monster-side.png · boss: Den Dikken Bompa ===
STYLE + Orthographic game vehicle texture, nose pointing right, no perspective, fills the frame, transparent
background. A purple (#7A3AB0) monster truck lifted high on a chassis with huge tyres, flame decals, a roll cage, a
skull-shaped radiator grille, number 1 in a cream star.
[TOP: seen straight from above] / [SIDE: straight side profile with wheels]

=== assets/skins/tow-top.png + tow-side.png · boss: De Takelwagen ===
STYLE + Orthographic game vehicle texture, nose pointing right, no perspective, fills the frame, transparent
background. An orange (#E8A020) heavy tow truck with an amber light bar on the cab, a winch and boom on the back with a
big steel hook, chains, hazard chevrons on the rear, dents and rust.
[TOP: seen straight from above] / [SIDE: straight side profile with wheels]
```

## 3. Gauge faces

```text
=== assets/ui/cluster-speedo.png · 1024×1024 · transparent ===
STYLE + Game HUD gauge face, front view, a round chrome-rimmed speedometer from an old rally car: black face, cream
numerals 0 to 240 in steps of 20, a red zone from 200 up, a small empty rectangular window low in the centre (for the
lap number), scratched glass, four bolts on the bezel. No needle (the game draws it).

=== assets/ui/cluster-nitro.png · 512×512 · transparent ===
STYLE + Game HUD gauge face, front view, a small round nitro pressure gauge: black face, a blue arc from empty to
full, the letters NOS small at the bottom, chrome bezel with two bolts, scratched glass. No needle.
```

## 4. Pit entry

```text
=== assets/pit/gate.png · 1024×512 · transparent ===
STYLE + Seen straight from above: a scrapyard entrance gate made of two rusty sliding chain-link panels with
hazard-striped steel posts and a warning light on each post, fills the frame.

=== assets/pit/driveway.jpg · 512×2048 · seamless top to bottom ===
STYLE + Seen straight from above: a muddy dirt driveway with deep tyre ruts, puddles, gravel and oil stains, the
edges lined with half-buried tyres, tiling seamlessly from top to bottom.
```

## 5. Optional: enemy showcase renders

Same framing as the menu cars in `assets/cars/`: 960×520, three-quarter front view from slightly above, the car on a
round patch of dirt with a few grass tufts, on a plain flat green background (the game cuts it out).

```text
=== assets/cars/rust.png ===  STYLE + (that framing) The olive-green rammer sedan: steel ram bar, primer-grey door, number 13.
=== assets/cars/spit.png ===  STYLE + (that framing) The teal gunner station wagon: roof gun, window mesh, ammo boxes, number 07.
=== assets/cars/thief.png === STYLE + (that framing) The lime-green fuel thief hot hatch with a coiled red siphon hose and jerrycans, number 66.
=== assets/cars/brute.png === STYLE + (that framing) The mustard armoured pickup with a massive bumper and chains, number 99.
```
