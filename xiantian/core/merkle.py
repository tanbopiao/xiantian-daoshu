"""Merkle-DAG 主链。只追加，可逐块复算。"""
from __future__ import annotations

from .base import sha

GENESIS = "0" * 64


class MerkleDAG:
    def __init__(self) -> None:
        self.blocks: list[dict] = []

    def append(self, event: dict) -> dict:
        seq = len(self.blocks) + 1
        prev = self.blocks[-1]["sha"] if self.blocks else GENESIS
        event_digest = sha(event)
        payload = {"seq": seq, "prev": prev, "event": event_digest}
        blk = {"seq": seq, "sha": sha(payload), "prev": prev, "event": event_digest}
        self.blocks.append(blk)
        return blk

    @property
    def root(self) -> str:
        return self.blocks[-1]["sha"] if self.blocks else GENESIS

    def verify(self) -> tuple[bool, int | None]:
        """逐块复算。返回 (是否完整, 首个断裂位置)。"""
        for i, b in enumerate(self.blocks):
            prev = self.blocks[i - 1]["sha"] if i else GENESIS
            if b["prev"] != prev:
                return False, i + 1
            recomputed = sha({"seq": b["seq"], "prev": b["prev"], "event": b["event"]})
            if recomputed != b["sha"]:
                return False, i + 1
        return True, None

    def tail(self, n: int = 10) -> list[dict]:
        return self.blocks[-n:]
