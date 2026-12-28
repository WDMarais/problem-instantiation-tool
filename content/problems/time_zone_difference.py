"""
``time_zone_difference`` (Cambridge 0580 2025 Specimen P1 13, 3 marks): a plane's
departure and arrival, each in local time with its day, and the length of the
flight; asked, the time difference between the two places and whether the second is
ahead or behind.

The method: add the flight to the departure for the arrival on the first place's
clocks, and compare that with the arrival on the second's.

**Marks** (the source's B3; B2 for the size alone; B1 for either clock time),
engine-graded: a clock time on the way (1), being the arrival on the first place's
clocks or the departure on the second's; then the difference (2), its size and its
direction. The right size earns the first mark too, whatever was typed there.

**The draw.** Real pairs of cities, flown either way, that keep one time all year, so
the difference is a true one with no date needed (the source's London changes its
clocks in summer). Differences run from 1 h 30 min to 8 h, some with a half or a
quarter hour (the source: 4 h 30 min ahead). The flight is within 45 minutes of a
usual length for the route, and times go in steps of 5 minutes. As in the source,
the plane lands on the next day, local time: the departure is any time that makes it
so. On the first place's clocks it may land before or after midnight.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.clock import DAY
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

DAYS = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)

# minutes ahead of UTC, for places that keep one time all year
UTC_MINUTES = {
    "Accra": 0,
    "Brisbane": 600,
    "Colombo": 330,
    "Dubai": 240,
    "Johannesburg": 120,
    "Kathmandu": 345,
    "Lagos": 60,
    "Mumbai": 330,
    "Nairobi": 180,
    "Perth": 480,
    "Singapore": 480,
    "Tokyo": 540,
}

# a usual flight for each route, in minutes
ROUTES = {
    ("Accra", "Dubai"): 480,
    ("Accra", "Johannesburg"): 360,
    ("Lagos", "Dubai"): 465,
    ("Nairobi", "Mumbai"): 345,
    ("Johannesburg", "Mumbai"): 525,
    ("Johannesburg", "Dubai"): 490,
    ("Johannesburg", "Singapore"): 620,
    ("Johannesburg", "Perth"): 600,
    ("Dubai", "Colombo"): 270,
    ("Dubai", "Kathmandu"): 245,
    ("Dubai", "Singapore"): 440,
    ("Dubai", "Tokyo"): 590,
    ("Dubai", "Brisbane"): 840,
    ("Mumbai", "Singapore"): 330,
    ("Colombo", "Tokyo"): 540,
    ("Kathmandu", "Singapore"): 300,
}
SPREAD = range(-45, 46, 5)


def _gen(rng: random.Random) -> dict:
    route = rng.choice(sorted(ROUTES))
    start, end = rng.sample(route, 2)
    difference = UTC_MINUTES[end] - UTC_MINUTES[start]
    flight = ROUTES[route] + rng.choice(SPREAD)
    # every departure on the day (in steps of 5) that lands on the next, local time
    leaves = rng.choice(
        [t for t in range(0, DAY, 5) if DAY <= t + flight + difference < 2 * DAY]
    )
    lands = leaves + flight + difference
    return {
        "start": start,
        "end": end,
        "day": rng.choice(DAYS),
        "leaves": leaves,  # minutes after midnight at the start of ``day``
        "lands": lands,
        "flight": flight,
        "clock": ((leaves + flight) % DAY, (lands - flight) % DAY),
        "difference": difference,
    }


time_zone_difference = Problem(
    id="time_zone_difference",
    type_id="time_zone_difference",
    name="The time difference between two places, from a flight",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {"kind": "clock_time", "marks_possible": 1, "param_key": "clock"},
        {
            "kind": "time_difference",
            "marks_possible": 2,
            "param_key": "difference",
            "implies_from": 1,
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P1", question="13", marks=3
    ),
)
