# Parallel gripper: DS3218 (primary) / MG995 (with shim) servo mount

Original: "Parallel-finger robotic gripper" (MakerWorld 2096467, GrabCAD parallel-finger-robotic-gripper-1), designed for an STS3215.
Only the **base** (servo mount) and the **pinion** (horn coupling) were changed. Racks and fingers are the unmodified originals.
Everything was derived from the 3MF geometry; nothing was test-printed or test-fitted. **Do not treat as printable until the "measure before printing" list below is done.**

## Files
| File | What |
|---|---|
| `base_universal.stl` | modified base, keyed to the DS3218, print orientation (open/rail side up, as the designer printed it) |
| `pinion_universal.stl` | modified pinion, servo-side face on the bed |
| `shim_mg995.stl` | two pads, 3.75 mm, under the MG995 tabs (DS3218 needs none) |
| `standoff_2p4mm_x4.stl` | 4 washers 8 mm OD x 2.4 mm under the base corner screws; the DS3218 body bottom sticks out 1.2 mm below the base, leaving a 1.2 mm underside gap |
| `rack_1.stl`, `rack_2.stl` | original racks (rack_2 is the 180-degree mirrored twin) |
| `finger_1.stl`, `finger_2.stl` | original finger (object_9 in the 3MF is a second instance of object_8) |
| `verify_*.png` | section renders (servo envelopes, pinion in mesh, pinion before/after) and `verify_5_stroke.png` (carriages closed / reference / open) |
| `../scripts/mg995/` | `params.py`, `build.py`, `verify.py` (edit parameters, rerun both) |

## Horn stack (the reference is the horn DISC face, not the spline tip)
The pinion's servo-side face sits on the top of the horn disc, so the ledge height derives from: tab underside to case top, boss height, horn gap, horn disc thickness. Parameters (`params.py`, `build.py` HORN):
| parameter | value | source |
|---|---|---|
| tab underside to case top, DS3218 | 12.7 | DS3218 PRO datasheet: 40.4 is bottom to case top (front view; the horn is drawn above it), 27.7 bottom to tab underside |
| tab underside to case top, MG995 | 10.2 | Tower Pro table C 37 minus F 26.8 |
| raised boss above case top | DS3218 1.25 (scaled from drawing), MG995 0 (unknown) | drawing / assumption |
| horn gap above boss | 0.5 | ASSUMED |
| horn disc thickness | 2.0 | ASSUMED (plastic round horn not measured) |
| spline tip above case top | 5.7 (A 42.7 minus C 37) | Tower Pro table; assumed same for DS3218 |
| hub height above disc, hub OD | 2.0 / 7.0 | ASSUMED |
| centre screw | M3 x 8, head 2.5 | ASSUMED; thread depth to be measured |
Results: horn disc top above tab underside = 16.45 (DS3218) and 12.70 (MG995). Ledge top Y=-3.40 (DS3218 tab underside), pinion face Y=13.05, **MG995 shim = 3.75 mm**. Spline tip lands 3.2 mm above the pinion face (both servos); the pinion hub recess is 7.4 dia x 3.70 deep, so it swallows it with 0.5 mm spare. Centre screw: the head bears on the counterbore floor at Y 19.65 and the spline tip is at Y 16.25, so 3.40 mm of the screw is above the shaft. An M3 x 8 inserts 4.60 mm (min 1.5 d = 4.5). M3 x 10 would insert 6.60 mm, which can bottom out. The shaft thread depth is **not sourced** for either servo: max safe length = 3.40 + thread depth - 1.0 mm. Measure the depth, or use M3 x 8 only if the depth is >= 5.6 mm.
This replaces my first version, which keyed the base to the spline tip and wrongly compared the DS3218 "40.4" (case top) with the MG995 spline tip. The direction flipped: the DS3218 sits higher relative to its tabs, so the base is keyed to it and the **MG995 gets the shim**.

## Dimensions used and sources
Measured from the 3MF (trimesh, object-local frames; the plate layout was not used):
- Pinion: 16 teeth, module 1.5, pitch radius 12.0, OD 27.0 (26.66 along the axes), root radius 10.126, 10 mm wide. Old interface: bore 6.5 x 3.4 deep, centre hole 3.2, four 3.2 holes on a 14.0 mm bolt circle at 49.2 deg + 90 deg steps, 5.5 counterbores 3.4 deep on the outer face.
- Rack: tooth pitch 4.712 mm, tip-to-root 3.375, full-height tooth band 10.0 mm.
- Base: cavity X -24.0..35.5, Z +-20.0, floor Y=-24.0 (wall 5.9 thick), rail seat Y=25.1, rail screw holes at X=-45,-30,45 (15 mm pitch), shaft opening O6.1 at (0,0), old STS3215 holes O2.7 (O4.5 cbore) at X=8.30/32.75, Z=+-10.25.
- Pinion plane: rack plate underside = carriage top = rail seat 25.1 + MGN7C H 8.0 = Y 33.1; rack full-tooth band is local z -20.05..-10.05, so the pinion occupies **Y 13.05..23.05** (centre 18.05), axis X=0, Z=0. Cross-checks that passed: (a) rack tooth tip sits 10.625 from the rack's carriage centreline = pinion root-to-tip geometry with 0.125 backlash, (b) pinion meshes both racks with ~0 mm3 overlap (0.295 mm3 for rack_2), (c) rack leg back face at 19.0 vs cavity wall 20.0, (d) MGN7C hole pattern 12 x 8 matches the rack plate holes. This is derived, not read from an assembly (the 3MF has none); the Y position depends on the rail seat and carriage height.

Sources (all fetched this session):
- MGN7C: HIWIN MG Series catalog G99TE24-2410, https://s3.amazonaws.com/www.motionusa.com/hiwin/2025/MG%20Series-2025.pdf : H=8, H1=1.5, W=17, B=12, C=8, L=22.5, rail WR=7, HR=4.8, P=15, E=5, rail bolt M2x6.
- DS3218: Dsservo "DS3218 PRO Red" datasheet, https://itgresa.com/wp-content/uploads/2025/10/DS-Servo-20kg-DS3218-PRO-datasheet-PDF.pdf (same file the coordinator named at dsservo.com): body 40 x 20 x 40.5, 54.5 across tabs, hole pitch 49.5 (x) by 10 (z), 40.4 bottom to case top (horn drawn above it), 27.7 bottom to tab underside. Shaft-to-body-end (10.0), hole offsets (shaft to near hole 14.8) and the two-holes-per-end layout were **scaled from the drawing (+-0.3 mm)**, not stated numerically.
- MG995: Tower Pro product table, https://towerpro.com.tw/product/mg995/ (page shows MG996R, "an upgraded version of MG995"): A 42.7 (spline tip), B 40.9, C 37, D 20, E 54, F 26.8 (bottom to tab underside). Outer size 40.7 x 19.7 x 42.9 from the MG995 datasheet (https://iarduino.ru/lib/cd4c7a894318c9658717c2409e0e3ddd.pdf). **Unsourced for MG995:** tab hole spacing/diameter, tab thickness (2.8 assumed), shaft offset from the end. I assumed the standard-size pattern identical to the DS3218 drawing.
- DS3235 datasheet (same maker, same case) shows identical 49.5 / 54.5 / 27.7 / 40.4, supporting the assumption that this is a standard footprint.

## DS3218 vs MG995 fit
| | DS3218 | MG995 |
|---|---|---|
| body | 40 x 20 | 40.9 x 20 |
| tabs | 54.5 | 54 |
| bottom to tab underside | 27.7 | 26.8 |
| tab underside to case top | 12.7 | 10.2 |
| spacer under tabs | none | **3.75 mm** (+-1.5, depends on the assumed boss and gap) |
| body bottom Y (outer face -29.9) | -31.10, **protrudes 1.20** | -26.45, 3.45 inside |
Underside relief: the DS3218 has none (it protrudes), the MG995 on its shim has 3.45 mm. Without the shim the MG995 would be 0.3 mm proud (bottom -30.2). Because the DS3218 protrudes 1.2 mm the base does not sit flat: put the 2.4 mm standoffs under the four corner screws (or machine a 22 x 42 relief in the mounting plate).

## What changed
Base (everything else untouched):
1. Rectangular window 41.5 x 20.6 through the -Y wall (X -10.3..31.2, Z +-10.3) replaces the STS3215 shaft opening, boss and screw pattern. The old four STS3215 holes are plugged.
2. Two ledge blocks (near X -24.5..-10.6, far X 31.7..35.9, Z +-9), top at Y=-3.40. Four O2.5 self-tapping pilot holes (M3, 12 deep) at X=-14.8/34.7, Z=+-5 (49.5 x 10 pattern).
3. Open-top slot X 35.4..38.0, Z +-10.3 in the +X wall for the far tab (servo installs from the open top). Rail seat at Z=0 on that side was X 35.5..50, now X 38.0..50 (12 mm, rail screw hole at X=45 untouched).
4. **Cable tunnel:** 8.4 wide x 5.4 tall (Y -25.2..-19.8, Z +-4.2) from the window at X=-10.2, through the near ledge block and left wall, out the -X side face (not the mounting face). Sized to the DS3218 lead: the DS3218 datasheet front view shows the lead leaving the short end on the shaft side, centre about 8.6 above the body bottom, gland 6.2 to 10.9 (scaled +-0.3). The MG995 Tower Pro drawing shows the lead at the same short end at the bottom; its height is not dimensioned, so for the MG995 (lead about 1.9 mm above the tunnel top on the shim) the lead has to bend down into the tunnel. Removes 1318 mm3, does not touch pilot holes, corner holes or the rail seat (computed). If your servo's lead is on the other end, this tunnel is wrong: the far end has no tunnel.
Rail screw holes, rack channels, outer shell, corner O3.2 holes (+-40, +-16.5): unchanged.
Pinion: teeth/OD unchanged (0.000 mm3 difference outside r=10.3). Old bore and hole pattern refilled, recut from parameters: 7.4 x 3.7 hub recess on the servo face, centre hole 3.2 with 5.5 counterbore on the outer face, four O3.2 bolt holes on the 14 mm bolt circle **with no counterbores**.
- **Bolt heads vs rail:** at PCD 14 a counterbore wider than the hole leaves under 1.5 mm to the roots, and a flush countersink is impossible (a head face of r>1.6 mm breaks the 1.5 mm web). So the sturdier choice is a small, low head: **M2 ISO 7380 button (k=1.1)** in a 0.3 mm deep, 4.0 mm head seat. Clearance head-to-rail underside = 25.10 - (23.05 - 0.3 + 1.1) = **1.25 mm**. Holes are O2.2 (screw size is an assumption: check the screws that came with the horn).
- Min web bolt hole to tooth root: **2.070 mm** below the head seat (original 0.415); the 0.3 mm deep head-seat lip is **1.174 mm** (only that top 0.3 mm is under 1.5). Min ligament hub recess to bolt holes: **2.204 mm** (original 1.501).
- If the real horn needs M3 screws: set `screw_d=3.0, cbore_d=0` in `build.py` (web 1.57 mm, heads 1.65 proud, only 0.40 mm to the rail: not recommended).

## Rack phase, carriage limit and stroke
The earlier phase (rack_1 +3.5, rack_2 +1.04) put the MGN7C blocks on top of each other: carriage centres -8.739 and +13.404, separation 22.143 mm against a 22.5 mm block (23.1 max envelope), overlap 105 mm3 on the 23.1 envelope (negative control in `verify.py`). Fixed by shifting rack_1 one tooth pitch (4.712 mm) away, so the mesh is unchanged and the jaws are centred on the pinion axis (grasp centre X=-0.34 instead of +2.0).
Measured carriage centres: rack_1 X=-12.239 and rack_2 X=+12.364 (hole pairs, 8 mm pitch, 12 mm spacing = MGN7C C/B). Full stroke checked (carriage blocks 23.1 x 17, rail, racks, base, pinion; every boolean raises on failure):
- Closed limit: carriage gap 1.00 mm (23.1 envelope): rack_1 origin at X=+0.165, rack_2 at X=-0.337, pinion turned +6.6 deg from the exported tooth orientation (positive about +Y, the direction from the servo toward the rail).
- Open limit: rack_1 at X=-19.29, rack_2 at X=+19.11 (pinion -86.3 deg). Limited by the racks touching the base at the open end (poses beyond fail) while at least two teeth stay engaged and the blocks stay on the rail.
- **Usable travel: 19.45 mm per rack, 92.9 deg of pinion rotation. Wall-face separation (inner faces of the finger walls) 39.0 mm closed to 77.9 mm open.** The finger pad gap itself cannot be derived: the 3MF has no finger placement and fingers were not modelled.
- Firmware note: limit the horn to 92.9 deg total and stay at least 2 deg inside each end (88.9 deg commanded). Closed end is a hard stop at 1 mm carriage gap, so never command past it. On a 180 deg servo (500 to 2500 us) the stroke is about 1030 us wide (11.1 us per deg); on the 270 deg version about 690 us. Set the horn so the middle of the stroke is the servo middle. Closing = pinion rotating positively about +Y.

## Assembly order
1. Print; install the servo (DS3218 directly on the ledges; MG995 with `shim_mg995.stl` between tabs and ledges), M3 screws into the pilots, route the lead through the tunnel.
2. Fit the horn on the spline, then the pinion on the horn: bolts through the pinion into the horn, then the centre screw (M3 x 8, check shaft thread depth) through the pinion centre into the shaft. **Do this before the rail goes on**: the rail passes over the pinion (1.25 mm above the bolt heads) and blocks access to the centre screw.
3. Fit racks on the carriages with the racks at the closed-limit positions above (pinion at the matching angle), then fit the rail with its carriages onto the seats.
4. Fit fingers.

## Print settings from the original project (Bambu Studio 2.4, P1S)
0.2 mm layer (first layer 0.2), 3 wall loops, 12% gyroid infill, 4 top / 4 bottom shell layers, PETG (Bambu PETG HF), 0.4 mm nozzle, normal(auto) supports at 30 deg threshold (not only on build plate), auto brim, 245 C nozzle, 70 C bed, outer wall speed 200/350, "0.20mm Standard @BBL X1C". Suggest 4+ walls and 20%+ infill on the base ledges and the pinion for DS3218 torque (my suggestion, not the designer's). Base prints open side up; the far-tab slot and window need no supports, the 0.3 mm gap strip at X -10.6..-10.3 is above the plate.

## Hardware
MGN7C 100 mm rail (e.g. MGN7C1R100Z0C) with 2 carriages and the rail's M2x6 screws (x7 incl. cavity positions; only X=-45,-30,45 land on the base); carriage screws M2 (4 per carriage, length unverified, plate 6 mm thick); 4x M3 for the servo tabs (about 8 to 12 mm; MG995 plus shim 3.75 mm) plus washers; 4x M2 ISO 7380 button head (k 1.1; match the horn kit screws) plus 1x M3 x 8 centre screw for the horn; 4x M3 base mounting screws at (+-40, +-16.5) with the 2.4 mm standoffs; servo with its horn.

## Force estimate (ideal, no friction; per-jaw F = T/(2r), r = 12 mm)
DS3218 20 kgf-cm (1.96 N m) gives about 82 N; datasheet stall 21 to 23.5 kgf-cm gives 86 to 96 N. MG995 8.5 to 10 kgf-cm gives 35 to 41 N (MG996R 9.4 to 11: 38 to 45 N). Plastic parts and horn will limit the real value.

## Checks (scripts/mg995/verify.py, all PASS, run after every change)
- All 8 STLs (shim, standoffs included) watertight and winding-consistent (shim = 2 pads, standoffs = 4 bodies).
- Pinion: teeth/OD unchanged; Y 13.05..23.05 equals rack band; meshes both racks (0.0000 mm3); web 2.070 (lip 1.174), ligament 2.204; bolt-head clearance to rail 1.25.
- Stroke: 39 poses from closed to open all collision-free (carriages, racks, rail, base, pinion), gap >= 1.0 mm, two teeth engaged; negative controls: the old phase and a pose 3 mm past the closed limit are flagged. Booleans raise on failure instead of returning 0.
- Servo envelopes: no intersection with the base; horn disc top at pinion face for both servos; spline tip inside the hub recess; clearance 0.30 mm per side (DS3218 far end 1.20, MG995 0.30).
- Pilot holes: 4 found at X=-14.8/34.7, Z=+-5, spacing 49.50 x 10.00, centre error 0.000, dia 2.49.
- Cable: 0 of 12 rays blocked from the DS3218 lead exit to the outside; no overlap with pilots, corner holes or rail seat.
- Standoff 2.4 mm vs the 1.20 mm DS3218 protrusion: underside gap 1.20 mm.
- Centre screw: M3 x 8 inserts 4.60 mm (flagged: shaft thread depth unknown).
- Checks use idealised servo boxes, not real fillets or lead shapes.

## Unverified
Pinion Y plane (derived from rail seat + MGN7C H + rack band; no assembly exists in the 3MF), MG995 tab holes/thickness/shaft offset/lead height, DS3218 boss height and spline length (scaled or assumed), all horn dimensions, the 3.75 mm shim (+-1.5), centre screw thread depth, fingers (not modelled, so the jaw pad gap is unknown), the carriage block envelope (catalog L 22.5, max 23.1), fit on a real print.

## Measure with calipers before printing
1. Servo (both): body L and W; tab span; tab hole centres from the shaft axis (14.8 and 34.7) and Z spacing 10; tab thickness (2.8 assumed); bottom to tab underside; bottom to case top; boss height above case top; spline tip above case top; shaft centre to near body end (10.0); lead exit end and height above the bottom.
2. Horn (plastic round horn, measure and edit `HORN`): disc OD and thickness, hub OD and height above the disc, hole count, bolt-circle OD, hole size, screw length and head height; horn seat height above case top with the horn fitted.
3. Shaft centre-screw: thread diameter and **thread depth** (decides M3 x 8 vs shorter), head height. Horn kit screws: size and head height.
4. After printing the base: servo drops in without force, tab holes line up with pilots, lead passes the tunnel, spline tip sits inside the pinion recess with the pinion on the horn.
5. Dry-fit the rack at the pinion before inserting the rail screws.

Note on the X=0 section render: horizontal axis is Z (base +-26), vertical is Y (-29.9..29.9); the Z 20..26 strips are side plates, the cavity is open between Z +-20. Pinion vs original and modified base: 0.0000 mm3.
