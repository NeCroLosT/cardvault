# CARDVAULT development setup

Runtime dependencies are declared in `requirements.txt` and installed by `scripts/Start-CARDVAULT.ps1`.

Development and test dependencies are declared separately in `requirements-dev.txt`:

- `pytest` for the API test suite.
- `httpx2` for Starlette's current `TestClient` implementation.

Run `scripts/Test-CARDVAULT.ps1` to install/check the development dependencies, execute the API tests, and build the frontend. The script is designed to be repeatable on a fresh virtual environment.

The `httpx2` dependency avoids Starlette's deprecation path for using legacy `httpx` with `TestClient`. See the [Starlette TestClient documentation](https://starlette.dev/testclient/).
