[English](#english) | [Italiano](#italiano)

---

# English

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

## [v0.2.0] - 2026-12-24

### Novità
- Lettore e parser USB HID 1.11 Report Descriptor in sola lettura (`--descriptors`) per estrarre Report ID, dimensioni Input/Output/Feature e dump esadecimale grezzo.
- Flag `--vendor-only` su `k87-rgb inspect` per filtrare i soli canali vendor-defined (`UsagePage >= 0xFF00`).

## [v0.1.0] - 2026-12-24

### Novità
- Struttura iniziale del progetto (`k87-rgb`) con licenza MIT, documentazione bilingue e suite di test `pytest`.
- Ispettore HID sicuro in sola lettura (`k87-rgb inspect`) per `VID 0x320F` / `PID 0x50C3` che elenca numeri di interfaccia, usage page, usage, percorsi e canali vendor-defined.
