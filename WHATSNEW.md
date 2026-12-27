[English](#english) | [Italiano](#italiano)

---

# English

## [v0.14.0] - 2026-12-27

### Added
- Interactive click-and-drag **Hue & Lightness color strip picker** (`color_strip.js`) in the Per-Key Editor, bidirectionally synchronized with swatches, hex input, and native color picker.

## [v0.13.0] - 2026-12-27

### Added
- Restored the **"Save to Keyboard (Flash)"** button in the Per-Key Web UI (`POST /api/rgb/custom`) so custom per-key RGB layouts persist directly in onboard keyboard flash memory without running any background software.

### Fixed
- Corrected `EVisionMode.CUSTOM` from `0x14` to hardware-verified `0x13` for Ziyoulang K87 (`320F:50C2` / `320F:50C3`), which activates onboard `CMD 0x0B` Slot 0 per-key flash storage.

## [v0.12.0] - 2026-12-27

### Added
- Automatic dual-PID detection for Ziyoulang K87 RGB Tri-Mode: `320F:50C3` (2.4 GHz wireless dongle) and `320F:50C2` (USB-C wired), including both PIDs in Linux `udev` rules.

### Fixed
- Disabled macOS exclusive HID seizing (`hid_darwin_set_open_exclusive(0)`) before `open_path()` so macOS IOKit can open the shared `IF=1` keyboard/vendor endpoint (`320F:50C2` / `320F:50C3`) cleanly without `open failed`.

## [v0.11.0] - 2026-12-27

### Added
- Ready-to-use Linux udev rules (`contrib/linux/99-k87-rgb.rules`) and `k87-rgb udev-rules [--raw]` CLI helper for non-root HID access.

## [v0.10.0] - 2026-12-27

### Added
- Cross-platform login auto-start (`k87-rgb autostart enable|disable|status`) supporting Windows Startup (`.vbs`), macOS LaunchAgent (`~/Library/LaunchAgents/net.gaskb.k87-rgb.plist`), and Linux (`systemd --user` unit with XDG `.desktop` fallback).

## [v0.9.0] - 2026-12-27

### Added
- Linux HID endpoint fallback (`interface_number=1` when `usage_page` is reported as `0x0000`) and explicit `--interface` / `--path` CLI overrides on EVision commands and `ui`.
- OS-specific HID troubleshooting hints (`os_hid_error_hint`) for Linux (`udev`), macOS (`Input Monitoring` / `--vendor-only`), and Windows.

## [v0.8.2] - 2026-12-27

### Fixed
- Handle HTTP errors with toast notification when deleting presets in the Web UI (`app.js`).
- Replaced `innerHTML` keycap/matrix rendering with safe DOM node creation (`textContent`) in `keyboard_ui.js`.
- Removed stale static `v0.5.0` fallback labels in `index.html` and added the GitHub repository link to the About modal.

## [v0.8.1] - 2026-12-27

### Fixed
- Persist `{"mode": "hardware"}` in `state.json` when applying hardware modes or saving custom colorsets so `--restore` does not overwrite hardware effects on reboot.
- Close stale HID handles on `EVisionProtocolError` across all `KeyboardService` write operations to enable automatic USB reconnection after unplug/replug.
- Removed unused `CMD_V2_SEND_DYNAMIC_COLORS` import in `src/k87_rgb/web/service.py`.

## [v0.8.0] - 2026-12-24

### Added
- Automatic persistence and startup restoration (`--restore`, `GET /api/state`) of the last active per-key RGB layout in `~/.k87-rgb/state.json`.
- Silent Windows Startup auto-start manager (`k87-rgb autostart enable|disable|status`) using `pythonw.exe` via WScript launcher with zero console popup.

## [v0.7.1] - 2026-12-24

### Fixed
- Corrected `Enter` key LED index from `60` to `61` in `K87_TKL_LAYOUT` (all 87 keys now verified).

## [v0.7.0] - 2026-12-24

### Added
- Complete hardware-verified 87-key TKL LED index map for Ziyoulang K87 RGB Tri-Mode (`320F:50C3`), including Row 4 (`Z=66`..`-=75`, `RShift=77`, `Up=78`), Row 5 (`Space=85`, `AltGr=89`..`Right=95`), and `PgUp=62` / `PgDn=63`.

## [v0.6.2] - 2026-12-24

### Fixed
- Match `cmd` and `offset` when reading HID responses in `EVisionClient.query()` so stale `CMD 0x12` replies in the OS HID queue can never corrupt `CMD 0x05` / `CMD 0x06` config read-modify-write operations.

## [v0.6.1] - 2026-12-24

### Fixed
- Updated default 87-key TKL LED index map (`src/k87_rgb/layout.py`) to Ziyoulang K87's verified row-major (`row * 16 + col`) matrix so every key matches its physical position.
- Removed the unsupported `Custom 0x14` flash button from the Per-Key UI to prevent accidentally turning off K87 LEDs.

## [v0.6.0] - 2026-12-24

### Fixed
- Use 24-byte (8 RGB LEDs) packet chunking for `CMD 0x12` and `CMD 0x0B` LED uploads to match the Telink/EVision K87 firmware limit, illuminating all 87 keys across the full board.
- Upgraded direct-mode keep-alive to a 250 ms full-frame refresh so per-key RGB stays completely steady with zero blinking.

## [v0.5.1] - 2026-12-24

### Fixed
- Use full 48-byte read-modify-write at `offset=0` for `CMD 0x06` (`WRITE_CONFIG`) so hardware lighting modes (Static, Breathing, Wave, etc.) persist reliably on Ziyoulang K87 (`320F:50C3`).
- Disabled 1-byte `CMD 0x12` keep-alive ping that caused periodic LED blinking on Telink/EVision K87 firmware.

## [v0.5.0] - 2026-12-24

### Added
- Local **K87 RGB Studio** web GUI (`k87-rgb ui`) styled with `gaskb-style` Material Design 3 (Light/Dark mode, multi-theme seed switcher, SVG favicon, About modal, unified footer with version badges and Ko-fi link).
- Interactive 87-key TKL per-key RGB editor with click/drag painting, quick zones, live RAM preview with automatic keep-alive thread (preventing EVision V2 direct-mode timeout), onboard flash save (`CMD 0x0B`), hardware mode controls (`CMD 0x06`), 0–127 LED matrix mapper, and local preset storage.
- FastAPI REST backend and full `pytest` integration test suite (`tests/test_web_app.py`).

## [v0.4.0] - 2026-12-24

### Added
- EVision V2 RGB controller (`src/k87_rgb/rgb_controller.py`) supporting RAM-only direct per-key RGB (`CMD 0x12` / `CMD 0x13`), persistent hardware modes (`CMD 0x06`), and onboard custom per-key colorsets (`CMD 0x0B`).
- CLI commands `k87-rgb set-color`, `k87-rgb set-key`, and `k87-rgb reset-direct` with chunked 56-byte EVision transport and unit tests.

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

## [v0.14.0] - 2026-12-27

### Novità
- Aggiunto selettore colore interattivo a **striscia continua Tonalità + Tono** (`color_strip.js`, click & drag) nel *Per-Key Editor*, sincronizzato in tempo reale con swatch, campo hex e color picker nativo.

## [v0.13.0] - 2026-12-27

### Novità
- Ripristinato il pulsante **"Salva su Tastiera (Flash)"** nella Web UI Per-Key (`POST /api/rgb/custom`) per salvare gli schemi RGB per-key direttamente nella memoria flash della tastiera senza bisogno di software in background.

### Correzioni
- Corretto `EVisionMode.CUSTOM` da `0x14` al valore verificato su hardware `0x13` per Ziyoulang K87 (`320F:50C2` / `320F:50C3`), che attiva lo Slot 0 per-key scritto in flash con `CMD 0x0B`.

## [v0.12.0] - 2026-12-27

### Novità
- Auto-rilevamento dual-PID per Ziyoulang K87 RGB Tri-Mode: `320F:50C3` (dongle wireless 2.4 GHz) e `320F:50C2` (cablata USB-C), inclusi entrambi nelle regole `udev` Linux.

### Correzioni
- Disabilitato il seizing esclusivo HID su macOS (`hid_darwin_set_open_exclusive(0)`) prima di `open_path()`, permettendo a macOS IOKit di aprire l'interfaccia condivisa `IF=1` (`320F:50C2` / `320F:50C3`) senza errore `open failed`.

## [v0.11.0] - 2026-12-27

### Novità
- Regole udev Linux pronte all'uso (`contrib/linux/99-k87-rgb.rules`) e comando CLI helper `k87-rgb udev-rules [--raw]` per l'accesso HID senza privilegi root.

## [v0.10.0] - 2026-12-27

### Novità
- Gestione avvio automatico cross-platform (`k87-rgb autostart enable|disable|status`) con supporto a Windows Startup (`.vbs`), macOS LaunchAgent (`~/Library/LaunchAgents/net.gaskb.k87-rgb.plist`) e Linux (`systemd --user` con fallback XDG `.desktop`).

## [v0.9.0] - 2026-12-27

### Novità
- Fallback automatico endpoint HID su Linux (`interface_number=1` quando `usage_page` viene riportato come `0x0000`) e flag CLI espliciti `--interface` / `--path` sui comandi EVision e `ui`.
- Suggerimenti diagnostici specifici per sistema operativo (`os_hid_error_hint`) per Linux (`udev`), macOS (`Input Monitoring` / `--vendor-only`) e Windows.

## [v0.8.2] - 2026-12-27

### Correzioni
- Aggiunta gestione errori (`try/catch` con toast) sull'eliminazione dei preset nella Web UI (`app.js`).
- Sostituito `innerHTML` con creazione sicura di nodi DOM (`textContent`) in `keyboard_ui.js`.
- Rimossi i fallback statici obsoleti `v0.5.0` in `index.html` e aggiunto il link al repository GitHub nel modale *Info su...*.

## [v0.8.1] - 2026-12-27

### Correzioni
- Salvataggio di `{"mode": "hardware"}` in `state.json` anche quando si applicano modalità hardware o colorset custom, evitando che `--restore` sovrascriva l'effetto hardware al riavvio.
- Chiusura automatica dell'handle HID su `EVisionProtocolError` in tutte le operazioni di scrittura di `KeyboardService`, garantendo la riconnessione USB dopo scollegamento/ricollegamento.
- Rimosso import inutilizzato `CMD_V2_SEND_DYNAMIC_COLORS` in `src/k87_rgb/web/service.py`.

## [v0.8.0] - 2026-12-24

### Novità
- Salvataggio automatico e ripristino all'avvio (`--restore`, `GET /api/state`) dell'ultimo schema RGB per-key in `~/.k87-rgb/state.json`.
- Gestione avvio automatico silenzioso su Windows (`k87-rgb autostart enable|disable|status`) tramite `pythonw.exe` senza alcuna finestra console.

## [v0.7.1] - 2026-12-24

### Correzioni
- Corretto l'indice LED del tasto `Enter` da `60` a `61` in `K87_TKL_LAYOUT` (tutti gli 87 tasti verificati).

## [v0.7.0] - 2026-12-24

### Novità
- Mappa LED completa e verificata su hardware di tutti gli 87 tasti TKL della Ziyoulang K87 RGB Tri-Mode (`320F:50C3`), inclusa Riga 4 (`Z=66`..`-=75`, `RShift=77`, `Su=78`), Riga 5 (`Space=85`, `AltGr=89`..`Dx=95`) e `PgUp=62` / `PgDn=63`.

## [v0.6.2] - 2026-12-24

### Correzioni
- Verifica di `cmd` e `offset` nelle risposte HID lette da `EVisionClient.query()` per scartare eventuali pacchetti residui di `CMD 0x12` in coda ed evitare corruzioni del blocco config `CMD 0x05` / `CMD 0x06`.

## [v0.6.1] - 2026-12-24

### Correzioni
- Aggiornata la mappa predefinita degli 87 tasti TKL (`src/k87_rgb/layout.py`) alla matrice row-major (`row * 16 + col`) verificata sulla Ziyoulang K87, allineando i tasti alle posizioni fisiche reali.
- Rimosso il pulsante di salvataggio flash `Custom 0x14` non supportato dal firmware K87 per evitare lo spegnimento accidentale dei LED.

## [v0.6.0] - 2026-12-24

### Correzioni
- Aggiornato l'invio dei pacchetti LED (`CMD 0x12` e `CMD 0x0B`) a blocchi da 24 byte (8 LED RGB per pacchetto) secondo il limite del firmware Telink/EVision della K87, illuminando tutti gli 87 tasti dell'intera tastiera.
- Aggiornato il keep-alive della modalità diretta a un refresh del frame completo ogni 250 ms per mantenere il per-key fisso e privo di lampeggi.

## [v0.5.1] - 2026-12-24

### Correzioni
- Aggiornato `CMD 0x06` (`WRITE_CONFIG`) per scrivere sempre il blocco completo da 48 byte in read-modify-write da `offset=0`, rendendo stabili e persistenti le modalità hardware (Static, Breathing, Wave, ecc.) sulla Ziyoulang K87 (`320F:50C3`).
- Disabilitato il ping keep-alive da 1 byte su `CMD 0x12` che causava spegnimenti ciclici dei LED sul firmware Telink/EVision della K87.

## [v0.5.0] - 2026-12-24

### Novità
- Interfaccia grafica web locale **K87 RGB Studio** (`k87-rgb ui`) in stile `gaskb-style` Material Design 3 (tema Light/Dark, selettore palette seed, favicon SVG, modale *Info su...*, footer unificato con badge versione e link Ko-fi).
- Editor interattivo TKL 87 tasti per-key con pittura click/drag, selezioni rapide, anteprima live in RAM con thread keep-alive automatico (risolve il timeout della modalità diretta EVision V2), salvataggio permanente sulla tastiera (`CMD 0x0B`), gestione modalità hardware (`CMD 0x06`), calibratore matrice LED 0–127 e preset locali.
- Backend REST FastAPI e suite completa di test di integrazione `pytest` (`tests/test_web_app.py`).

## [v0.4.0] - 2026-12-24

### Novità
- Controller RGB EVision V2 (`src/k87_rgb/rgb_controller.py`) con supporto per modalità diretta per-key in RAM (`CMD 0x12` / `CMD 0x13`), modalità hardware persistenti (`CMD 0x06`) e colorset custom su memoria della tastiera (`CMD 0x0B`).
- Comandi CLI `k87-rgb set-color`, `k87-rgb set-key` e `k87-rgb reset-direct` con trasporto a blocchi da 56 byte e test unitari.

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
