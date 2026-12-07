import os
import sys


def get_asset_path(filename: str) -> str:
    search_dirs = []
    if getattr(sys, "frozen", False):
        if hasattr(sys, "_MEIPASS"):
            search_dirs.append(os.path.join(sys._MEIPASS, "assets"))
            search_dirs.append(sys._MEIPASS)
        exe_dir = os.path.dirname(os.path.abspath(sys.executable))
        search_dirs.append(os.path.join(exe_dir, "assets"))
        search_dirs.append(os.path.join(exe_dir, "_internal", "assets"))
        search_dirs.append(exe_dir)

    this_dir = os.path.dirname(os.path.abspath(__file__))
    proj_dir = os.path.abspath(os.path.join(this_dir, ".."))
    search_dirs.append(os.path.join(proj_dir, "assets"))
    search_dirs.append(proj_dir)

    for d in search_dirs:
        cand = os.path.join(d, filename)
        if os.path.exists(cand):
            return cand
    return os.path.join(search_dirs[0] if search_dirs else "", filename)
