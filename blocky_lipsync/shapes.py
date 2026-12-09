"""The mouth shapes: the allowed set, which count as open, and how each one is drawn on a blocky face.

The letters are Rhubarb Lip Sync's (https://github.com/DanielSWolf/rhubarb-lip-sync#mouth-shapes):
  A  closed, lips pressed (P, B, M)        E  rounded (AO, ER)
  B  slightly open, teeth together (K, S)  F  puckered (UW, OO, W)
  C  open (EH, AE)                         G  upper teeth on lower lip (F, V)
  D  wide open (AA)                        H  tongue raised (long L)
  X  rest, used in silence

This file has no Blender imports, so the timeline code and the tests can read it too.
"""

SHAPES = ("X", "A", "B", "C", "D", "E", "F", "G", "H")
CLOSED = frozenset({"X", "A"})
OPEN = frozenset(SHAPES) - CLOSED
REST = "X"

# Colours as linear RGB.
COLOURS = {
    "lip": (0.030, 0.022, 0.026),
    "inside": (0.180, 0.020, 0.030),
    "teeth": (0.900, 0.900, 0.880),
    "tongue": (0.700, 0.250, 0.300),
}

# Each shape is a stack of flat boxes on the face. A box is
# (colour, width, height, x_centre, z_centre, layer). Units are head widths / 2 (the head cube spans -1..1).
# z is measured from the mouth centre. Higher layers stand further out from the face so they draw on top.
GEOMETRY = {
    "X": [("lip", 0.56, 0.07, 0, 0, 1)],
    "A": [("lip", 0.46, 0.11, 0, 0, 1)],
    "B": [("lip", 0.62, 0.22, 0, 0, 1), ("inside", 0.54, 0.14, 0, 0, 2), ("teeth", 0.50, 0.10, 0, 0, 3)],
    "C": [("lip", 0.62, 0.34, 0, -0.04, 1), ("inside", 0.54, 0.26, 0, -0.04, 2),
          ("teeth", 0.48, 0.06, 0, 0.06, 3)],
    "D": [("lip", 0.70, 0.50, 0, -0.10, 1), ("inside", 0.62, 0.42, 0, -0.10, 2),
          ("teeth", 0.54, 0.07, 0, 0.075, 3), ("tongue", 0.36, 0.10, 0, -0.25, 3)],
    "E": [("lip", 0.44, 0.40, 0, -0.06, 1), ("inside", 0.36, 0.32, 0, -0.06, 2)],
    "F": [("lip", 0.26, 0.26, 0, -0.02, 1), ("inside", 0.16, 0.16, 0, -0.02, 2)],
    "G": [("lip", 0.56, 0.18, 0, 0, 1), ("inside", 0.48, 0.10, 0, 0, 2), ("teeth", 0.40, 0.10, 0, 0.03, 3)],
    "H": [("lip", 0.62, 0.34, 0, -0.04, 1), ("inside", 0.54, 0.26, 0, -0.04, 2),
          ("tongue", 0.30, 0.12, 0, 0.03, 3)],
}


def is_open(shape):
    return shape in OPEN
