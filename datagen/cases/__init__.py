"""The cases of the three sets, and the scenarios they build."""

import random

from datagen.cases import adversarial, harder, standard
from datagen.cases.base import Case, Draw, Numbers, Scenario
from datagen.company import SEED

SETS = {
    "standard": standard.CASES,
    "harder": harder.CASES,
    "adversarial": adversarial.CASES,
}


def build_all() -> dict[str, list[tuple[Case, Scenario]]]:
    """Build every case of every set, each from random numbers of its own."""
    numbers = Numbers(SEED)
    return {
        set_name: [
            (case, case.build(Draw(random.Random(f"{SEED}/{set_name}/{rank}"), numbers)))
            for rank, case in enumerate(cases)
        ]
        for set_name, cases in SETS.items()
    }
