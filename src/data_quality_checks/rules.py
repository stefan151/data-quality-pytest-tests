import json
from importlib.resources import files


def requirements_for(dataset: str) -> list[dict]:
    path = files("data_quality_checks").joinpath("requirements.v1.json")
    rules = json.loads(path.read_text(encoding="utf-8"))
    matches = [rule for rule in rules if rule["dataset"] == dataset]
    if not matches:
        raise ValueError(f"Unknown dataset {dataset!r}.")
    return matches
