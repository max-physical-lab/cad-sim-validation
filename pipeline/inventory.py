"""./lab inspect FILE.step [DEPTH] — list assembly occurrences in world mm."""
import hashlib
import json
import os
from pathlib import Path

from build123d import import_step


def occurrences(shape, depth, path=()):
    world = shape.cast(shape.wrapped.Located(shape.global_location.wrapped)) if shape.parent else shape
    box = world.bounding_box()
    solids = world.solids()
    yield {
        "path": "/" + "/".join(map(str, path)),
        "label": shape.label,
        "solids": len(solids),
        "min_mm": list(box.min),
        "max_mm": list(box.max),
        "center_mm": list(box.center()),
        "size_mm": list(box.size),
    }
    if len(path) >= depth:
        return
    children = shape.children or (solids if len(solids) > 1 else ())
    for index, child in enumerate(children):
        yield from occurrences(child, depth, (*path, index))


source = Path(os.environ["LAB_STEP"])
depth = int(os.environ["LAB_DEPTH"])
with source.open("rb") as stream:
    digest = hashlib.file_digest(stream, "sha256").hexdigest()
assembly = import_step(source)
print(json.dumps({"sha256": digest, "occurrences": list(occurrences(assembly, depth))},
                 ensure_ascii=False, allow_nan=False, indent=2))
