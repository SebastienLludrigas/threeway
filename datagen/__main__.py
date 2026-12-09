"""The command behind `npm run generate`: writes `data/` at the root of the repo."""

from pathlib import Path

from datagen.generate import write

DATA = Path(__file__).resolve().parent.parent / "data"

if __name__ == "__main__":
    write(DATA)
    print(f"Wrote {DATA}")
