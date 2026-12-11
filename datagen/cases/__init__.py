"""The cases of the three sets, and the scenarios they build."""

import random

from datagen.cases import adversarial, harder, standard
from datagen.cases.base import Case, Draw, Numbers, Scenario
from datagen.suppliers import on_record

SETS = {
    "standard": standard.CASES,
    "harder": harder.CASES,
    "adversarial": adversarial.CASES,
}


def build_all(seed: object, numbers: Numbers) -> dict[str, list[tuple[Case, Scenario]]]:
    """Build every case of every set, each from random numbers of its own."""
    suppliers = on_record(seed)
    return {
        set_name: [
            (
                case,
                case.build(Draw(random.Random(f"{seed}/{set_name}/{rank}"), numbers, suppliers)),
            )
            for rank, case in enumerate(cases)
        ]
        for set_name, cases in SETS.items()
    }
