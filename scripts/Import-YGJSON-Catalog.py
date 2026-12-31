from __future__ import annotations

import socket
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from apps.api import main  # noqa: E402
from apps.api.catalog_importer import download_release, import_release_files  # noqa: E402


def ensure_api_stopped() -> None:
    try:
        with socket.create_connection(("127.0.0.1", 8765), timeout=0.5):
            raise RuntimeError(
                "CARDVAULT API parece estar activa en el puerto 8765. "
                "Cierra CARDVAULT desde el panel (opción 4) y vuelve a ejecutar la importación."
            )
    except OSError:
        return


def main_cli() -> int:
    print("CARDVAULT · Importador de catálogo ygjson", flush=True)
    ensure_api_stopped()

    # Migrate the database before fetching or importing data. No catalogue rows are modified here.
    main.initialize_database()
    cache_dir = main.DB_PATH.parent / "catalog-cache" / "ygjson"
    print(f"Caché de datos: {cache_dir}", flush=True)
    print("Descargando/validando manifiesto y tres datasets comprimidos.", flush=True)
    print("El importador mostrará tamaño, progreso, porcentaje y reintentos; la primera descarga puede tardar.", flush=True)

    def report_download_progress(message: str) -> None:
        print(message, flush=True)

    files, meta = download_release(cache_dir, progress=report_download_progress)
    print(f"Release detectada: {meta['version']} · datos hasta {meta['date']}", flush=True)

    # Preserve the current database only after all assets have passed checksum and release checks.
    backup = main.backup_database()
    print(f"Copia de seguridad creada: {backup['id']}", flush=True)

    def report_progress(kind: str, count: int) -> None:
        labels = {"sets": "Expansiones", "cards": "Cartas", "printings": "Impresiones"}
        print(f"  {labels.get(kind, kind)} procesadas: {count:,}", flush=True)

    print("Importando registros en la base de datos local (puede tardar varios minutos)...", flush=True)
    with main.connect() as conn:
        result = import_release_files(conn, files, meta, progress=report_progress)

    print("\nImportación completada.", flush=True)
    print(f"  Cartas:       {result['imported_cards']:,}", flush=True)
    print(f"  Expansiones:  {result['imported_sets']:,}", flush=True)
    print(f"  Impresiones:  {result['imported_printings']:,}", flush=True)
    print(f"  Dataset:      {result['dataset_version']} ({result['dataset_date']})", flush=True)
    print("Los datos de tu colección y ubicaciones no se han borrado.", flush=True)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main_cli())
    except KeyboardInterrupt:
        print("\nImportación cancelada. La transacción de base de datos no se ha confirmado.", file=sys.stderr)
        raise SystemExit(130)
    except Exception as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
