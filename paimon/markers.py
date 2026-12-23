"""The things the round map can point to. The buttons for them are in ui/index.html.

The numbers are label ids of HoYoverse's interactive map. To add a kind, add it here
and in ui/index.html, and raise FORMAT in worldmap.py so that its places download.
"""
OCULI = "oculi"
WAYPOINTS = "waypoints"

# kind -> label ids, or the id of a category to take all its labels
LABELS = {
    OCULI: [5, 6, 194, 403, 508, 626, 694, 833],
    "chests": [17, 44, 45, 46, 269],
    WAYPOINTS: [2, 3, 154],  # statues, teleport waypoints, domains
    "shrines": [8, 9, 212, 411, 509, 577, 703, 835],
    # Seelies, time trials, monuments, torches, cubes, tiles and other small puzzles.
    "puzzles": [18, 205, 148, 64, 70, 71, 77, 67, 216, 231, 499, 65],
    "ores": [15, 16, 80, 139, 142, 202, 507, 702],  # all but plain iron
}
CATEGORIES = {"specialties": 10}

# Taken once and then gone for good, so "got it" is remembered. For the others,
# which grow back or never go away, it only skips them until the app closes.
ONCE = {OCULI, "chests", "shrines", "puzzles"}
KINDS = [*LABELS, *CATEGORIES]
# The player picks one of these, such as Cor Lapis, and sees all its spots after zooming.
PICKABLE = {"ores", "specialties"}
