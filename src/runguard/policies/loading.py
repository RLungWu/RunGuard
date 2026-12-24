import tomllib
from pathlib import Path

from pydantic import ValidationError

from runguard.policies.models import Policy, PolicyError


def load_policy(path: Path) -> Policy:
    """Load a TOML policy file, rejecting unknown keys and invalid values."""
    try:
        with path.open("rb") as file:
            data = tomllib.load(file)
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise PolicyError(f"Policy '{path}' is not valid TOML: {error}") from error

    try:
        return Policy.model_validate(data)
    except ValidationError as error:
        details = "; ".join(
            f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}"
            for item in error.errors()
        )
        raise PolicyError(f"Invalid policy '{path}': {details}") from error
