"""Show the system folder picker in a short-lived separate process.

Tk works in a single thread, so the panel runs the dialog in a separate
process. The first argument is the dialog title. The process writes the
selected path to stdout as UTF-8. It writes nothing when the user cancels
the dialog.
"""

from __future__ import annotations

import sys
from collections.abc import Sequence
from tkinter import filedialog


def main(argv: Sequence[str] | None = None) -> int:
    """Show the folder picker and write the selected path to stdout.

    ``argv[1]`` is the dialog title.
    """
    args = sys.argv if argv is None else argv
    title = args[1] if len(args) > 1 else ""
    path = filedialog.askdirectory(title=title, mustexist=True)
    if path:
        sys.stdout.buffer.write(path.encode("utf-8") + b"\n")
        sys.stdout.buffer.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
