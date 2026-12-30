from __future__ import annotations

import csv
import io
import os
import sqlite3
import uuid
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Generator, Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if os.name == "nt":
    DEFAULT_DATA_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "CARDVAULT"
else:
    DEFAULT_DATA_DIR = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "cardvault"
DB_PATH = Path(os.environ.get("CARDVAULT_DB_PATH", Path(os.environ.get("CARDVAULT_DATA_DIR", DEFAULT_DATA_DIR)) / "cardvault.sqlite3"))
SCHEMA_PATH = PROJECT_ROOT / "database" / "schema.sql"
BLACKFORGE_MANIFEST = PROJECT_ROOT / "blackforge" / "manifest.json"
BLACKFORGE_REGISTRATION = PROJECT_ROOT / "blackforge" / "registration.json"

@asynccontextmanager
async def lifespan(_app: FastAPI):
    initialize_database()
    yield


app = FastAPI(
    title="CARDVAULT Local API",
    version="0.1.0",
    description="Local-first API for the CARDVAULT TCG collection manager.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type"],
)


class CollectionCreate(BaseModel):
    printing_id: str = Field(min_length=1, max_length=160)
    quantity: int = Field(default=1, ge=1, le=9999)
    condition: Literal[
        "mint", "near-mint", "excellent", "good", "light-played", "played", "poor", "damaged", "unknown"
    ] = "near-mint"
    acquisition_price: float | None = Field(default=None, ge=0)
    acquisition_currency: str = Field(default="EUR", min_length=3, max_length=3)
    notes: str | None = Field(default=None, max_length=2000)
    storage_location_id: str | None = None


class CollectionUpdate(BaseModel):
    quantity: int | None = Field(default=None, ge=1, le=9999)
    condition: Literal[
        "mint", "near-mint", "excellent", "good", "light-played", "played", "poor", "damaged", "unknown"
    ] | None = None
    notes: str | None = Field(default=None, max_length=2000)


class LocationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    kind: Literal["binder", "box", "deckbox", "drawer", "shelf", "case", "other"] = "binder"
    description: str | None = Field(default=None, max_length=500)
    capacity: int | None = Field(default=None, ge=0, le=100000)


@contextmanager
def connect() -> Generator[sqlite3.Connection, None, None]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def blackforge_registration_is_valid() -> bool:
    """Check that the marker matches an actual project-registry entry."""
    if not BLACKFORGE_REGISTRATION.is_file():
        return False
    try:
        import json
        marker = json.loads(BLACKFORGE_REGISTRATION.read_text(encoding="utf-8"))
        if marker.get("project_id") != "cardvault" or not marker.get("registered"):
            return False
        registered_path = Path(marker.get("project_path", "")).resolve()
        if registered_path != PROJECT_ROOT.resolve():
            return False
        registry_path = Path(marker.get("registry_path", ""))
        if not registry_path.is_file():
            return False
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
        return any(
            project.get("id") == "cardvault"
            and Path(project.get("path", "")).resolve() == PROJECT_ROOT.resolve()
            for project in registry.get("projects", [])
        )
    except (OSError, ValueError, TypeError):
        return False


def initialize_database() -> None:
    if not SCHEMA_PATH.is_file():
        raise RuntimeError(f"Database schema not found: {SCHEMA_PATH}")
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    with connect() as conn:
        conn.executescript(schema)
        conn.execute(
            """INSERT OR IGNORE INTO data_source
               (id, name, homepage_url, source_type, notes)
               VALUES ('demo', 'CARDVAULT Demo Fixtures', NULL, 'fixture',
                       'Datos de demostración. No representan impresiones ni precios oficiales.')"""
        )
        _seed_demo_catalog(conn)


def _seed_demo_catalog(conn: sqlite3.Connection) -> None:
    """Insert clearly-labelled demo catalog rows so the first launch is explorable.

    All demo printing codes are synthetic and each row is marked unverified.
    They must never be treated as official set/printing data.
    """
    demo_set_id = "demo-set-yugioh"
    conn.execute(
        """INSERT OR IGNORE INTO set_release
           (id, game_id, set_name, set_code_prefix, region, release_date, source_id)
           VALUES (?, 'yugioh', 'CARDVAULT Demo Catalogue', 'DEMO', 'Demo', NULL, 'demo')""",
        (demo_set_id,),
    )
    demo_cards = [
        ("demo-dark-magician", "Dark Magician", "46986414", "Spellcaster", 7, 2500, 2100,
         "Demo record only. Import a verified printing before relying on its edition or rarity."),
        ("demo-blue-eyes", "Blue-Eyes White Dragon", "89631139", "Dragon", 8, 3000, 2500,
         "Demo record only. Import a verified printing before relying on its edition or rarity."),
        ("demo-red-eyes", "Red-Eyes Black Dragon", "74677422", "Dragon", 7, 2400, 2000,
         "Demo record only. Import a verified printing before relying on its edition or rarity."),
        ("demo-ash-blossom", "Ash Blossom & Joyous Spring", "14558127", "Zombie", 3, 0, 1800,
         "Demo record only. Import a verified printing before relying on its edition or rarity."),
        ("demo-pot-of-greed", "Pot of Greed", "55144522", "Spell", None, None, None,
         "Demo record only. Import a verified printing before relying on its edition or rarity."),
    ]
    for card_id, name, passcode, race, level, atk, defense, description in demo_cards:
        conn.execute(
            """INSERT OR IGNORE INTO card
               (id, game_id, canonical_name, card_type, race, level, atk, def, description, external_passcode)
               VALUES (?, 'yugioh', ?, 'Demo', ?, ?, ?, ?, ?, ?)""",
            (card_id, name, race, level, atk, defense, description, passcode),
        )
        conn.execute(
            """INSERT OR IGNORE INTO card_name
               (card_id, language_tag, name, is_official, source_id)
               VALUES (?, 'en', ?, 0, 'demo')""",
            (card_id, name),
        )
        printing_id = f"demo-printing-{card_id.removeprefix('demo-')}"
        conn.execute(
            """INSERT OR IGNORE INTO printing
               (id, card_id, set_release_id, set_code, collector_number, rarity,
                rarity_code, language_tag, region, edition, finish, source_id,
                verification_status, notes)
               VALUES (?, ?, ?, ?, ?, 'DEMO / UNVERIFIED', 'DEMO', 'en', 'Demo',
                       'Unknown', 'Unknown', 'demo', 'unverified',
                       'Synthetic demonstration printing. Not an official set code or rarity.')""",
            (printing_id, card_id, demo_set_id, f"DEMO-{card_id.upper()}", "—"),
        )


@app.get("/api/health")
def health() -> dict:
    manifest_present = BLACKFORGE_MANIFEST.is_file()
    with connect() as conn:
        card_count = conn.execute("SELECT COUNT(*) FROM card").fetchone()[0]
        collection_count = conn.execute("SELECT COUNT(*) FROM collection_item").fetchone()[0]
    return {
        "status": "ok",
        "app": "CARDVAULT",
        "version": app.version,
        "database": "connected",
        "database_path": str(DB_PATH),
        "catalog_card_count": card_count,
        "collection_item_count": collection_count,
        "blackforge_manifest_present": manifest_present,
        "blackforge_registered": blackforge_registration_is_valid(),
        "blackforge_runtime_connected": False,
        "demo_data_notice": "El catálogo inicial contiene registros sintéticos de demostración.",
    }


@app.get("/api/dashboard")
def dashboard() -> dict:
    with connect() as conn:
        totals = conn.execute(
            """SELECT
                 COALESCE(SUM(quantity), 0) AS card_quantity,
                 COUNT(DISTINCT p.card_id) AS unique_cards,
                 COUNT(DISTINCT ci.printing_id) AS unique_printings
               FROM collection_item ci
               JOIN printing p ON p.id = ci.printing_id"""
        ).fetchone()
        locations = conn.execute("SELECT COUNT(*) FROM storage_location").fetchone()[0]
        wish_count = conn.execute("SELECT COUNT(*) FROM wishlist_item").fetchone()[0]
        deck_count = conn.execute("SELECT COUNT(*) FROM deck").fetchone()[0]
        total_catalog = conn.execute("SELECT COUNT(*) FROM card WHERE game_id='yugioh'").fetchone()[0]
    return {
        "card_quantity": totals["card_quantity"],
        "unique_cards": totals["unique_cards"],
        "unique_printings": totals["unique_printings"],
        "locations": locations,
        "wishlist_items": wish_count,
        "decks": deck_count,
        "catalog_cards": total_catalog,
        "market_value": None,
        "market_value_status": "No hay una fuente de precios configurada todavía.",
    }


@app.get("/api/cards")
def list_cards(q: str = Query(default="", max_length=120), limit: int = Query(default=80, ge=1, le=250)) -> list[dict]:
    term = f"%{q.strip()}%"
    with connect() as conn:
        rows = conn.execute(
            """SELECT c.id AS card_id, c.canonical_name, c.card_type, c.race, c.level,
                      c.atk, c.def, c.external_passcode,
                      p.id AS printing_id, p.set_code, p.rarity, p.language_tag,
                      p.region, p.edition, p.verification_status, sr.set_name,
                      ds.name AS source_name
               FROM card c
               LEFT JOIN printing p ON p.card_id = c.id
               LEFT JOIN set_release sr ON sr.id = p.set_release_id
               LEFT JOIN data_source ds ON ds.id = p.source_id
               WHERE c.game_id='yugioh'
                 AND (? = '%%' OR c.canonical_name LIKE ? COLLATE NOCASE
                      OR c.external_passcode LIKE ? OR p.set_code LIKE ? COLLATE NOCASE)
               ORDER BY c.canonical_name COLLATE NOCASE
               LIMIT ?""",
            (term, term, term, term, limit),
        ).fetchall()
    return [dict(row) for row in rows]


@app.get("/api/collection")
def list_collection(q: str = Query(default="", max_length=120)) -> list[dict]:
    term = f"%{q.strip()}%"
    with connect() as conn:
        rows = conn.execute(
            """SELECT ci.id AS collection_item_id, ci.quantity, ci.condition,
                      ci.acquisition_price, ci.acquisition_currency, ci.notes,
                      ci.created_at, c.id AS card_id, c.canonical_name,
                      c.external_passcode, p.id AS printing_id, p.set_code,
                      p.rarity, p.language_tag, p.edition, p.verification_status,
                      sr.set_name, sl.name AS location_name
               FROM collection_item ci
               JOIN printing p ON p.id = ci.printing_id
               JOIN card c ON c.id = p.card_id
               LEFT JOIN set_release sr ON sr.id = p.set_release_id
               LEFT JOIN storage_location sl ON sl.id = ci.storage_location_id
               WHERE (? = '%%' OR c.canonical_name LIKE ? COLLATE NOCASE
                      OR p.set_code LIKE ? COLLATE NOCASE)
               ORDER BY ci.created_at DESC""",
            (term, term, term),
        ).fetchall()
    return [dict(row) for row in rows]


@app.post("/api/collection", status_code=201)
def add_collection_item(payload: CollectionCreate) -> dict:
    item_id = str(uuid.uuid4())
    with connect() as conn:
        exists = conn.execute("SELECT id FROM printing WHERE id=?", (payload.printing_id,)).fetchone()
        if not exists:
            raise HTTPException(status_code=404, detail="La impresión seleccionada no existe en el catálogo local.")
        if payload.storage_location_id:
            location = conn.execute("SELECT id FROM storage_location WHERE id=?", (payload.storage_location_id,)).fetchone()
            if not location:
                raise HTTPException(status_code=404, detail="La ubicación seleccionada no existe.")
        conn.execute(
            """INSERT INTO collection_item
               (id, printing_id, quantity, condition, acquisition_price,
                acquisition_currency, notes, storage_location_id)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (item_id, payload.printing_id, payload.quantity, payload.condition,
             payload.acquisition_price, payload.acquisition_currency.upper(), payload.notes,
             payload.storage_location_id),
        )
    return {"id": item_id, "status": "added"}


@app.put("/api/collection/{item_id}")
def update_collection_item(item_id: str, payload: CollectionUpdate) -> dict:
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=400, detail="No se han indicado cambios.")
    columns = {"quantity", "condition", "notes"}
    if not set(updates).issubset(columns):
        raise HTTPException(status_code=400, detail="Campo de actualización no permitido.")
    with connect() as conn:
        exists = conn.execute("SELECT id FROM collection_item WHERE id=?", (item_id,)).fetchone()
        if not exists:
            raise HTTPException(status_code=404, detail="Elemento de colección no encontrado.")
        clause = ", ".join(f"{key}=?" for key in updates)
        conn.execute(f"UPDATE collection_item SET {clause}, updated_at=? WHERE id=?",
                     [*updates.values(), utc_now(), item_id])
    return {"id": item_id, "status": "updated"}


@app.delete("/api/collection/{item_id}", status_code=204)
def delete_collection_item(item_id: str) -> None:
    with connect() as conn:
        cur = conn.execute("DELETE FROM collection_item WHERE id=?", (item_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Elemento de colección no encontrado.")
    return None


@app.get("/api/locations")
def list_locations() -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            """SELECT sl.id, sl.kind, sl.name, sl.description, sl.capacity,
                      COUNT(ci.id) AS item_count
               FROM storage_location sl
               LEFT JOIN collection_item ci ON ci.storage_location_id = sl.id
               GROUP BY sl.id ORDER BY sl.sort_order, sl.name COLLATE NOCASE"""
        ).fetchall()
    return [dict(row) for row in rows]


@app.post("/api/locations", status_code=201)
def create_location(payload: LocationCreate) -> dict:
    location_id = str(uuid.uuid4())
    with connect() as conn:
        conn.execute(
            "INSERT INTO storage_location (id, kind, name, description, capacity) VALUES (?, ?, ?, ?, ?)",
            (location_id, payload.kind, payload.name.strip(), payload.description, payload.capacity),
        )
    return {"id": location_id, "status": "created"}


@app.get("/api/export/collection.csv")
def export_collection() -> StreamingResponse:
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["card_name", "quantity", "condition", "set_code", "rarity", "language", "edition", "location", "verification"])
    with connect() as conn:
        rows = conn.execute(
            """SELECT c.canonical_name, ci.quantity, ci.condition, p.set_code,
                      p.rarity, p.language_tag, p.edition, sl.name, p.verification_status
               FROM collection_item ci
               JOIN printing p ON p.id=ci.printing_id
               JOIN card c ON c.id=p.card_id
               LEFT JOIN storage_location sl ON sl.id=ci.storage_location_id
               ORDER BY c.canonical_name COLLATE NOCASE"""
        ).fetchall()
    for row in rows:
        writer.writerow([row[key] for key in row.keys()])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=cardvault-collection.csv"},
    )


@app.get("/api/blackforge/context")
def blackforge_context() -> dict:
    """Read-only project context endpoint for a future BlackForge adapter."""
    if not BLACKFORGE_MANIFEST.is_file():
        raise HTTPException(status_code=404, detail="BlackForge project manifest is missing.")
    import json
    return json.loads(BLACKFORGE_MANIFEST.read_text(encoding="utf-8"))
