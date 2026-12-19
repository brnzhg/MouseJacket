from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCAN = ROOT / "mouse_scan.glb"
REF = ROOT / "reference"
DATA = ROOT / "data"
OUT = ROOT / "out"

LIFT_ALL = REF / "lift_all.stl"
LIFT_ENVELOPE = REF / "lift_envelope.stl"

SCAN_ALIGNED = DATA / "scan_aligned.ply"
SCAN_TO_LIFT = DATA / "scan_to_lift.npy"
BASE_FIELDS = DATA / "base_fields.npz"
FIELDS = DATA / "fields.npz"
SECTIONS = DATA / "sections.npz"
