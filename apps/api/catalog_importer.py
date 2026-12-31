from __future__ import annotations

import gzip
import hashlib
import json
import re
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Iterator

SOURCE_ID = "ygjson"
SOURCE_NAME = "ygjson Yu-Gi-Oh! Dataset"
SOURCE_HOME = "https://github.com/ArthurG-data/ygjson"
SOURCE_RELEASES = "https://github.com/ArthurG-data/ygjson/releases/latest/download/"
SOURCE_LICENSE = "https://github.com/ArthurG-data/ygjson/blob/main/LICENSE-DATA"
SOURCE_NOTICE = "https://github.com/ArthurG-data/ygjson/blob/main/NOTICE"
ASSETS = ("AllSets.json.gz", "AllCards.json.gz", "AllPrintings.json.gz")
SUPPORTED_CONTRACT_VERSION = 2

RARITY_LABELS = {
    "common": "Common", "short_print": "Short Print", "super_short_print": "Super Short Print",
    "rare": "Rare", "super_rare": "Super Rare", "ultra_rare": "Ultra Rare",
    "secret_rare": "Secret Rare", "platinum_secret_rare": "Platinum Secret Rare",
    "ultimate_rare": "Ultimate Rare", "ghost_rare": "Ghost Rare", "holographic_rare": "Holographic Rare",
    "gold_rare": "Gold Rare", "gold_secret_rare": "Gold Secret Rare", "premium_gold_rare": "Premium Gold Rare",
    "starlight_rare": "Starlight Rare", "collector_rare": "Collector's Rare", "quarter_century_secret_rare": "Quarter Century Secret Rare",
    "qc_secret_rare": "Quarter Century Secret Rare", "platinum_rare": "Platinum Rare",
    "shatterfoil_rare": "Shatterfoil Rare", "mosaic_rare": "Mosaic Rare", "starfoil_rare": "Starfoil Rare",
    "parallel_rare": "Parallel Rare", "duel_terminal_normal_parallel_rare": "Duel Terminal Normal Parallel Rare",
    "duel_terminal_rare_parallel": "Duel Terminal Rare Parallel", "normal_parallel_rare": "Normal Parallel Rare",
    "ultra_parallel_rare": "Ultra Parallel Rare", "secret_parallel_rare": "Secret Parallel Rare",
    "prismatic_secret_rare": "Prismatic Secret Rare", "extra_secret_rare": "Extra Secret Rare",
    "20th_secret_rare": "20th Secret Rare", "10000_secret_rare": "10000 Secret Rare",
    "rising_star_rare": "Rising Star Rare", "rare_premium_gold": "Rare Premium Gold",
    "unknown": "Unknown Rarity",
}


def _text(value: object, default: str | None = None) -> str | None:
    if value is None:
        return default
    if isinstance(value, (str, int, float)):
        result = str(value).strip()
        return result or default
    return default


def _int(value: object) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return None


def _bool_int(value: object) -> int | None:
    if value is None:
        return None
    return 1 if bool(value) else 0


def _language_map(value: object) -> dict:
    return value if isinstance(value, dict) else {}


def _edition(value: object) -> tuple[str, str | None]:
    raw = _text(value)
    normalized = (raw or "").lower()
    if normalized == "first":
        return "1st Edition", raw
    if normalized == "unlimited":
        return "Unlimited", raw
    if normalized == "limited":
        return "Limited Edition", raw
    return "Unknown", raw


def _rarity_label(value: object) -> str | None:
    raw = _text(value)
    if not raw:
        return None
    return RARITY_LABELS.get(raw.lower(), raw.replace("_", " ").title())


def _collector_number(number: str | None) -> str | None:
    if not number:
        return None
    match = re.search(r"([0-9]+[A-Za-z]?)$", number)
    return match.group(1) if match else None


class _JsonStreamReader:
    """Small stdlib-only streaming reader for top-level keyed JSON release files."""

    def __init__(self, handle, chunk_size: int = 1024 * 1024):
        import json
        self.handle = handle
        self.chunk_size = chunk_size
        self.buffer = ""
        self.position = 0
        self.eof = False
        self.decoder = json.JSONDecoder()

    def _fill(self) -> bool:
        if self.eof:
            return False
        if self.position:
            self.buffer = self.buffer[self.position:]
            self.position = 0
        chunk = self.handle.read(self.chunk_size)
        if not chunk:
            self.eof = True
            return False
        self.buffer += chunk
        return True

    def _ensure(self) -> bool:
        while self.position >= len(self.buffer) and not self.eof:
            if not self._fill():
                break
        return self.position < len(self.buffer)

    def whitespace(self) -> None:
        while True:
            while self.position < len(self.buffer) and self.buffer[self.position].isspace():
                self.position += 1
            if self.position < len(self.buffer) or self.eof:
                return
            self._fill()

    def take(self, expected: str) -> None:
        self.whitespace()
        if not self._ensure() or self.buffer[self.position] != expected:
            got = self.buffer[self.position:self.position + 1] if self.position < len(self.buffer) else "EOF"
            raise ValueError(f"JSON release malformado: se esperaba {expected!r}, se encontró {got!r}.")
        self.position += 1

    def value(self):
        import json
        while True:
            self.whitespace()
            if not self._ensure():
                raise ValueError("JSON release truncado inesperadamente.")
            try:
                value, end = self.decoder.raw_decode(self.buffer, self.position)
                self.position = end
                return value
            except json.JSONDecodeError:
                if not self._fill():
                    raise ValueError("JSON release truncado o inválido.")

    def object_items(self, target_key: str) -> Iterator[tuple[str, dict]]:
        self.take("{")
        while True:
            self.whitespace()
            if not self._ensure():
                raise ValueError("JSON release truncado en el objeto principal.")
            if self.buffer[self.position] == "}":
                self.position += 1
                return
            key = self.value()
            if not isinstance(key, str):
                raise ValueError("Clave no textual en el objeto principal del dataset.")
            self.take(":")
            if key == target_key:
                self.take("{")
                while True:
                    self.whitespace()
                    if not self._ensure():
                        raise ValueError(f"JSON release truncado dentro de {target_key}.")
                    if self.buffer[self.position] == "}":
                        self.position += 1
                        break
                    record_key = self.value()
                    if not isinstance(record_key, (str, int)):
                        raise ValueError("Identificador de registro no válido.")
                    self.take(":")
                    record = self.value()
                    if isinstance(record, dict):
                        yield str(record_key), record
                    self.whitespace()
                    if not self._ensure():
                        raise ValueError(f"JSON release truncado dentro de {target_key}.")
                    separator = self.buffer[self.position]
                    self.position += 1
                    if separator == "}":
                        break
                    if separator != ",":
                        raise ValueError("Separador JSON no válido dentro del dataset.")
            else:
                self.value()
            self.whitespace()
            if not self._ensure():
                raise ValueError("JSON release truncado en el objeto principal.")
            separator = self.buffer[self.position]
            self.position += 1
            if separator == "}":
                return
            if separator != ",":
                raise ValueError("Separador JSON no válido en el objeto principal.")


def _open_json_text(path: Path):
    return gzip.open(path, "rt", encoding="utf-8") if path.suffix.lower() == ".gz" else path.open("r", encoding="utf-8")


def iter_data_records(path: Path) -> Iterator[tuple[str, dict]]:
    """Stream keyed records from a ygjson release JSON/GZIP file without loading it all."""
    with _open_json_text(path) as handle:
        yield from _JsonStreamReader(handle).object_items("data")


def read_release_meta(path: Path) -> dict:
    with _open_json_text(path) as handle:
        reader = _JsonStreamReader(handle)
        reader.take("{")
        while True:
            reader.whitespace()
            if not reader._ensure():
                break
            if reader.buffer[reader.position] == "}":
                break
            key = reader.value()
            reader.take(":")
            value = reader.value()
            if key == "meta":
                if not isinstance(value, dict) or not value.get("version") or not value.get("date"):
                    raise ValueError(f"Metadata incompleta en {path.name}.")
                return value
            reader.whitespace()
            if not reader._ensure() or reader.buffer[reader.position] != ",":
                break
            reader.position += 1
    raise ValueError(f"El archivo no contiene metadata de release: {path.name}")


def _request(url: str, timeout: int = 60):
    request = urllib.request.Request(url, headers={"User-Agent": "CARDVAULT-local-catalog-import/0.3.1"})
    return urllib.request.urlopen(request, timeout=timeout)


def _parse_sha256sums(text: str) -> dict[str, str]:
    found: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        match = re.match(r"^([a-fA-F0-9]{64})\s+\*?(.+?)\s*$", line)
        if match:
            found[Path(match.group(2).strip()).name] = match.group(1).lower()
            continue
        match = re.match(r"^SHA256\s*\((.+)\)\s*=\s*([a-fA-F0-9]{64})$", line, re.I)
        if match:
            found[Path(match.group(1).strip()).name] = match.group(2).lower()
    return found



def _validate_release_metadata(metadata: dict[str, dict]) -> dict:
    """Require matching release identifiers and the supported ygjson data contract."""
    if set(metadata) != set(ASSETS):
        raise RuntimeError("La release no contiene exactamente los tres datasets requeridos.")
    versions = {str(item.get("version")) for item in metadata.values()}
    dates = {str(item.get("date")) for item in metadata.values()}
    contracts = {item.get("contractVersion") for item in metadata.values()}
    if len(versions) != 1 or len(dates) != 1:
        raise RuntimeError("Los archivos descargados pertenecen a releases distintas.")
    if contracts != {SUPPORTED_CONTRACT_VERSION}:
        raise RuntimeError(
            "La versión del contrato de datos ygjson no es compatible con este importador "
            f"(esperada: {SUPPORTED_CONTRACT_VERSION}; recibida: {sorted(str(v) for v in contracts)}). "
            "No se ha importado nada; actualiza CARDVAULT antes de reintentar."
        )
    return dict(next(iter(metadata.values())))


def download_release(cache_dir: Path, progress=None) -> tuple[dict[str, Path], dict]:
    """Download the three required compressed datasets, report progress and verify SHA-256.

    ``progress`` is an optional callback receiving human-readable status messages.
    Partial files are kept separate from the last verified cache file and are removed
    after a failed attempt. Each asset is retried up to three times.
    """
    def report(message: str) -> None:
        if progress is not None:
            progress(message)

    cache_dir.mkdir(parents=True, exist_ok=True)
    manifest_url = SOURCE_RELEASES + "SHA256SUMS"
    report("Conectando con GitHub para consultar el manifiesto SHA-256...")
    try:
        with _request(manifest_url, timeout=30) as response:
            manifest_text = response.read().decode("utf-8")
    except Exception as exc:
        raise RuntimeError(
            "No se pudo descargar el manifiesto de checksums desde GitHub. "
            f"Comprueba la conexión a Internet y vuelve a intentarlo. Detalle: {exc}"
        ) from exc
    checksums = _parse_sha256sums(manifest_text)
    if not all(name in checksums for name in ASSETS):
        raise RuntimeError("El manifiesto de la release no contiene checksums para los tres archivos requeridos.")
    report("Manifiesto recibido. Se comprobarán los tres archivos antes de importar nada.")

    files: dict[str, Path] = {}
    for index, name in enumerate(ASSETS, start=1):
        target = cache_dir / name
        expected_hash = checksums[name]
        current_hash = None
        if target.is_file():
            digest = hashlib.sha256()
            with target.open("rb") as handle:
                for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                    digest.update(chunk)
            current_hash = digest.hexdigest()

        if current_hash == expected_hash:
            report(f"[{index}/{len(ASSETS)}] {name}: caché existente verificada, se reutiliza.")
            files[name] = target
            continue

        temporary = target.with_suffix(target.suffix + ".part")
        last_error: Exception | None = None
        downloaded_ok = False
        for attempt in range(1, 4):
            try:
                if temporary.exists():
                    temporary.unlink()
                digest = hashlib.sha256()
                downloaded = 0
                last_report_bytes = 0
                last_report_time = time.monotonic()
                report(f"[{index}/{len(ASSETS)}] Descargando {name} (intento {attempt}/3)...")
                with _request(SOURCE_RELEASES + name, timeout=45) as response:
                    raw_length = response.headers.get("Content-Length") if getattr(response, "headers", None) else None
                    try:
                        total_bytes = int(raw_length) if raw_length else None
                    except (TypeError, ValueError):
                        total_bytes = None
                    if total_bytes:
                        report(f"    Tamaño anunciado: {total_bytes / (1024 * 1024):.1f} MB")
                    with temporary.open("wb") as handle:
                        while True:
                            chunk = response.read(1024 * 1024)
                            if not chunk:
                                break
                            handle.write(chunk)
                            digest.update(chunk)
                            downloaded += len(chunk)
                            now = time.monotonic()
                            if downloaded - last_report_bytes >= 5 * 1024 * 1024 or now - last_report_time >= 2:
                                if total_bytes:
                                    percent = min(100.0, downloaded * 100.0 / total_bytes)
                                    detail = f"{downloaded / (1024 * 1024):.1f}/{total_bytes / (1024 * 1024):.1f} MB ({percent:.0f}%)"
                                else:
                                    detail = f"{downloaded / (1024 * 1024):.1f} MB recibidos"
                                report(f"    {name}: {detail}")
                                last_report_bytes = downloaded
                                last_report_time = now

                if total_bytes is not None and downloaded != total_bytes:
                    raise RuntimeError(
                        f"Descarga incompleta de {name}: se recibieron {downloaded} de {total_bytes} bytes."
                    )
                report(f"    Verificando SHA-256 de {name}...")
                actual_hash = digest.hexdigest()
                if actual_hash != expected_hash:
                    raise RuntimeError(f"El SHA-256 de {name} no coincide con la release.")
                temporary.replace(target)
                report(f"    {name}: descarga completa y SHA-256 correcto.")
                downloaded_ok = True
                break
            except KeyboardInterrupt:
                if temporary.exists():
                    temporary.unlink()
                raise
            except Exception as exc:
                last_error = exc
                if temporary.exists():
                    temporary.unlink()
                if attempt < 3:
                    wait_seconds = attempt * 2
                    report(f"    Falló {name}: {exc}. Reintento en {wait_seconds} s...")
                    time.sleep(wait_seconds)

        if not downloaded_ok:
            raise RuntimeError(
                f"No se pudo descargar y verificar {name} después de 3 intentos. "
                f"Último error: {last_error}"
            ) from last_error
        files[name] = target

    report("Leyendo metadata de los tres datasets y comprobando que pertenecen a la misma release...")
    metadata = {name: read_release_meta(path) for name, path in files.items()}
    release_meta = _validate_release_metadata(metadata)
    release_meta["sha256"] = {name: checksums[name] for name in ASSETS}
    report(f"Release validada: {release_meta['version']} · datos hasta {release_meta['date']}.")
    return files, release_meta


def import_catalog_records(conn, set_records: Iterable[tuple[str, dict]],
                           card_records: Iterable[tuple[str, dict]],
                           printing_records: Iterable[tuple[str, dict]], meta: dict,
                           progress=None) -> dict:
    """Import keyed ygjson records into an already-versioned CARDVAULT DB.

    The caller owns the transaction. Existing collection rows are not deleted or rewritten.
    """
    version = _text(meta.get("version"))
    dataset_date = _text(meta.get("date"))
    if not version or not dataset_date:
        raise ValueError("La metadata de ygjson necesita versión y fecha.")

    conn.execute(
        """INSERT OR IGNORE INTO data_source(id, name, homepage_url, source_type, terms_url, notes)
           VALUES (?, ?, ?, 'catalogue', ?, ?)""",
        (SOURCE_ID, SOURCE_NAME, SOURCE_HOME, SOURCE_LICENSE,
         "Dataset comunitario CC BY 4.0 con datos agregados de YGOPRODeck, Konami, Yugipedia, TCGCSV y Cardmarket. "
         "No oficial; los derechos de marcas, textos e imágenes de Yu-Gi-Oh! pertenecen a sus titulares."),
    )
    conn.execute(
        "UPDATE data_source SET name=?, homepage_url=?, terms_url=?, notes=? WHERE id=?",
        (SOURCE_NAME, SOURCE_HOME, SOURCE_LICENSE,
         "ygjson release dataset. Attribution: ArthurG-data/ygjson. See NOTICE for upstream data origins and third-party rights. "
         "CARDVAULT stores catalogue facts and external identifiers only; it does not redistribute card artwork.", SOURCE_ID),
    )

    run_id = f"ygjson-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:8]}"
    started_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    conn.execute(
        """INSERT INTO catalog_import_run
           (id, source_id, dataset_version, dataset_date, started_at, status, file_checksums_json)
           VALUES (?, ?, ?, ?, ?, 'running', ?)""",
        (run_id, SOURCE_ID, version, dataset_date, started_at,
         json.dumps(meta.get("sha256"), ensure_ascii=False, sort_keys=True) if isinstance(meta.get("sha256"), dict) else None),
    )

    set_id_map: dict[str, str] = {}
    set_date_by_lang: dict[tuple[str, str], str | None] = {}
    set_count = 0
    for set_key, row in set_records:
        market = (_text(row.get("market"), "tcg") or "tcg").lower()
        if market not in ("tcg", "ocg"):
            market = "tcg"
        set_name = _text(row.get("name"), set_key) or set_key
        release_list = row.get("releases") if isinstance(row.get("releases"), list) else []
        release_by_lang = {str(r.get("language")): r for r in release_list if isinstance(r, dict) and r.get("language")}
        primary_release = release_by_lang.get("en") or next(iter(release_by_lang.values()), {})
        release_date = _text(primary_release.get("releaseDate")) if isinstance(primary_release, dict) else None
        set_code = _text(row.get("code"))
        db_set_id = f"ygjson-set-{set_key}"
        set_id_map[set_key] = db_set_id
        region_key = f"{market.upper()}:{set_key}"
        identifiers = _language_map(row.get("identifiers"))
        counterpart = _text(row.get("counterpart"))
        conn.execute(
            """INSERT INTO set_release
               (id, game_id, set_name, set_code_prefix, region, release_date, source_id,
                external_set_id, market, set_type, series, era, counterpart_id)
               VALUES (?, 'yugioh', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET
                 set_name=excluded.set_name, set_code_prefix=excluded.set_code_prefix,
                 region=excluded.region, release_date=excluded.release_date,
                 source_id=excluded.source_id, external_set_id=excluded.external_set_id,
                 market=excluded.market, set_type=excluded.set_type, series=excluded.series,
                 era=excluded.era, counterpart_id=excluded.counterpart_id""",
            (db_set_id, set_name, set_code, region_key, release_date, SOURCE_ID,
             set_key, market, _text(row.get("type")), _text(row.get("series")),
             _text(row.get("era")), counterpart),
        )
        for lang, release in release_by_lang.items():
            translated_name = _text(release.get("name"))
            if not translated_name:
                continue
            key_art = _language_map(release.get("keyArt"))
            conn.execute(
                """INSERT INTO set_release_translation
                   (set_release_id, language_tag, set_name, set_code_prefix, release_date, key_art_url)
                   VALUES (?, ?, ?, ?, ?, ?)
                   ON CONFLICT(set_release_id, language_tag) DO UPDATE SET
                     set_name=excluded.set_name, set_code_prefix=excluded.set_code_prefix,
                     release_date=excluded.release_date, key_art_url=excluded.key_art_url""",
                (db_set_id, lang, translated_name, _text(release.get("prefix")),
                 _text(release.get("releaseDate")), _text(key_art.get("url"))),
            )
            set_date_by_lang[(set_key, lang)] = _text(release.get("releaseDate"))
        set_count += 1
        if progress and set_count % 500 == 0:
            progress("sets", set_count)

    card_uuid_to_id: dict[str, str] = {}
    card_oracle_to_id: dict[str, str] = {}
    print_ref_to_card_id: dict[str, str] = {}
    card_count = 0
    for card_key, row in card_records:
        card_id = _text(card_key)
        if not card_id:
            raise ValueError("Se encontró una carta sin identificador.")
        names = _language_map(row.get("names"))
        canonical_name = _text(names.get("en")) or _text(row.get("name")) or card_id
        texts = _language_map(row.get("text"))
        english_text = _language_map(texts.get("en"))
        description = _text(english_text.get("effect")) or _text(english_text.get("flavorText"))
        uuid_value = _text(row.get("uuid"))
        oracle_id = _text(row.get("oracleId"))
        if uuid_value:
            card_uuid_to_id[uuid_value] = card_id
        if oracle_id:
            card_oracle_to_id[oracle_id] = card_id
        for print_ref in row.get("prints", []) if isinstance(row.get("prints"), list) else []:
            if isinstance(print_ref, dict):
                print_ref = print_ref.get("id") or print_ref.get("uuid") or print_ref.get("key")
            if print_ref is not None:
                print_ref_to_card_id[str(print_ref)] = card_id

        conn.execute(
            """INSERT INTO card
               (id, game_id, canonical_name, card_type, attribute, race, level, atk, def,
                description, external_passcode, source_id, catalog_uuid, oracle_id, kind, frame,
                monster_type, spell_trap_subtype, is_physical, is_tournament_legal,
                is_match_winner, games_json, cardmarket_metacard_id, skill_character, rank,
                link_rating, link_arrows_json, scale, atk_unknown, def_unknown, has_effect,
                is_tuner, typeline_json, subtypes_json, abilities_json, treated_as_name,
                treated_as_archetypes_json, archetypes_json, aliases_json, legalities_json,
                tcg_date, ocg_date, updated_at)
               VALUES (?, 'yugioh', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET
                 canonical_name=excluded.canonical_name, card_type=excluded.card_type,
                 attribute=excluded.attribute, race=excluded.race, level=excluded.level,
                 atk=excluded.atk, def=excluded.def, description=excluded.description,
                 external_passcode=excluded.external_passcode, source_id=excluded.source_id,
                 catalog_uuid=excluded.catalog_uuid, oracle_id=excluded.oracle_id,
                 kind=excluded.kind, frame=excluded.frame, monster_type=excluded.monster_type,
                 spell_trap_subtype=excluded.spell_trap_subtype, is_physical=excluded.is_physical,
                 is_tournament_legal=excluded.is_tournament_legal, is_match_winner=excluded.is_match_winner,
                 games_json=excluded.games_json, cardmarket_metacard_id=excluded.cardmarket_metacard_id,
                 skill_character=excluded.skill_character, rank=excluded.rank,
                 link_rating=excluded.link_rating, link_arrows_json=excluded.link_arrows_json,
                 scale=excluded.scale, atk_unknown=excluded.atk_unknown, def_unknown=excluded.def_unknown,
                 has_effect=excluded.has_effect, is_tuner=excluded.is_tuner,
                 typeline_json=excluded.typeline_json, subtypes_json=excluded.subtypes_json,
                 abilities_json=excluded.abilities_json, treated_as_name=excluded.treated_as_name,
                 treated_as_archetypes_json=excluded.treated_as_archetypes_json,
                 archetypes_json=excluded.archetypes_json, aliases_json=excluded.aliases_json,
                 legalities_json=excluded.legalities_json, tcg_date=excluded.tcg_date,
                 ocg_date=excluded.ocg_date, updated_at=excluded.updated_at""",
            (card_id, canonical_name, _text(row.get("kind")), _text(row.get("attribute")),
             _text(row.get("monsterType")) or _text(row.get("race")), _int(row.get("level")),
             _int(row.get("atk")), _int(row.get("def")), description, _text(row.get("passcode")),
             SOURCE_ID, uuid_value, oracle_id, _text(row.get("kind")), _text(row.get("frame")),
             _text(row.get("monsterType")), _text(row.get("spellTrapSubtype")),
             _bool_int(row.get("isPhysical")), _bool_int(row.get("isTournamentLegal")),
             _bool_int(row.get("isMatchWinner")),
             json.dumps(row.get("games"), ensure_ascii=False) if isinstance(row.get("games"), list) else None,
             _int(_language_map(row.get("identifiers")).get("cardmarketMetacardId")),
             _text(row.get("skillCharacter")), _int(row.get("rank")), _int(row.get("linkRating")),
             json.dumps(row.get("linkArrows"), ensure_ascii=False) if isinstance(row.get("linkArrows"), list) else None,
             _int(row.get("scale")), _bool_int(row.get("atkUnknown")), _bool_int(row.get("defUnknown")),
             _bool_int(row.get("hasEffect")), _bool_int(row.get("isTuner")),
             json.dumps(row.get("typeline"), ensure_ascii=False) if isinstance(row.get("typeline"), list) else None,
             json.dumps(row.get("subtypes"), ensure_ascii=False) if isinstance(row.get("subtypes"), list) else None,
             json.dumps(row.get("abilities"), ensure_ascii=False) if isinstance(row.get("abilities"), list) else None,
             _text(row.get("treatedAsName")),
             json.dumps(row.get("treatedAsArchetypes"), ensure_ascii=False) if isinstance(row.get("treatedAsArchetypes"), list) else None,
             json.dumps(row.get("archetypes"), ensure_ascii=False) if isinstance(row.get("archetypes"), list) else None,
             json.dumps(row.get("aliases"), ensure_ascii=False) if isinstance(row.get("aliases"), list) else None,
             json.dumps(row.get("legalities"), ensure_ascii=False) if isinstance(row.get("legalities"), dict) else None,
             _text(row.get("tcgDate")), _text(row.get("ocgDate")),
             datetime.now(timezone.utc).isoformat(timespec="seconds")),
        )

        for lang, name_value in names.items():
            name = _text(name_value)
            if not name or len(str(lang)) > 16:
                continue
            conn.execute(
                """INSERT INTO card_name(card_id, language_tag, name, is_official, source_id)
                   VALUES (?, ?, ?, 0, ?)
                   ON CONFLICT(card_id, language_tag, name) DO UPDATE SET source_id=excluded.source_id""",
                (card_id, str(lang), name, SOURCE_ID),
            )
        if not names:
            conn.execute(
                "INSERT OR IGNORE INTO card_name(card_id, language_tag, name, is_official, source_id) VALUES (?, 'en', ?, 0, ?)",
                (card_id, canonical_name, SOURCE_ID),
            )

        for lang, text_record in texts.items():
            if not isinstance(text_record, dict):
                continue
            conn.execute(
                """INSERT INTO card_text(card_id, language_tag, effect, pendulum_effect, flavor_text, source_id)
                   VALUES (?, ?, ?, ?, ?, ?)
                   ON CONFLICT(card_id, language_tag) DO UPDATE SET
                     effect=excluded.effect, pendulum_effect=excluded.pendulum_effect,
                     flavor_text=excluded.flavor_text, source_id=excluded.source_id""",
                (card_id, str(lang), _text(text_record.get("effect")),
                 _text(text_record.get("pendulumEffect")), _text(text_record.get("flavorText")), SOURCE_ID),
            )
        card_count += 1
        if progress and card_count % 2500 == 0:
            progress("cards", card_count)

    printing_count = 0
    for printing_key, row in printing_records:
        card_ref = _text(row.get("card")) or _text(row.get("cardId")) or _text(row.get("card_id"))
        card_id = None
        if card_ref:
            # Prefer the explicit card reference. If it is unknown, fail closed rather
            # than silently associating the printing with another card via its print UUID.
            card_id = card_uuid_to_id.get(card_ref) or card_oracle_to_id.get(card_ref)
            if card_id is None and conn.execute("SELECT 1 FROM card WHERE id=?", (card_ref,)).fetchone() is not None:
                card_id = card_ref
        else:
            print_ref = _text(row.get("print"))
            card_id = print_ref_to_card_id.get(print_ref or "") or print_ref_to_card_id.get(printing_key)
            if not card_id:
                oracle_ref = _text(row.get("oracleId")) or _text(row.get("oracle_id"))
                card_id = card_oracle_to_id.get(oracle_ref or "")
        if not card_id or conn.execute("SELECT 1 FROM card WHERE id=?", (card_id,)).fetchone() is None:
            raise ValueError(f"La impresión {printing_key} no se puede asociar a una carta conocida; se cancela la importación.")

        source_set_id = _text(row.get("set")) or _text(row.get("setId"))
        db_set_id = set_id_map.get(source_set_id or "")
        if not db_set_id:
            raise ValueError(f"La impresión {printing_key} referencia la expansión ausente {source_set_id!r}.")
        market = (_text(row.get("market"), "tcg") or "tcg").lower()
        if market not in ("tcg", "ocg"):
            market = "tcg"
        language = _text(row.get("language"), "und") or "und"
        edition, raw_edition = _edition(row.get("edition"))
        rarity_raw = _text(row.get("rarity"))
        rarity = _rarity_label(rarity_raw)
        identifiers = _language_map(row.get("identifiers"))
        tcgplayer_price = _language_map(row.get("tcgplayerPrice"))
        tcg_ids = identifiers.get("tcgplayerProductIds")
        if not isinstance(tcg_ids, list):
            single_tcg = (
                identifiers.get("tcgplayerProductId")
                or row.get("tcgplayerProductId")
                or tcgplayer_price.get("productId")
            )
            tcg_ids = [single_tcg] if single_tcg is not None else []
        tcg_ids = [value for value in tcg_ids if _int(value) is not None]
        tcg_product_id = _int(tcg_ids[0]) if len(tcg_ids) == 1 else None
        print_uuid = _text(row.get("print")) or _text(row.get("uuid"))
        set_number = _text(row.get("number")) or _text(row.get("setCode"))
        release_date = set_date_by_lang.get((source_set_id or "", language))
        if not release_date:
            release_date = conn.execute("SELECT release_date FROM set_release WHERE id=?", (db_set_id,)).fetchone()[0]

        conn.execute(
            """INSERT INTO printing
               (id, card_id, set_release_id, set_code, collector_number, rarity, rarity_code,
                language_tag, region, edition, finish, release_date, source_id, verification_status,
                market, print_uuid, raw_edition, raw_rarity, rarity_tier, illustration_id,
                artwork_id, konami_illustration_id, cardmarket_product_id, tcgplayer_product_id,
                tcgplayer_subtype, source_version, tcgplayer_product_ids_json, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'source-confirmed', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET
                 card_id=excluded.card_id, set_release_id=excluded.set_release_id,
                 set_code=excluded.set_code, collector_number=excluded.collector_number,
                 rarity=excluded.rarity, rarity_code=excluded.rarity_code,
                 language_tag=excluded.language_tag, region=excluded.region,
                 edition=excluded.edition, finish=excluded.finish, release_date=excluded.release_date,
                 source_id=excluded.source_id, verification_status=excluded.verification_status,
                 market=excluded.market, print_uuid=excluded.print_uuid, raw_edition=excluded.raw_edition,
                 raw_rarity=excluded.raw_rarity, rarity_tier=excluded.rarity_tier,
                 illustration_id=excluded.illustration_id, artwork_id=excluded.artwork_id,
                 konami_illustration_id=excluded.konami_illustration_id,
                 cardmarket_product_id=excluded.cardmarket_product_id,
                 tcgplayer_product_id=excluded.tcgplayer_product_id,
                 tcgplayer_subtype=excluded.tcgplayer_subtype, source_version=excluded.source_version,
                 tcgplayer_product_ids_json=excluded.tcgplayer_product_ids_json, updated_at=excluded.updated_at""",
            (str(printing_key), card_id, db_set_id, set_number, _collector_number(set_number),
             rarity, rarity_raw, language, _text(row.get("region")), edition,
             _text(row.get("finish")), release_date, SOURCE_ID, market, print_uuid,
             raw_edition, rarity_raw, _int(row.get("tier")), _text(row.get("illustrationId")),
             _text(row.get("artworkId")), _text(row.get("konamiIllustrationId")),
             _int(identifiers.get("cardmarketProductId") or row.get("cardmarketProductId")),
             tcg_product_id, _text(tcgplayer_price.get("subTypeName") or tcgplayer_price.get("subtype")
                                    or _language_map(row.get("tcgplayer")).get("subtype")),
             version, json.dumps(tcg_ids, ensure_ascii=False),
             datetime.now(timezone.utc).isoformat(timespec="seconds")),
        )
        printing_count += 1
        if progress and printing_count % 10000 == 0:
            progress("printings", printing_count)

    completed_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    conn.execute(
        """UPDATE catalog_import_run SET imported_cards=?, imported_sets=?, imported_printings=?,
           completed_at=?, status='completed' WHERE id=?""",
        (card_count, set_count, printing_count, completed_at, run_id),
    )
    return {
        "run_id": run_id, "dataset_version": version, "dataset_date": dataset_date,
        "imported_cards": card_count, "imported_sets": set_count, "imported_printings": printing_count,
    }


def import_release_files(conn, files: dict[str, Path], meta: dict, progress=None) -> dict:
    return import_catalog_records(
        conn,
        iter_data_records(files["AllSets.json.gz"]),
        iter_data_records(files["AllCards.json.gz"]),
        iter_data_records(files["AllPrintings.json.gz"]),
        meta,
        progress=progress,
    )
