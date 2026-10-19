"""Atomic save file. Generated terrain is NOT serialized."""
import json
from pathlib import Path

SAVE_PATH = Path(__file__).resolve().parent.parent / "saves" / "world.json"


def read_save(path: Path = SAVE_PATH) -> dict | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def write_save(world, x: float, y: float, inventory: dict, needs: dict,
               path: Path = SAVE_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    state = {
        "version": 1,
        "seed": world.seed,
        "player": [round(x, 3), round(y, 3)],
        "inventory": inventory,
        "needs": needs,
        "removed": {key: sorted(v) for key, v in world.removed.items() if v},
        "campfires": sorted([list(p) for p in world.campfires]),
    }
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(state, ensure_ascii=False, separators=(",", ":")),
                         encoding="utf-8")
    temporary.replace(path)
