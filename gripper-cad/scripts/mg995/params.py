"""Shared parameters. Base-local frame: X along rail, Y = shaft axis (+Y = open/rail side), Z = across.
Everything marked SRC has a cited source; ASSUMED/DERIVED must be checked (see README)."""
# --- derived from the original mesh (measured) ---
CAV_X0, CAV_X1 = -24.0, 35.5     # cavity X extent (measured, ray cast)
CAV_Z = 20.0                      # cavity half width in Z
FLOOR_Y = -24.0                   # inner face of -Y wall
OUTER_Y0 = -29.9                  # outer face of -Y wall
RAIL_SEAT_Y = 25.1                # top of rail seat (measured)
# --- MGN7C (HIWIN MG series catalog G99TE24-2410) ---
MGN7C_H = 8.0
RACK_PLATE_UNDERSIDE_Y = RAIL_SEAT_Y + MGN7C_H          # 33.1 = carriage top = rack local z=0
RACK_BAND_LOCAL_Z = (-20.05, -10.05)                    # full-height rack teeth (measured)
PIN_Y0 = RACK_PLATE_UNDERSIDE_Y + RACK_BAND_LOCAL_Z[0]  # 13.05 pinion servo-side face
PIN_Y1 = PIN_Y0 + 10.0                                  # 23.05
# --- servo data ---
# MG995 (Tower Pro product table, towerpro.com.tw/product/mg995/ -> MG996R page table; MG995 outer 40.7x19.7x42.9 per datasheet)
MG_A_TIP = 42.7      # bottom -> spline tip
MG_F_TAB = 26.8      # bottom -> tab underside
MG_C_CASE = 37.0     # bottom -> top of gear housing
MG_L, MG_W = 40.9, 20.0
MG_E_TABS = 54.0
# DS3218 PRO (Dsservo datasheet DS3218 PRO Red)
DS_TOP = 40.4        # bottom -> top of horn as drawn
DS_F_TAB = 27.7      # bottom -> tab underside
DS_L, DS_W = 40.0, 20.0
DS_E_TABS, DS_HOLE_PITCH_X, DS_HOLE_PITCH_Z = 54.5, 49.5, 10.0
# shaft position relative to body/tabs, scaled from the DS3218 drawing (+-0.3):
SHAFT_TO_NEAR_END = 10.0      # shaft axis -> nearer body end
NEAR_HOLE_X = -14.8           # (orientation: shaft end toward -X) tab hole centres in base X
FAR_HOLE_X = 34.7
HOLE_Z = 5.0
TAB_T = 2.8                   # ASSUMED tab thickness
# --- horn / output stack (ASSUMED defaults except where noted; measure!) ---
HORN_DISC_T   = 2.0    # ASSUMED plastic round-horn disc thickness
HORN_GAP      = 0.5    # ASSUMED gap between horn underside and case/boss top
SPLINE_ABOVE  = MG_A_TIP - MG_C_CASE   # 5.7 : spline tip above case top (MG995 table, A-C); assumed same for DS3218
DS_TAB_TO_CASE = DS_TOP - DS_F_TAB     # 12.7 : DS3218 drawing 40.4 is bottom->case top (measured on front view, horn is drawn above it)
MG_TAB_TO_CASE = MG_C_CASE - MG_F_TAB  # 10.2
DS_BOSS = 1.25        # raised boss above DS case top, scaled from the DS3218 front view (+-0.3)
MG_BOSS = 0.0         # unknown; assumed inside C
CENTRE_SCREW_HEAD_H = 2.5   # ASSUMED
CENTRE_SCREW_THREAD = 6.0   # ASSUMED thread engagement in shaft
BOLT_HEAD_H = 1.1     # ISO 7380 M2 button head k=1.1 (horn screw; ASSUMED M2 - measure the kit screw)
BOLT_CBORE_D, BOLT_CBORE_DEPTH = 4.0, 0.3   # shallow head seat; web below it stays >=1.5
STANDOFF_T = 2.4
CENTRE_SCREW_D, CENTRE_SCREW_L = 3.0, 8.0
# MGN7C block (HIWIN MG catalog): L 22.5, max envelope 23.1, W 17, H 8, H1 1.5 ; rack carriage hole centres measured
CAR_L, CAR_L_MAX, CAR_W, CAR_H1 = 22.5, 23.1, 17.0, 1.5
CAR_CX_A, CAR_CX_B = -12.239, 12.3635   # carriage centres in rack_a / rack_b local X
TOOTH_X_A, TOOTH_X_B = (-18.27, 25.4), (-25.27, 18.4)   # rack tooth-tip X ranges (local)
WALL_FACE_A, WALL_FACE_B = -20.0, 19.5  # inner faces of the finger walls (local X)
MIN_CAR_GAP = 1.0
def disc_top_rel(tab_to_case, boss): return tab_to_case + boss + HORN_GAP + HORN_DISC_T   # horn disc top above tab underside
DISC_TOP_DS = disc_top_rel(DS_TAB_TO_CASE, DS_BOSS)    # 16.45
DISC_TOP_MG = disc_top_rel(MG_TAB_TO_CASE, MG_BOSS)    # 12.70
# --- design choices ---
TAB_UNDER_DS = PIN_Y0 - DISC_TOP_DS          # ledge top: base keyed to the DS3218 (primary), horn disc top == pinion face
SHIM_MG = DISC_TOP_DS - DISC_TOP_MG          # printed spacer under MG995 tabs
BODY_CLR = 0.3
WIN_X0, WIN_X1, WIN_Z = -10.3, 31.2, 10.3
# cable (DS3218 drawing front view: lead exits the shaft-side short end, centre ~8.6 above bottom, gland 6.2..10.9)
CABLE_EXIT_REL = (6.2, 10.9)
CABLE_W = 8.4
