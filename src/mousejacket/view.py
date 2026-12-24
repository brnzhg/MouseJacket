"""Show the jacket on the mouse in OCP CAD Viewer (the VS Code extension).

Open the viewer first (VS Code: "OCP CAD Viewer: Open Viewer"), then run
    uv run python -m mousejacket.view            # last built jacket (out/jacket.step)
    uv run python -m mousejacket.view --build    # rebuild from the current params.py, don't save

Jacket and mouse are separate entries in the tree, so either can be hidden. The camera
stays put between runs, so changes can be compared from the same angle.
"""

import argparse

from build123d import import_step, import_stl
from ocp_vscode import Camera, show

from .paths import LIFT, OUT


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--build", action="store_true", help="rebuild from params.py instead of loading out/jacket.step")
    ap.add_argument("--port", type=int, help="viewer port, if it isn't found automatically")
    args = ap.parse_args()

    if args.build:
        from .jacket import build
        jacket = build()
    else:
        jacket = import_step(OUT / "jacket.step")
    mouse = import_stl(LIFT)

    port = {"port": args.port} if args.port else {}
    show(jacket, mouse, names=["jacket", "mouse"], colors=["#e08a3c", "#7a7a7a"],
         reset_camera=Camera.KEEP, deviation=0.02, angular_tolerance=0.1, **port)


if __name__ == "__main__":
    main()
