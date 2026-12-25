"""paths.py: where the entry-proofs study (2026-12-25, ours) reads and writes.

W  = working folder (EP_DIR, default /mnt/project-files/entry-proofs/work): everything the steps write.
LG = the leader-greens study's data folder (LG_ROOT, default /mnt/project-files/leader-greens): daily panel, break events,
     group events, sizing inputs. Built by scripts/leader_greens/ (knowledge/leader-greens-2026-12.md § Rerun).
"""
import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
W = Path(os.environ.get("EP_DIR", "/mnt/project-files/entry-proofs/work"))
LG = os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens").rstrip("/")
W.mkdir(parents=True, exist_ok=True)
