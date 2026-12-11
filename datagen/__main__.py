"""The command behind `npm run generate`: writes `data/` at the root of the repo."""

import argparse
from pathlib import Path

from datagen.company import SEED
from datagen.generate import write

DATA = Path(__file__).resolve().parent.parent / "data"

if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog="datagen", description=__doc__)
    parser.add_argument("--seed", type=int, default=SEED, help="the seed (default: %(default)s)")
    seed = parser.parse_args().seed
    write(DATA, seed)
    print(f"Wrote {DATA} with seed {seed}")
