"""City Hall display openings. Coordinates use the outer wall planes in game metres."""
WINDOWS = []
for side, front, office, rear, past, near in [
    (-1, 'services','library','gallery','diplomatic','meeting'),
    ( 1, 'tribunal','mayoroffice','gallery','admin','briefing')]:
    for y, cell in [(3.1,front), (9.1,'overlook')]:
        WINDOWS.append((cell, side*17.25, 16., 'X', 12.5, y, 3.25))
    for y, cell in [(3.1,office), (9.1,past)]:
        WINDOWS.append((cell, side*31., -13.25, 'D', 10., y, 3.25))
    for y, cell in [(3.1,office), (9.1,near)]:
        WINDOWS.append((cell, side*31., 1., 'D', 7.5, y, 3.25))
    for y, cell in [(3.1,rear), (9.1,'senate')]:
        WINDOWS.append((cell, side*5.5, -28., 'X', 8., y, 3.25))
assert len(WINDOWS)==16
