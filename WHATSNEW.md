[English](#english) | [Italiano](#italiano)

---

# English

## [v0.3.0] - 2026-12-24

### Added
- EVision 64-byte HID protocol layer (`src/k87_rgb/protocol.py`) with packet framing, 16-bit checksum calculation, response parsing, and timeout-protected HID transport.
- Read-only `k87-rgb probe` CLI command sending `CMD 0x03` (`READ_CAPABILITIES`) and `CMD 0x05` (`READ_CONFIG`) to identify EVision V2 vs V1 firmware safely.

## [v0.2.0] - 2026-12-24

### Added
- Read-only USB HID 1.11 Report Descriptor reader and parser (`--descriptors`) extracting Report IDs, Input/Output/Feature payload lengths, and raw hex dumps.
- `--vendor-only` filter flag on `k87-rgb inspect` to focus on vendor-defined channels (`UsagePage >= 0xFF00`).

## [v0.1.0] - 2026-12-24

### Added
- Initial project structure (`k87-rgb`) with MIT license, bilingual documentation, and `pytest` test suite.
- Safe, read-only HID interface inspector (`k87-rgb inspect`) targeting `VID 0x320F` / `PID 0x50C3` to list interface numbers, usage pages, usages, paths, and vendor-defined channels.

---

# Italiano

## [v0.3.0] - 2026-12-24

### Novità
- Layer di protocollo HID EVision a 64 byte (`src/k87_rgb/protocol.py`) con framing dei pacchetti, calcolo checksum a 16 bit, parsing delle risposte e trasporto HID con timeout.
- Comando CLI in sola lettura `k87-rgb probe` (`CMD 0x03` `READ_CAPABILITIES` e `CMD 0x05` `READ_CONFIG`) per identificare in sicurezza firmware EVision V2 vs V1.

## [v0.2.0] - 2026-12-24

### Novità
- Lettore e parser USB HID 1.11 Report Descriptor in sola lettura (`--descriptors`) per estrarre Report ID, dimensioni Input/Output/Feature e dump esadecimale grezzo.
- Flag `--vendor-only` su `k87-rgb inspect` per filtrare i soli canali vendor-defined (`UsagePage >= 0xFF00`).

## [v0.1.0] - 2026-12-24

### Novità
- Struttura iniziale del progetto (`k87-rgb`) con licenza MIT, documentazione bilingue e suite di test `pytest`.
- Ispettore HID sicuro in sola lettura (`k87-rgb inspect`) per `VID 0x320F` / `PID 0x50C3` che elenca numeri di interfaccia, usage page, usage, percorsi e canali vendor-defined.
