"""Çalışma modu (kurulumda seçilir, sonra değiştirilebilir).

  yerel : güçlü bilgisayar. Lokal model hem beyin (ISA) hem çark (12 havari). İnternetsiz çalışır.
  api   : zayıf bilgisayar. Lokal model kurulmaz; ISA ve 12 havari API (OpenRouter vb.) modelleridir.
"""
from __future__ import annotations

import json
import os

MODLAR = ("yerel", "api")
ACIKLAMA = {"yerel": "Lokal: bilgisayardaki model hem ISA hem 12 havari (güçlü bilgisayar, internetsiz)",
            "api": "API: ISA ve 12 havari internetteki modeller (zayıf bilgisayar, lokal model kurulmaz)"}


def _yol() -> str:
    return os.path.join(os.path.expanduser(os.environ.get("SUPERZEKA_EV", "~/.superzeka")), "mod.json")


def secili() -> str | None:
    m = os.environ.get("SUPERZEKA_MOD")
    if m in MODLAR:
        return m
    try:
        with open(_yol(), encoding="utf-8") as f:
            m = json.load(f).get("mod")
        return m if m in MODLAR else None
    except (OSError, ValueError, AttributeError):
        return None


def kaydet(mod: str) -> str:
    if mod not in MODLAR:
        raise ValueError(f"mod: {' | '.join(MODLAR)}")
    os.makedirs(os.path.dirname(_yol()), exist_ok=True)
    with open(_yol(), "w", encoding="utf-8") as f:
        json.dump({"mod": mod}, f)
    return mod


def etkin(kadro=None) -> str | None:
    """Seçili mod; seçilmemişse eski kurulumlar için tahmin: lokal model varsa yerel, ISA atanmışsa api."""
    m = secili()
    if m:
        return m
    try:
        from .modeller import aktif_yol
        if aktif_yol():
            return "yerel"
    except Exception:
        pass
    if kadro is not None and kadro.hazir_mi():
        return "api"
    return None


def etkilesimli_sec(girdi=input, yaz=print) -> str:
    yaz("Nova Sl nasıl çalışsın?")
    yaz("  1) " + ACIKLAMA["yerel"])
    yaz("  2) " + ACIKLAMA["api"])
    while True:
        c = (girdi("Seçim [1/2] (varsayılan 1): ") or "1").strip().lower()
        if c in ("1", "yerel", "lokal", "l"):
            return kaydet("yerel")
        if c in ("2", "api", "a"):
            return kaydet("api")
        yaz("1 ya da 2 yaz.")
