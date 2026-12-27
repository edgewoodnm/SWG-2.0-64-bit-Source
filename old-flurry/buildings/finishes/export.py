"""Build the three finish layers in a new local directory."""
import argparse
import json
from pathlib import Path

import warehouse
import manor
import cantina


def export(out):
    data = {module.__name__: module.build() for module in (warehouse, manor, cantina)}
    documents = {key: json.dumps(value, allow_nan=False, separators=(",", ":"))
                 for key, value in data.items()}
    out.mkdir(parents=True, exist_ok=False)
    for key, source in documents.items():
        (out / (key+".json")).write_text(source+"\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    export(parser.parse_args().output)
