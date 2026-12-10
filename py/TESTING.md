# Test prints Fachwerk v4.1 – what to print, what to check, what to tune

Regenerate: `python3 testfit.py && solidcraft-cli run testfit.json` (in the project folder). All STLs are already in print orientation.
Print with the prescribed settings (`PRINT_SETTINGS` in `system.py`): PLA (or the material you plan to use), 0.4 nozzle, 0.2 mm layers, 3 walls, 5 top / 4 bottom layers, 15 % gyroid, **no supports**. The elephant-foot chamfer is modelled now – leave the slicer's elephant-foot compensation off.

File names are German (they are referenced by `testfit.py`): *gehaeuse* = case, *schublade* = drawer, *schlitzprobe* = slot probe, *kamm* = comb, *schwalbe gross/klein* = large/small dovetail, *stapelrippe* = stacking rib, *etikett(probe)* = label (probe).

## What to reprint for v4.1
| File | Qty | Reprint? | Orientation | Checks |
|---|---|---|---|---|
| 01_gehaeuse_1x1x2_2x | 2 | no (v4.0 fine) | back plate down (as exported) | Multiconnect (open at bottom, lead-in, no more intrusion), stacking rib/groove, glide strips, stop, detent bumps, magnet slots, elephant-foot chamfer |
| 07_griffprobe_A1_B2 + 07_griffprobe_dummy_unten | 1 each | done – A chosen | standing on the foot / flat (as exported) | the two pull variants with a dummy front 3 mm below (see step 0) |
| 02_schublade_1x1x2_2x | 2 | **yes** | floor down | **new hook pull with bow (variant A)** (no supports, 10 mm bridge), spring fingers and detent, magnet block with slot, cove wall/front, Gridfinity 1×2 |
| 03_schlitzprobe_onramp_h3 | 1 | optional | back down | on-ramp with the deeper head space (`MC_SAG`) |
| 04_kamm_schwalbe_gross_A/B | 1 each | no (0.15 confirmed) | flat | large dovetail |
| 05_kamm_schwalbe_klein_A/B | 1 each | **yes**, if not yet done for v4.0 | standing (as exported) | small dovetail, new steps around 0.20 |
| 06_kamm_stapelrippe_A/B | 1 each | **yes**, if not yet done for v4.0 | flat, rib up | stacking rib, new steps around 0.20 |
| 08_etikettprobe_front + 08_etikett_fachwerk | 1 each | **new** | front standing on its foot / label face up (as exported) | label field with 45° undercut ends (44 mm, as on b = 2) and the printed clip-in label (see step 10) |

Combs: the dots next to each socket give the step. Insert tenon piece B into each socket and note the best step.

| Comb | 1 dot | 2 dots | 3 dots | Parameter |
|---|---|---|---|---|
| Dovetail large | 0.10 | **0.15** | 0.20 | `JOINT_CL` |
| Dovetail small | 0.15 | **0.20** | 0.25 | `JOINT_CL_S` |
| Stacking rib | 0.15 | **0.20** | 0.25 | `RIB_CL` |

**Bold** = current value (comb = current value ± 0.05). Target: the dovetail slides in by hand with light pressure and does not wobble; it gets glued later (CA gel), so the clearance is also the glue gap. The rib should drop in without force and have no noticeable side play.

## Procedure
0. **Grip probe (07):** set the front piece on the two pads of the dummy – the faces are flush and the gap is the real 3 mm reveal. One dot = **A** (bow: finger from the front under the lip, tip hooks up behind it), two dots = **B** (channel fully in front: finger from below). For each: can one finger get in without the thumb, and does it hold when you pull? Report which one (and whether it should be wider / deeper) – it then goes into the drawer and 02 is printed. **Done: A felt better and is now the system pull.**
1. **After printing:** nothing to remove – the pull prints without supports. The pointed roof of the finger channel should be clean; a little sag at the apex is harmless.
2. **Multiconnect:** screw two connectors to the board on the 50 pitch, one above the other, i.e. 25 mm height offset.
   - Slide case 1 down onto the lower connector, case 2 onto the upper one. Tilt the top of the case slightly away from the board at the start – the lead-in at the slot bottom catches the connector head.
   - Check: the rib drops into the groove as you slide down, the fronts line up, the 3 mm reveal is even.
   - Optional: test the on-ramp with the slot probe – press it against the wall at the widening and slide it down 25 mm.
3. **Magnets (optional):** Ø6 × 3 mm, drop them into the slots from above – nothing to press.
   - Case: the two slots are at the back of the case top. Drop the magnets in **before** you put the next case on top (it covers the slots).
   - Drawer: the slot is in the block behind the back wall, open at the top.
   - Polarity is your choice: check with two magnets that each case/drawer pair attracts. Use the same orientation everywhere if drawers should swap between cases.
4. **Insert the drawer:** both noses spring in at the case edge. Shortly before the front stops it must click (detent).
5. **Detent and stop:**
   - The drawer opens **with one finger in the pull alone** (finger from below into the channel, pulling on the lip), even with a drawer front directly above and below.
   - It stops at approx. 70 mm extension; fully extended and loaded at the front it does not tip.
   - To remove it, pull firmly – the stop gives way.
6. **Drawer run:** the drawer slides with even, light resistance along the whole travel (v3.1 was stiff from elephant foot).
7. **Shake test:** shake stacked cases on the board firmly. The drawers stay closed – once with, once without magnets.
8. **Gridfinity:** place two 1×1 bins one behind the other on a baseplate. Bare bins have about 1.5 mm side play by design (the space is sized for a baseplate, 42·n + 0.5). With the printed-in baseplate (`plate`, not part of the standard test print): a bin drops into every pocket without force, stands on the floor and does not rock; the 0.3 mm ridges between the pockets are clean.
9. **Measure if you can:** magnet pull per pair (a luggage scale on the drawer front, magnets only, detent removed or noses pressed in). The estimate is 4.5 N.
10. **Label (08):** bow the label slightly (middle towards you), set both ends under the edges of the field and press the middle until it snaps flat. Check: it snaps in without breaking, sits flat, does not fall out when you shake the front, and comes out again with a fingernail at one end. The letters are clean (no strings between them). A paper sticker (from the generator's sticker sheet) fits the field too. Optional: print the label with a filament change at 1.1 mm for coloured letters.

11. **Case panels (v4.2, from the generator, not in `testfit.py`):** print a **2 × 2 × 4 case with "Truss"** (≈ 120 g) and a drawer.
    - Print: the diamonds stand on a corner – the tips must be clean, no drooping strands; the 45° roof at the front end of the thin fields is clean.
    - Stiffness: hang the case, put ≈ 2 kg in the drawer, pull it fully out and leave it for 24 h. Measure how far the front edge of the case sags compared with an unloaded case (a light or solid case for comparison if you have one). Press the floor and top between the strips with a thumb – it may give a little, it must not crackle.
    - Racking: push the open drawer sideways at the front – the case front must stay square.
    - Report sag in mm and anything that bends visibly – the strip widths (`PANEL_*`) and the strut width (`TRUSS_W`) are the screws to turn.

## What to tune if …
| Finding | Parameter in `system.py` | Direction |
|---|---|---|
| Drawer jams sideways / too much play | `C_SIDE` (0.35) | ± 0.1 |
| Detent too stiff / too weak | `DETENT_H` (0.3) | ± 0.1 |
| Stop slips through | `NUT_D` (0.9) and `NOSE_OUT` | nose + 0.2 |
| Spring finger too stiff / breaks | `FINGER_T` (1.0) | ± 0.2 |
| Magnet sticks in the slot / rattles | `MAG_SLOT_W` (6.3) | ± 0.1 |
| Magnet force too weak | `MAG_GAP` (0.5) | − 0.2 |
| Case does not slide onto the connector | `MC_SAG` (0.3) | + 0.2; if it is the width, `MC_SLOT_ADJ` + 0.1 |
| Multiconnect too tight / too loose | `MC_SLOT_ADJ` (0) | width ± 0.1 |
| On-ramp catches | `RAMP_R` (10.45) | + 0.2 |
| Front touches neighbouring front | `REVEAL` (3.0) | — check C_SIDE first |
| Label does not snap in / falls out | `LABEL_CL` (0.15) | + 0.05 / − 0.05; if it cracks when bowed, + 0.05 |
| Case sags under load / panels give too much | `PANEL_T` (3 lines), `PANEL_EDGE` (7), `PANEL_SPINE` (13); for truss `TRUSS_W` (2.5) | strips + 2 mm, struts + 0.5; or use Light instead of Truss |
| Truss diamonds print with drooping tips | `TRUSS_PITCH` (20) | − 4 (smaller diamonds) |

Then run `python3 system.py` (checks all rules) and `python3 testfit.py && solidcraft-cli run testfit.json`. In the web generator the same values go into Fits (per printer profile).

## Results so far
- **v3.1 (PLA, compensation off):** case did not go onto the connector (cause: magnet band reached 0.65 mm into the slot head space, plus bridge sag) · drawer stiff along the whole travel (elephant foot) · side wall tore off the front · stop overridable by pulling (kept) · detent too strong with a front above · magnets fell out of press-fit pockets · large dovetail 0.15, small 0.20, rib 0.20 · Gridfinity bare bins ≈ 1.5 mm side / 2 mm depth play (as designed) · finger pull too small. All addressed in v4.0.
- **v4.0 (PLA):** case slides onto the connector easily · drawer runs smoothly once moving · detent with spring fingers latches lightly and is right · the recessed pull at the top gave the finger no hold (only opened with the thumb on the top edge as well) → v4.1 hook pull · two outer break-away ribs were unnecessary (ribs now gone entirely) · one of two drawers clicked at the back and stopped 0.5–1 mm short of the case even without spring fingers and magnets, the other did not → treated as a one-off print variation, watch on the reprint.
- **Grip probe 07 (PLA):** variant A (bow) gives better grip than B → adopted as the system pull.
- Not yet tested: stacking under load, magnet pull, glued joint, printed label (08), case panels light/truss (v4.2, step 11). Note: `01_gehaeuse` from `testfit.py` now has light panels (thin fields); the v4.0 print without them stays valid for every fit.

## Not yet in the test parts
- Relief grooves from the warp rules are not modelled. Parts this size don't need them (no bed surface exceeds 100 mm).
- The Gridfinity locating ribs only exist from b=2 and can be switched off (generator toggle, `fins`).
- The joint only exists as a comb. Split large parts come after the comb test.
