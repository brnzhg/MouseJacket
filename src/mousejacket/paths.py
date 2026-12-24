from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCAN = ROOT / "mouse_scan.glb"
LIFT = ROOT / "reference" / "lift.stl"  # watertight scan of the bare mouse, in the Lift frame
DATA = ROOT / "data"
OUT = ROOT / "out"

SCAN_ALIGNED = DATA / "scan_aligned.ply"
SCAN_TO_LIFT = DATA / "scan_to_lift.npy"
SECTIONS = DATA / "sections.npz"
