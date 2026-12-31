# CARDVAULT catalogue import troubleshooting

## 0.3.0 appeared to stop after “Downloading/validating manifest and three compressed datasets”

The 0.3.0 importer streamed the release assets without printing progress. The console could therefore remain visually unchanged while a download was active. It did not mean the database import had started.

In 0.3.1 the importer reports the manifest request, each asset name, the server-announced size when available, downloaded MB and percentage, SHA-256 verification, cache reuse and retry messages. A network read has a timeout and each asset gets up to three attempts.

## Safe recovery from a 0.3.0 run

1. In the console where the old import is running, press `Ctrl+C` once. The 0.3.0 script is still in the download/validation stage at this point; it has not reached the pre-import backup or catalogue transaction. The collection is not being modified by that download.
2. Close the control panel with option 6 after the importer returns to it.
3. Extract the 0.3.1 patch ZIP into the CARDVAULT project root and allow the listed files to be replaced. Do not delete `%LOCALAPPDATA%\CARDVAULT` or the `catalog-cache` folder.
4. Run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\scripts\Test-CARDVAULT.ps1"`.
5. Open the control panel and choose option 5 again.

The next run checks existing cached files against the current SHA-256 manifest. A valid cached file is reused. An incomplete `.part` file is removed and downloaded again. The verified final cache file is not replaced until its SHA-256 matches.

## If the new importer reports a timeout

Check that `https://github.com` is reachable from the PC and that antivirus/firewall/proxy settings are not blocking Python. The exact URL and failing dataset are printed. Retrying is safe; the catalogue database transaction starts only after all three downloads and metadata checks succeed.
