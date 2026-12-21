"""Workshop layout, mm: the table top, floor and ceiling, walls, the lamp; shared by the workbench (shop.py), the room and the clocks."""
import math
import numpy as np
import bpy
from geo import *
import geo
from watch import glass, material, TABLE, gear, jewel, screw, balance, STEEL

BT = TABLE - 2.5                       # top of the tabletop: the 2.5 mm mat lies on it
FL, CE = BT - 900, 1750.               # floor and ceiling
X0, X1, Y0, Y1 = -2050., 2150., -1500., 2700.
LAMP = np.array([-205., 120., 330.])   # center of the lampshade mouth
R = np.random.default_rng(7)
np.seterr(invalid="ignore")
