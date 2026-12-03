"""先天道枢 · 元极恒一算子阵"""
from .core import (AnchorLedger, AnchorLevel, AnchorViolation, Ctx, MerkleDAG,
                   Result, TruthRecord, run_pipeline, seat_table)

__version__ = "1.0.0"
ANCHOR = "Ω₀⊂⊙∞⊂Ω"
DID = "DID-BR-000002"

__all__ = ["AnchorLedger", "AnchorLevel", "AnchorViolation", "Ctx", "MerkleDAG",
           "Result", "TruthRecord", "run_pipeline", "seat_table", "ANCHOR", "DID"]
