"""Patch 16.24 Stat Anvil catalogue (owner 15/12: Anvils never showed in 16.24).

Checked 15/12 in a browser: the public 16.24 ``statanvils.bin.json`` is
byte-identical to 16.23 (sha256 494f603d..., same Last-Modified) and the 60
allowlisted string-table values are equal. The catalogue was regenerated
for 16.24 from those files, as AGENTS.md asks for every patch.
"""
import hashlib
import json
from pathlib import Path

from backend.static_data import loader
from backend.static_data.stat_anvil_catalog import load_catalog

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "tests" / "fixtures" / "anvils"
SHA_16_24 = "494f603dffc677341a9531e5e71d5ad260d99280943b2993b18de1dcfeb694c2"


def test_fixture_is_the_public_16_24_file():
    text = (FIX / "statanvils.16.24.bin.json").read_text(encoding="utf-8")
    assert hashlib.sha256(text.encode("utf-8")).hexdigest() == SHA_16_24


def test_committed_16_24_catalogue_matches_its_source():
    doc = json.loads((ROOT / "data/anvils/stat_anvils_16.24.json").read_text(encoding="utf-8"))
    assert doc["patch"] == "16.24" and doc["source"]["sha256"] == SHA_16_24
    shards = load_catalog(ROOT, "16.24")
    assert len(shards) == 34
    assert {s.tier for s in shards} == {"silver", "gold", "prismatic"}


def test_16_24_client_gets_shards_not_a_patch_mismatch():
    shards, status = loader._load_stat_anvils("16.24.1")
    assert status["status"] == "ok" and status["patch"] == "16.24"
    assert len(shards) == 34
