import os
from core.paths import get_asset_path


def resolve_gold_da(pathconfig=None) -> str:
    da_path = get_asset_path("MTK_AllInOne_DA.bin")
    if os.path.exists(da_path):
        return da_path

    if pathconfig is not None:
        try:
            cand = os.path.join(pathconfig.get_loader_path(), "MTK_AllInOne_DA_mt6833_gold.bin")
            if os.path.exists(cand):
                return cand
            cand2 = os.path.join(pathconfig.get_loader_path(), "MTK_AllInOne_DA.bin")
            if os.path.exists(cand2):
                return cand2
        except Exception:
            pass

    return da_path


def resolve_gold_preloader(pathconfig=None) -> str:
    pl_path = get_asset_path("preloader_gold.bin")
    if os.path.exists(pl_path):
        return pl_path

    if pathconfig is not None:
        try:
            cand = os.path.join(pathconfig.get_loader_path(), "Preloader", "preloader_gold.bin")
            if os.path.exists(cand):
                return cand
            cand2 = os.path.join(pathconfig.get_loader_path(), "preloader_gold.bin")
            if os.path.exists(cand2):
                return cand2
        except Exception:
            pass

    return pl_path


def resolve_gold_kaeru() -> str:
    return get_asset_path("gold-kaeru.bin")


def resolve_gold_lk() -> str:
    return get_asset_path("lk.img")
