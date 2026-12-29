"""The Hermes page's backend, at /api/plugins/gdpr-chaser/. It has one route, which reads your records and changes nothing."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException

SRC = str(Path(__file__).resolve().parent.parent / 'src')
if SRC not in sys.path:
    sys.path.insert(0, SRC)

from gdpr_chaser import clock, dashboard, storage  # noqa: E402
from gdpr_chaser.errors import Oops  # noqa: E402

router = APIRouter()


def read() -> dict[str, Any]:
    try:
        return dashboard.snapshot(storage.load(), clock.today())
    except Oops as problem:
        raise HTTPException(status_code=500, detail=str(problem)) from None


@router.get('/snapshot')
async def snapshot() -> dict[str, Any]:
    return await asyncio.to_thread(read)
