import sys


def die(msg: str) -> None:
    # Nuntius erroris emittitur et processus terminatur.
    print(f"Error: {msg}", file=sys.stderr)
    sys.exit(1)


def validate_positive(value: float, name: str) -> None:
    if value <= 0:
        die(f"{name} must be greater than zero. Got {value}.")


def validate_negative_mode(base_thickness_mm: float, relief_depth_mm: float) -> None:
    if relief_depth_mm >= base_thickness_mm:
        die(
            f"In negative mode, base thickness must be larger than relief depth.\n"
            f"Got base-thickness-mm={base_thickness_mm} and relief-depth-mm={relief_depth_mm}."
        )
