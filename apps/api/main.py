from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import re
import sqlite3
import tempfile
import uuid
from contextlib import asynccontextmanager, closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Generator, Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, field_validator

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if os.name == "nt":
    DEFAULT_DATA_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "CARDVAULT"
else:
    DEFAULT_DATA_DIR = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "cardvault"
DB_PATH = Path(os.environ.get("CARDVAULT_DB_PATH", Path(os.environ.get("CARDVAULT_DATA_DIR", DEFAULT_DATA_DIR)) / "cardvault.sqlite3"))
SCHEMA_PATH = PROJECT_ROOT / "database" / "schema.sql"
MIGRATIONS_DIR = PROJECT_ROOT / "database" / "migrations"
LATEST_SCHEMA_VERSION = 4
BLACKFORGE_MANIFEST = PROJECT_ROOT / "blackforge" / "manifest.json"
BLACKFORGE_REGISTRATION = PROJECT_ROOT / "blackforge" / "registration.json"

@asynccontextmanager
async def lifespan(_app: FastAPI):
    initialize_database()
    yield


app = FastAPI(
    title="CARDVAULT Local API",
    version="0.3.1",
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
    storage_slot_id: str | None = None


class CollectionUpdate(BaseModel):
    quantity: int | None = Field(default=None, ge=1, le=9999)
    condition: Literal[
        "mint", "near-mint", "excellent", "good", "light-played", "played", "poor", "damaged", "unknown"
    ] | None = None
    notes: str | None = Field(default=None, max_length=2000)
    storage_location_id: str | None = None
    storage_slot_id: str | None = None

    @field_validator("quantity", "condition", mode="before")
    @classmethod
    def reject_null_required_updates(cls, value):
        if value is None:
            raise ValueError("Este campo no admite null.")
        return value


class LocationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    kind: Literal["binder", "box", "deckbox", "drawer", "shelf", "case", "other"] = "binder"
    description: str | None = Field(default=None, max_length=500)
    capacity: int | None = Field(default=None, ge=0, le=100000)
    layout_rows: int = Field(default=3, ge=1, le=10)
    layout_columns: int = Field(default=3, ge=1, le=10)
    initial_pages: int | None = Field(default=None, ge=0, le=500)

    @field_validator("name", mode="before")
    @classmethod
    def validate_location_name(cls, value):
        if not isinstance(value, str):
            raise ValueError("El nombre debe ser texto.")
        value = value.strip()
        if not value:
            raise ValueError("El nombre no puede estar vac?o.")
        return value


@contextmanager
def connect(enable_wal: bool = True) -> Generator[sqlite3.Connection, None, None]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    if enable_wal:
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


def _user_tables(conn: sqlite3.Connection) -> set[str]:
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    ).fetchall()
    return {str(row[0]) for row in rows}


def _discover_migrations() -> list[tuple[int, Path, str]]:
    if not MIGRATIONS_DIR.exists():
        return []
    migrations: list[tuple[int, Path, str]] = []
    for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
        match = re.fullmatch(r"(\d{4})_([a-z0-9_]+)\.sql", path.name)
        if not match:
            raise RuntimeError(f"Invalid migration filename: {path.name}")
        version = int(match.group(1))
        description = match.group(2).replace("_", " ").capitalize()
        migrations.append((version, path, description))
    versions = [item[0] for item in migrations]
    expected = list(range(2, LATEST_SCHEMA_VERSION + 1))
    if versions != expected:
        raise RuntimeError(
            f"Database migration sequence is incomplete. Expected {expected}, found {versions}."
        )
    return migrations


def _apply_pending_migrations(conn: sqlite3.Connection) -> None:
    rows = conn.execute("SELECT MAX(version) FROM schema_version").fetchone()
    current_version = rows[0] if rows else None
    if current_version is None:
        raise RuntimeError("The database schema_version table is empty; refusing to guess its state.")
    current_version = int(current_version)
    if current_version > LATEST_SCHEMA_VERSION:
        raise RuntimeError(
            f"Database schema version {current_version} is newer than this CARDVAULT build "
            f"(supports up to {LATEST_SCHEMA_VERSION}). Update CARDVAULT before opening this database."
        )

    for version, path, description in _discover_migrations():
        if version <= current_version:
            continue
        migration_sql = path.read_text(encoding="utf-8")
        script = (
            "BEGIN IMMEDIATE;\n"
            + migration_sql
            + "\nINSERT INTO schema_version(version, description) VALUES ("
            + str(version)
            + ", '"
            + description.replace("'", "''")
            + "');\nCOMMIT;"
        )
        try:
            conn.executescript(script)
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        current_version = version


def initialize_database() -> None:
    if not SCHEMA_PATH.is_file():
        raise RuntimeError(f"Database schema not found: {SCHEMA_PATH}")
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    # Do not change journal mode while deciding whether an unknown database is safe to open.
    with connect(enable_wal=False) as conn:
        tables = _user_tables(conn)
        database_existed = bool(tables)
        if "schema_version" not in tables:
            if tables:
                existing = ", ".join(sorted(tables))
                raise RuntimeError(
                    "This database contains tables but has no CARDVAULT schema history. "
                    "Automatic initialization was stopped to protect existing data. "
                    f"Existing tables: {existing}"
                )
            conn.executescript(schema)

        required_tables = {"schema_version", "game", "card", "printing", "collection_item"}
        missing = required_tables - _user_tables(conn)
        if missing:
            raise RuntimeError(
                "The CARDVAULT database is incomplete; missing tables: " + ", ".join(sorted(missing))
            )

        current_version_row = conn.execute("SELECT MAX(version) FROM schema_version").fetchone()
        current_version = current_version_row[0] if current_version_row else None
        if current_version is None:
            raise RuntimeError("The database schema_version table is empty; refusing to guess its state.")
        if database_existed and int(current_version) < LATEST_SCHEMA_VERSION:
            # Always preserve the pre-update state before changing an existing user's schema.
            backup_database()

        _apply_pending_migrations(conn)
        conn.execute(
            """INSERT OR IGNORE INTO data_source
               (id, name, homepage_url, source_type, notes)
               VALUES ('demo', 'CARDVAULT Demo Fixtures', NULL, 'fixture',
                       'Datos de demostración. No representan impresiones ni precios oficiales.')"""
        )
        _seed_demo_catalog(conn)


def _backup_directory() -> Path:
    return DB_PATH.parent / "backups"


def _backup_summary(path: Path, include_hash: bool = False) -> dict:
    stat = path.stat()
    result = {
        "id": path.stem,
        "created_at": datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(timespec="seconds"),
        "size_bytes": stat.st_size,
    }
    if include_hash:
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        result["sha256"] = digest.hexdigest()
    return result


def _validate_backup_file(path: Path) -> int:
    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError("El archivo de copia no existe o está vacío.")
    with closing(sqlite3.connect(str(path), timeout=15)) as conn:
        conn.execute("PRAGMA query_only = ON")
        integrity = conn.execute("PRAGMA integrity_check").fetchone()
        if not integrity or integrity[0] != "ok":
            raise ValueError("La copia de seguridad no supera la comprobación de integridad.")
        tables = {
            row[0] for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            ).fetchall()
        }
        required = {"schema_version", "game", "card", "printing", "collection_item"}
        if not required.issubset(tables):
            raise ValueError("El archivo no parece una base de datos válida de CARDVAULT.")
        version_row = conn.execute("SELECT MAX(version) FROM schema_version").fetchone()
        if not version_row or version_row[0] is None:
            raise ValueError("La copia no contiene un historial de esquema válido.")
        version = int(version_row[0])
        if version < 1 or version > LATEST_SCHEMA_VERSION:
            raise ValueError(f"La versión de esquema de la copia no es compatible: {version}.")
        foreign_key_error = conn.execute("PRAGMA foreign_key_check").fetchone()
        if foreign_key_error:
            raise ValueError("La copia contiene referencias de datos inconsistentes.")
        return version


def backup_database() -> dict:
    if not DB_PATH.is_file():
        raise RuntimeError("La base de datos de CARDVAULT todavía no existe.")
    folder = _backup_directory()
    folder.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    backup_id = f"cardvault-{timestamp}-{uuid.uuid4().hex[:8]}"
    final_path = folder / f"{backup_id}.sqlite3"
    fd, temporary_name = tempfile.mkstemp(prefix=".cardvault-backup-", suffix=".tmp", dir=folder)
    os.close(fd)
    temporary_path = Path(temporary_name)
    try:
        with closing(sqlite3.connect(str(DB_PATH), timeout=30)) as source, closing(sqlite3.connect(str(temporary_path), timeout=30)) as destination:
            source.backup(destination)
            destination.commit()
            check = destination.execute("PRAGMA integrity_check").fetchone()
            if not check or check[0] != "ok":
                raise RuntimeError("La copia generada no ha superado la comprobación de integridad.")
        _validate_backup_file(temporary_path)
        os.replace(temporary_path, final_path)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()
    return _backup_summary(final_path, include_hash=True)


def _backup_path_from_id(backup_id: str) -> Path:
    if not re.fullmatch(r"cardvault-\d{8}-\d{6}-[a-f0-9]{8}", backup_id):
        raise HTTPException(status_code=404, detail="Copia de seguridad no encontrada.")
    folder = _backup_directory().resolve()
    path = (folder / f"{backup_id}.sqlite3").resolve()
    if path.parent != folder or not path.is_file():
        raise HTTPException(status_code=404, detail="Copia de seguridad no encontrada.")
    return path


def _restore_database_file(source_path: Path) -> None:
    with closing(sqlite3.connect(str(source_path), timeout=30)) as source, closing(sqlite3.connect(str(DB_PATH), timeout=30)) as destination:
        source.backup(destination)
        destination.commit()
        check = destination.execute("PRAGMA integrity_check").fetchone()
        if not check or check[0] != "ok":
            raise RuntimeError("La base de datos restaurada no supera la comprobación de integridad.")


def restore_database(backup_path: Path) -> dict:
    _validate_backup_file(backup_path)
    recovery_point = backup_database()
    try:
        _restore_database_file(backup_path)
        initialize_database()
        with connect() as conn:
            check = conn.execute("PRAGMA integrity_check").fetchone()
            if not check or check[0] != "ok":
                raise RuntimeError("La base restaurada no ha superado la comprobación final.")
    except Exception as restore_error:
        try:
            _restore_database_file(_backup_directory() / f"{recovery_point['id']}.sqlite3")
            initialize_database()
        except Exception as recovery_error:
            raise RuntimeError(
                "La restauración falló y también falló la recuperación automática. "
                f"Conserva la copia de recuperación {recovery_point['id']}. "
                f"Detalles: {restore_error}; recuperación: {recovery_error}"
            ) from restore_error
        raise RuntimeError(
            "La restauración no se completó. La base de datos anterior se ha recuperado "
            f"desde {recovery_point['id']}. Detalle: {restore_error}"
        ) from restore_error
    return {"restored_backup_id": backup_path.stem, "recovery_backup_id": recovery_point["id"]}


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


def _create_storage_page(conn: sqlite3.Connection, location_id: str) -> dict:
    location = conn.execute(
        "SELECT id, kind, layout_rows, layout_columns FROM storage_location WHERE id=?",
        (location_id,),
    ).fetchone()
    if not location:
        raise HTTPException(status_code=404, detail="Ubicación no encontrada.")
    if location["kind"] != "binder":
        raise HTTPException(status_code=400, detail="Solo los archivadores admiten páginas y bolsillos.")
    next_page = conn.execute(
        "SELECT COALESCE(MAX(page_number), 0) + 1 FROM storage_slot WHERE location_id=?",
        (location_id,),
    ).fetchone()[0]
    rows = int(location["layout_rows"])
    columns = int(location["layout_columns"])
    slots = []
    for slot_number in range(1, rows * columns + 1):
        row_number = ((slot_number - 1) // columns) + 1
        column_number = ((slot_number - 1) % columns) + 1
        slot_id = str(uuid.uuid4())
        label = f"F{row_number} · C{column_number}"
        conn.execute(
            "INSERT INTO storage_slot(id, location_id, page_number, slot_number, label) VALUES (?, ?, ?, ?, ?)",
            (slot_id, location_id, next_page, slot_number, label),
        )
        slots.append({
            "id": slot_id, "slot_number": slot_number, "row": row_number,
            "column": column_number, "label": label,
            "collection_item_id": None, "card_name": None, "set_code": None, "quantity": None,
        })
    return {"page_number": next_page, "rows": rows, "columns": columns, "slots": slots}


def _get_storage_pages(conn: sqlite3.Connection, location_id: str) -> list[dict]:
    location = conn.execute(
        "SELECT kind, layout_rows, layout_columns FROM storage_location WHERE id=?", (location_id,)
    ).fetchone()
    if not location:
        raise HTTPException(status_code=404, detail="Ubicación no encontrada.")
    if location["kind"] != "binder":
        raise HTTPException(status_code=400, detail="Esta ubicación no utiliza páginas.")
    rows = conn.execute(
        """SELECT ss.id, ss.page_number, ss.slot_number, ss.label,
                  ci.id AS collection_item_id, ci.quantity, ci.condition,
                  c.canonical_name AS card_name, p.set_code
           FROM storage_slot ss
           LEFT JOIN collection_item ci ON ci.storage_slot_id = ss.id
           LEFT JOIN printing p ON p.id = ci.printing_id
           LEFT JOIN card c ON c.id = p.card_id
           WHERE ss.location_id=?
           ORDER BY ss.page_number, ss.slot_number""",
        (location_id,),
    ).fetchall()
    pages_by_number: dict[int, dict] = {}
    columns = int(location["layout_columns"])
    for row in rows:
        page_number = int(row["page_number"])
        page = pages_by_number.setdefault(page_number, {
            "page_number": page_number, "rows": int(location["layout_rows"]),
            "columns": columns, "slots": [],
        })
        slot_number = int(row["slot_number"])
        page["slots"].append({
            "id": row["id"], "slot_number": slot_number,
            "row": ((slot_number - 1) // columns) + 1,
            "column": ((slot_number - 1) % columns) + 1,
            "label": row["label"],
            "collection_item_id": row["collection_item_id"],
            "card_name": row["card_name"], "set_code": row["set_code"],
            "quantity": row["quantity"], "condition": row["condition"],
        })
    return list(pages_by_number.values())


@app.get("/api/health")
def health() -> dict:
    manifest_present = BLACKFORGE_MANIFEST.is_file()
    with connect() as conn:
        card_count = conn.execute("SELECT COUNT(*) FROM card").fetchone()[0]
        collection_count = conn.execute("SELECT COUNT(*) FROM collection_item").fetchone()[0]
        schema_version = conn.execute("SELECT MAX(version) FROM schema_version").fetchone()[0]
        catalog_imported = conn.execute("SELECT COUNT(*) FROM catalog_import_run WHERE status='completed'").fetchone()[0] > 0
    return {
        "status": "ok",
        "app": "CARDVAULT",
        "version": app.version,
        "database": "connected",
        "database_path": str(DB_PATH),
        "database_schema_version": schema_version,
        "catalog_card_count": card_count,
        "collection_item_count": collection_count,
        "blackforge_manifest_present": manifest_present,
        "blackforge_registered": blackforge_registration_is_valid(),
        "blackforge_runtime_connected": False,
        "demo_data_notice": (
            "Catálogo ygjson importado; los registros sintéticos se conservan solo como fixtures."
            if catalog_imported
            else "El catálogo inicial contiene registros sintéticos de demostración. Importa el dataset ygjson para activar el catálogo real."
        ),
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


def _catalog_status(conn: sqlite3.Connection) -> dict:
    latest = conn.execute(
        """SELECT dataset_version, dataset_date, imported_cards, imported_sets,
                  imported_printings, completed_at, status, file_checksums_json
           FROM catalog_import_run WHERE status='completed'
           ORDER BY completed_at DESC LIMIT 1"""
    ).fetchone()
    imported_cards = conn.execute(
        "SELECT COUNT(*) FROM card WHERE source_id='ygjson'"
    ).fetchone()[0]
    imported_sets = conn.execute(
        "SELECT COUNT(*) FROM set_release WHERE source_id='ygjson'"
    ).fetchone()[0]
    imported_printings = conn.execute(
        "SELECT COUNT(*) FROM printing WHERE source_id='ygjson'"
    ).fetchone()[0]
    languages = [row[0] for row in conn.execute(
        "SELECT DISTINCT language_tag FROM printing WHERE source_id='ygjson' ORDER BY language_tag"
    ).fetchall()]
    markets = [row[0] for row in conn.execute(
        "SELECT DISTINCT market FROM printing WHERE source_id='ygjson' ORDER BY market"
    ).fetchall()]
    languages_by_market: dict[str, list[str]] = {}
    for row in conn.execute(
        "SELECT DISTINCT market, language_tag FROM printing WHERE source_id='ygjson' ORDER BY market, language_tag"
    ).fetchall():
        languages_by_market.setdefault(row[0], []).append(row[1])
    return {
        "status": "imported" if latest else "demo-only",
        "source": "ygjson" if latest else "demo",
        "dataset_version": latest["dataset_version"] if latest else None,
        "dataset_date": latest["dataset_date"] if latest else None,
        "last_imported_at": latest["completed_at"] if latest else None,
        "file_checksums": json.loads(latest["file_checksums_json"]) if latest and latest["file_checksums_json"] else {},
        "cards": imported_cards,
        "sets": imported_sets,
        "printings": imported_printings,
        "languages": languages,
        "languages_by_market": languages_by_market,
        "markets": markets,
        "attribution": "ArthurG-data/ygjson; see docs/CATALOG_SOURCES.md",
    }


@app.get("/api/catalog/status")
def catalog_status() -> dict:
    with connect() as conn:
        return _catalog_status(conn)


def _catalog_search(q: str, language: str, market: str, limit: int, offset: int) -> dict:
    term = f"%{q.strip()}%"
    with connect() as conn:
        status = _catalog_status(conn)
        if status["status"] == "imported":
            source_id = "ygjson"
            where = "p.source_id=? AND p.market=? AND p.language_tag=?"
            params: list[object] = [source_id, market, language]
            if q.strip():
                where += " AND (c.canonical_name LIKE ? COLLATE NOCASE OR c.external_passcode LIKE ? OR p.set_code LIKE ? COLLATE NOCASE OR COALESCE(srt.set_name, sr.set_name) LIKE ? COLLATE NOCASE OR EXISTS (SELECT 1 FROM card_name cnq WHERE cnq.card_id=c.id AND cnq.language_tag IN (?, 'en') AND cnq.name LIKE ? COLLATE NOCASE) OR COALESCE(c.aliases_json,'') LIKE ? COLLATE NOCASE)"
                params.extend([term, term, term, term, language, term, term])
            from_sql = """FROM printing p
               JOIN card c ON c.id=p.card_id
               LEFT JOIN set_release sr ON sr.id=p.set_release_id
               LEFT JOIN set_release_translation srt ON srt.set_release_id=sr.id AND srt.language_tag=?
               LEFT JOIN data_source ds ON ds.id=p.source_id
               WHERE """
            count_params = [language, *params]
            select_params = [language, language, *params, limit, offset]
            count = conn.execute("SELECT COUNT(*) " + from_sql + where, count_params).fetchone()[0]
            rows = conn.execute(
                """SELECT c.id AS card_id,
                          COALESCE((SELECT cn.name FROM card_name cn WHERE cn.card_id=c.id AND cn.language_tag=? ORDER BY cn.is_official DESC LIMIT 1), c.canonical_name) AS canonical_name,
                          c.card_type, c.attribute, c.race, c.level, c.rank, c.link_rating, c.scale,
                          c.atk, c.def, c.has_effect, c.is_tuner, c.external_passcode,
                          c.skill_character, c.typeline_json, c.subtypes_json, c.abilities_json,
                          c.archetypes_json, c.aliases_json, c.legalities_json, c.tcg_date, c.ocg_date,
                          p.id AS printing_id, p.set_code, p.rarity, p.language_tag, p.region,
                          CASE WHEN lower(COALESCE(p.raw_edition,''))='standard' THEN 'Standard' ELSE p.edition END AS edition,
                          p.raw_edition AS edition_code, p.market,
                          p.verification_status, COALESCE(srt.set_name, sr.set_name) AS set_name,
                          ds.name AS source_name, p.release_date, p.raw_rarity
                   """ + from_sql + where + " ORDER BY canonical_name COLLATE NOCASE, p.set_code COLLATE NOCASE, p.edition LIMIT ? OFFSET ?",
                select_params,
            ).fetchall()
        else:
            source_id = "demo"
            where = "p.source_id=?"
            params = [source_id]
            if q.strip():
                where += " AND (c.canonical_name LIKE ? COLLATE NOCASE OR c.external_passcode LIKE ? OR p.set_code LIKE ? COLLATE NOCASE)"
                params.extend([term, term, term])
            from_sql = """FROM printing p
               JOIN card c ON c.id=p.card_id
               LEFT JOIN set_release sr ON sr.id=p.set_release_id
               LEFT JOIN data_source ds ON ds.id=p.source_id
               WHERE """
            count = conn.execute("SELECT COUNT(*) " + from_sql + where, params).fetchone()[0]
            rows = conn.execute(
                """SELECT c.id AS card_id, c.canonical_name, c.card_type, c.attribute, c.race, c.level,
                          c.rank, c.link_rating, c.scale, c.atk, c.def, c.has_effect, c.is_tuner,
                          c.external_passcode, c.skill_character, c.typeline_json, c.subtypes_json,
                          c.abilities_json, c.archetypes_json, c.aliases_json, c.legalities_json,
                          c.tcg_date, c.ocg_date,
                          p.id AS printing_id, p.set_code, p.rarity, p.language_tag,
                          p.region, p.edition, p.edition AS edition_code, p.market,
                          p.verification_status, sr.set_name, ds.name AS source_name,
                          p.release_date, p.rarity_code AS raw_rarity
                   """ + from_sql + where + " ORDER BY c.canonical_name COLLATE NOCASE LIMIT ? OFFSET ?",
                [*params, limit, offset],
            ).fetchall()
        return {
            "items": [dict(row) for row in rows],
            "total": int(count), "limit": limit, "offset": offset,
            "language": language, "market": market, "catalog": status,
        }


@app.get("/api/catalog/search")
def search_catalog(
    q: str = Query(default="", max_length=120),
    language: str = Query(default="es", min_length=2, max_length=8),
    market: Literal["tcg", "ocg"] = Query(default="tcg"),
    limit: int = Query(default=80, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=100000000),
) -> dict:
    return _catalog_search(q, language, market, limit, offset)


@app.get("/api/cards")
def list_cards(
    q: str = Query(default="", max_length=120),
    limit: int = Query(default=80, ge=1, le=250),
) -> list[dict]:
    return _catalog_search(q, "es", "tcg", min(limit, 100), 0)["items"]


@app.get("/api/collection")
def list_collection(q: str = Query(default="", max_length=120)) -> list[dict]:
    term = f"%{q.strip()}%"
    with connect() as conn:
        rows = conn.execute(
            """SELECT ci.id AS collection_item_id, ci.quantity, ci.condition,
                      ci.acquisition_price, ci.acquisition_currency, ci.notes,
                      ci.created_at, ci.storage_location_id, ci.storage_slot_id,
                      ss.page_number AS storage_page, ss.slot_number AS storage_position,
                      c.id AS card_id, c.canonical_name,
                      c.external_passcode, p.id AS printing_id, p.set_code,
                      p.rarity, p.language_tag, p.edition, p.verification_status,
                      sr.set_name, sl.name AS location_name
               FROM collection_item ci
               JOIN printing p ON p.id = ci.printing_id
               JOIN card c ON c.id = p.card_id
               LEFT JOIN set_release sr ON sr.id = p.set_release_id
               LEFT JOIN storage_location sl ON sl.id = ci.storage_location_id
               LEFT JOIN storage_slot ss ON ss.id = ci.storage_slot_id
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
        storage_location_id = payload.storage_location_id
        if payload.storage_slot_id:
            slot = conn.execute(
                "SELECT location_id FROM storage_slot WHERE id=?", (payload.storage_slot_id,)
            ).fetchone()
            if not slot:
                raise HTTPException(status_code=404, detail="El bolsillo seleccionado no existe.")
            if storage_location_id and storage_location_id != slot["location_id"]:
                raise HTTPException(status_code=400, detail="El bolsillo no pertenece a la ubicación seleccionada.")
            storage_location_id = slot["location_id"]
        elif storage_location_id:
            location = conn.execute("SELECT id FROM storage_location WHERE id=?", (storage_location_id,)).fetchone()
            if not location:
                raise HTTPException(status_code=404, detail="La ubicación seleccionada no existe.")
        try:
            conn.execute(
                """INSERT INTO collection_item
                   (id, printing_id, quantity, condition, acquisition_price,
                    acquisition_currency, notes, storage_location_id, storage_slot_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (item_id, payload.printing_id, payload.quantity, payload.condition,
                 payload.acquisition_price, payload.acquisition_currency.upper(), payload.notes,
                 storage_location_id, payload.storage_slot_id),
            )
        except sqlite3.IntegrityError as exc:
            if "storage_slot" in str(exc).lower():
                raise HTTPException(status_code=409, detail="Ese bolsillo ya está ocupado o no corresponde a esa ubicación.") from exc
            raise
    return {"id": item_id, "status": "added"}


@app.put("/api/collection/{item_id}")
def update_collection_item(item_id: str, payload: CollectionUpdate) -> dict:
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=400, detail="No se han indicado cambios.")
    columns = {"quantity", "condition", "notes", "storage_location_id", "storage_slot_id"}
    if not set(updates).issubset(columns):
        raise HTTPException(status_code=400, detail="Campo de actualización no permitido.")
    with connect() as conn:
        exists = conn.execute("SELECT id FROM collection_item WHERE id=?", (item_id,)).fetchone()
        if not exists:
            raise HTTPException(status_code=404, detail="Elemento de colección no encontrado.")
        if "storage_slot_id" in updates:
            slot_id = updates["storage_slot_id"]
            if slot_id:
                slot = conn.execute("SELECT location_id FROM storage_slot WHERE id=?", (slot_id,)).fetchone()
                if not slot:
                    raise HTTPException(status_code=404, detail="El bolsillo seleccionado no existe.")
                if updates.get("storage_location_id") not in (None, slot["location_id"]):
                    raise HTTPException(status_code=400, detail="El bolsillo no pertenece a la ubicación seleccionada.")
                updates["storage_location_id"] = slot["location_id"]
            elif "storage_location_id" not in updates:
                updates["storage_location_id"] = None
        elif "storage_location_id" in updates:
            if updates["storage_location_id"] is not None:
                location = conn.execute("SELECT id FROM storage_location WHERE id=?", (updates["storage_location_id"],)).fetchone()
                if not location:
                    raise HTTPException(status_code=404, detail="La ubicación seleccionada no existe.")
            # Moving to a different container clears a pocket assignment.
            updates["storage_slot_id"] = None
        clause = ", ".join(f"{key}=?" for key in updates)
        try:
            conn.execute(f"UPDATE collection_item SET {clause}, updated_at=? WHERE id=?",
                         [*updates.values(), utc_now(), item_id])
        except sqlite3.IntegrityError as exc:
            if "storage_slot" in str(exc).lower():
                raise HTTPException(status_code=409, detail="Ese bolsillo ya está ocupado.") from exc
            raise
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
                      sl.layout_rows, sl.layout_columns,
                      (SELECT COUNT(*) FROM collection_item ci WHERE ci.storage_location_id=sl.id) AS item_count,
                      (SELECT COUNT(*) FROM storage_slot ss WHERE ss.location_id=sl.id) AS slot_count,
                      (SELECT COUNT(*) FROM storage_slot ss
                         JOIN collection_item ci ON ci.storage_slot_id=ss.id
                         WHERE ss.location_id=sl.id) AS occupied_slot_count,
                      (SELECT COUNT(DISTINCT ss.page_number) FROM storage_slot ss
                         WHERE ss.location_id=sl.id) AS page_count
               FROM storage_location sl
               ORDER BY sl.sort_order, sl.name COLLATE NOCASE"""
        ).fetchall()
    return [dict(row) for row in rows]


@app.post("/api/locations", status_code=201)
def create_location(payload: LocationCreate) -> dict:
    location_id = str(uuid.uuid4())
    pages_to_create = payload.initial_pages if payload.initial_pages is not None else (1 if payload.kind == "binder" else 0)
    if payload.kind != "binder" and pages_to_create:
        raise HTTPException(status_code=400, detail="Las páginas solo se pueden crear en archivadores.")
    with connect() as conn:
        conn.execute(
            """INSERT INTO storage_location
               (id, kind, name, description, capacity, layout_rows, layout_columns)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (location_id, payload.kind, payload.name.strip(), payload.description,
             payload.capacity, payload.layout_rows, payload.layout_columns),
        )
        pages = [_create_storage_page(conn, location_id) for _ in range(pages_to_create)]
    return {"id": location_id, "status": "created", "page_count": len(pages)}


@app.get("/api/locations/{location_id}/pages")
def list_location_pages(location_id: str) -> list[dict]:
    with connect() as conn:
        return _get_storage_pages(conn, location_id)


@app.post("/api/locations/{location_id}/pages", status_code=201)
def add_location_page(location_id: str) -> dict:
    with connect() as conn:
        page = _create_storage_page(conn, location_id)
    return {"status": "created", **page}


@app.get("/api/backups")
def list_backups() -> list[dict]:
    folder = _backup_directory()
    if not folder.is_dir():
        return []
    paths = sorted(folder.glob("cardvault-*.sqlite3"), key=lambda item: item.stat().st_mtime, reverse=True)
    return [_backup_summary(path) for path in paths if path.is_file()]


@app.post("/api/backups", status_code=201)
def create_backup() -> dict:
    try:
        return backup_database()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"No se pudo crear la copia de seguridad: {exc}") from exc


@app.post("/api/backups/{backup_id}/restore")
def restore_backup_endpoint(backup_id: str) -> dict:
    backup_path = _backup_path_from_id(backup_id)
    try:
        _validate_backup_file(backup_path)
    except (OSError, sqlite3.DatabaseError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=f"La copia no es válida: {exc}") from exc
    try:
        result = restore_database(backup_path)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"No se pudo completar la restauración: {exc}") from exc
    return {"status": "restored", **result}


def _csv_safe_cell(value):
    """Neutralize spreadsheet formulas in untrusted text fields, preserving numbers."""
    if not isinstance(value, str):
        return value
    probe = value.lstrip(" \t\r\n\v\f")
    if probe.startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


@app.get("/api/export/collection.csv")
def export_collection() -> StreamingResponse:
    headers = ["card_name", "quantity", "condition", "set_code", "rarity", "language", "edition", "location", "verification"]

    def generate_csv():
        output = io.StringIO(newline="")
        writer = csv.writer(output)
        writer.writerow(headers)
        yield output.getvalue()
        output.seek(0)
        output.truncate(0)
        with connect() as conn:
            rows = conn.execute(
                """SELECT c.canonical_name, ci.quantity, ci.condition, p.set_code,
                          p.rarity, p.language_tag, p.edition, sl.name, p.verification_status
                   FROM collection_item ci
                   JOIN printing p ON p.id=ci.printing_id
                   JOIN card c ON c.id=p.card_id
                   LEFT JOIN storage_location sl ON sl.id=ci.storage_location_id
                   ORDER BY c.canonical_name COLLATE NOCASE"""
            )
            for row in rows:
                writer.writerow([_csv_safe_cell(row[key]) for key in row.keys()])
                yield output.getvalue()
                output.seek(0)
                output.truncate(0)

    return StreamingResponse(
        generate_csv(),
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
