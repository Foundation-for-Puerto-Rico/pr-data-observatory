"""Land that changed cover class between 2017-2019 and 2022-2024, from the yearly counts of landcover.py (GeoAI sources plan step B, HANDOFF decision 91; method
and measurements in docs/land-cover.md). landcover.py calls this module: its build, its --check and its files are the same.

Why not one year against another. The maps are a model's reading, and a cell often flips class and back: comparing 2017 with 2024 marks 9.8% of the cells, and
almost half of those changed class more than once on the way. So a cell counts as changed only when its most common class is the same in all three years of the
first period, the same in all three years of the last period, and the two differ. A cell that does not hold one class through a period is "unsettled": it is
never counted as changed, and the files say how many there are.

The test that the rule keeps noise out: the same rule on two groups of years that alternate (2017, 2019, 2021 and 2018, 2020, 2022), where a lasting change
cannot separate the groups. What it finds there is the flicker that passes the rule by chance. It does not see an error that lasts for years.
"""
FIRST, LAST = (2017, 2018, 2019), (2022, 2023, 2024)
PLACEBO = ((2017, 2019, 2021), (2018, 2020, 2022))
CHANGED = (0.3, 4.0)          # % of Puerto Rico's land: outside it the build stops
PLACEBO_MAX = 0.15            # the alternating years may find at most this part of the change found
UNSETTLED_MAX = 25.0          # % of the cells
CELL_HA = 0.36                # a 60 m cell


def yearly_class(counts, order):
    """Per cell, the place in `order` (columns of the counts) of the class with the most points, -1 where no point has one of them (only clouds or no data)."""
    import numpy as np
    sub = counts[:, order]
    return np.where(sub.max(axis=1) > 0, sub.argmax(axis=1), -1).astype(np.int8)


def settled(by_year, years):
    """Per cell, its class when it is the same in every one of the years, else -1."""
    import numpy as np
    a = np.stack([by_year[y] for y in years])
    return np.where((a == a[0]).all(axis=0), a[0], -1).astype(np.int8)


def compare(by_year, first=FIRST, last=LAST):
    """(class in the first period, class in the last, changed) per cell; -1 is unsettled."""
    a, b = settled(by_year, first), settled(by_year, last)
    return a, b, (a >= 0) & (b >= 0) & (a != b)


def pair_color(to_color, k_from):
    """The color of a pair of classes in the image: the new class's color, with 3 more steps of blue for each place of the old class. The eye does not see it; the
    page reads the old class from it."""
    r, g, b = (int(to_color[i:i + 2], 16) for i in (1, 3, 5))
    if b + 3 * k_from > 255:
        raise ValueError("no room in the blue channel")
    return "#%02X%02X%02X" % (r, g, b + 3 * k_from)
