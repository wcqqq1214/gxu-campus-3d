"""Local finishes of teaching blocks, kept independent of the shared stone."""

from campus_teaching import FOUR
from humanities_facades import finish

FIVE = 'way/759129515'
# Linear sRGB. The porch and stairwell photos in gxuMathCenterIntro
# show small fired tiles and broad ochre plaster margins.
CLAY = ('mathCentreClay', (0.623, 0.350, 0.237), 0.81)


# Small, almost square ivory tiles between the south fins in the
# March 2019 street photographs along way 686131236.
CERAMIC = ('teachingFourCeramic', (0.714, 0.536, 0.433), 0.84)
WALL_FINISHES = {FIVE: CLAY, FOUR: CERAMIC}


def teaching_wall(colors, building=FIVE):
    return finish(colors, *WALL_FINISHES[building])
