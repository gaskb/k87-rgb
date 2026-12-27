[English](#english) | [Italiano](#italiano)

---

# English

## k87-rgb

Open-source cross-platform (**Windows, macOS, Linux**) software to inspect and configure RGB key lighting on the **Ziyoulang K87 RGB Tri-Mode** mechanical keyboard (equivalent to Mambasnake x Ziyoulang K87 / Free Wolf K87 RGB), built around the EVision / Sonix USB controller (`VID 0x320F`, `PID 0x50C3` 2.4 GHz wireless & `PID 0x50C2` USB-C wired).

> [!NOTE]
> Currently at `v0.14.0`: includes a local **gaskb-style Material 3 Web GUI (`k87-rgb ui`)** with a hardware-verified 87-key TKL per-key RGB editor, **interactive click-and-drag Hue & Lightness color strips**, **persistent onboard per-key flash save (`CMD 0x0B` + `mode 0x13`)** that stays stored on the keyboard even with no background software running, automatic 250 ms RAM streaming, **cross-platform login auto-start (`k87-rgb autostart enable`)** with automatic restore, automatic dual-PID detection (`50C3` wireless / `50C2` wired), built-in hardware modes (`CMD 0x06`), a 0–127 LED matrix mapper, Linux `udev` rules helper, and local presets.

### Key Features

- **Persistent Onboard Per-Key Flash Memory (`CMD 0x0B` + `mode 0x13`)**: click **Save to Keyboard (Flash)** in the Web UI to write your custom 87-key RGB layout directly into the keyboard's internal flash (Slot 0). Your colors stay saved across power cycles, reboots, and even when plugging the keyboard into another computer — no background process required.
- **Interactive Color Strip Picker**: pick colors effortlessly via continuous click-and-drag **Hue** and **Lightness** bars synchronized with quick swatches, hex input, and the native color picker.
- **Live RAM Preview & Cross-Platform Auto-Start**: paint keys live with zero flash wear (`CMD 0x12`), or enable background auto-restore (`k87-rgb autostart enable`) on Windows, macOS, and Linux.

### Target Hardware & Supported OS

- **Model**: Ziyoulang K87 RGB Tri-Mode (87-key TKL, USB-C wired + 2.4 GHz wireless)
- **USB VID / PID**: `320F:50C3` (2.4 GHz dongle) and `320F:50C2` (USB-C wired) — auto-detected
- **Controller**: EVision / Sonix
- **OS**: Windows, macOS, Linux (Python 3.11+)

### Quick Start

#### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"

# Launch the local K87 RGB Studio graphical UI (http://127.0.0.1:8787)
k87-rgb ui --restore
```

#### macOS / Linux (bash / zsh)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Launch the local K87 RGB Studio graphical UI (http://127.0.0.1:8787)
k87-rgb ui --restore
```

### Platform-Specific Setup

#### macOS
- **Input Monitoring permission**: because the K87 vendor RGB collection (`0xFF1C:0x0092`) shares USB interface `IF=1` with standard Keyboard/Mouse collections, grant **Input Monitoring** (`System Settings -> Privacy & Security -> Input Monitoring`) to your terminal (or Python runner) and restart it.
- Non-exclusive HID opening (`hid_darwin_set_open_exclusive(0)`) is enabled automatically.
- Use `k87-rgb inspect --vendor-only --descriptors` to avoid permission errors on unrelated keyboard-only interfaces.

#### Linux
- **udev permissions (non-root access)**: install the bundled rules (`contrib/linux/99-k87-rgb.rules`) or use the built-in CLI helper:
  ```bash
  k87-rgb udev-rules --raw | sudo tee /etc/udev/rules.d/99-k87-rgb.rules >/dev/null
  sudo udevadm control --reload-rules && sudo udevadm trigger
  ```
  Then unplug and replug the keyboard (or 2.4 GHz dongle).
- **System libraries**: if PyPI has no prebuilt `hidapi` wheel for your distro/architecture, install `libhidapi-dev` and `libudev-dev` (Debian/Ubuntu) or `hidapi` (Arch/Fedora) before `pip install`.
- **Fallback endpoint**: if an older `libusb`/kernel reports `usage_page=0x0000`, `k87-rgb` automatically falls back to `IF=1`; you can also override manually via `--interface` or `--path`.

### Common Commands

```bash
# Enable background login auto-start (Windows Startup .vbs / macOS LaunchAgent / Linux systemd --user or XDG .desktop)
k87-rgb autostart enable
k87-rgb autostart status
k87-rgb autostart disable

# Read-only HID inspection (auto-detects 320F:50C3 and 320F:50C2)
k87-rgb inspect
k87-rgb inspect --vendor-only --descriptors

# Read-only EVision protocol handshake probe (no flash writes)
k87-rgb probe

# Live RAM-only RGB color test (zero flash wear)
k87-rgb set-color "#00A8FF"

# Light a single LED matrix index (0..127) with all others off
k87-rgb set-key 0 "#FF0000" --clear

# Exit RAM direct mode and restore onboard keyboard lighting
k87-rgb reset-direct
```

### Development & Tests

```bash
pytest
```

### License

Distributed under the [MIT License](LICENSE).

---

If you find this project useful, feel free to support its development on [Ko-fi](https://ko-fi.com/gaskb) ☕

---

# Italiano

## k87-rgb

Software open-source cross-platform (**Windows, macOS, Linux**) dedicato all'ispezione e configurazione dell'illuminazione RGB dei tasti della tastiera meccanica **Ziyoulang K87 RGB Tri-Mode** (equivalente a Mambasnake x Ziyoulang K87 / Free Wolf K87 RGB), basata su controller USB EVision / Sonix (`VID 0x320F`, `PID 0x50C3` wireless 2.4 GHz e `PID 0x50C2` cablata USB-C).

> [!NOTE]
> Attualmente alla versione `v0.14.0`: include una **UI grafica locale in stile gaskb-style Material 3 (`k87-rgb ui`)** con editor visuale TKL 87 tasti verificato su hardware, **selettore colore a striscia continua Tonalità + Tono**, **salvataggio per-key permanente nella flash della tastiera (`CMD 0x0B` + `mode 0x13`)** che resta memorizzato anche senza software in background, streaming RAM continuo a 250 ms, **avvio automatico cross-platform (`k87-rgb autostart enable`)**, auto-rilevamento dual-PID (`50C3` wireless / `50C2` cablata), modalità hardware integrate (`CMD 0x06`), calibratore matrice LED 0–127, helper regole `udev` per Linux e preset locali.

### Funzionalità Principali

- **Salvataggio Per-Key Permanente in Flash (`CMD 0x0B` + `mode 0x13`)**: clicca **Salva su Tastiera (Flash)** nella Web UI per scrivere il tuo schema RGB a 87 tasti direttamente nella memoria interna della tastiera (Slot 0). I colori restano memorizzati anche spegnendo il PC o spostando la tastiera su un altro computer, senza alcun software in esecuzione.
- **Selettore Colore a Striscia Continua**: scegli i colori al volo con click e trascinamento sulle barre **Tonalità** e **Tono**, sincronizzate con swatch rapidi, campo hex e color picker nativo.
- **Anteprima Live in RAM & Avvio Automatico Cross-Platform**: dipingi i tasti in tempo reale a zero usura flash (`CMD 0x12`), oppure abilita il ripristino automatico al login (`k87-rgb autostart enable`) su Windows, macOS e Linux.

### Hardware Supportato & Sistemi Operativi

- **Modello**: Ziyoulang K87 RGB Tri-Mode (87 tasti TKL, cablata USB-C + wireless 2.4 GHz)
- **USB VID / PID**: `320F:50C3` (dongle 2.4 GHz) e `320F:50C2` (cablata USB-C) — rilevati automaticamente
- **Controller**: EVision / Sonix
- **Sistemi Operativi**: Windows, macOS, Linux (Python 3.11+)

### Avvio Rapido

#### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"

# Avvia l'interfaccia grafica locale K87 RGB Studio (http://127.0.0.1:8787)
k87-rgb ui --restore
```

#### macOS / Linux (bash / zsh)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Avvia l'interfaccia grafica locale K87 RGB Studio (http://127.0.0.1:8787)
k87-rgb ui --restore
```

### Note per Piattaforma

#### macOS
- **Permesso Monitoraggio input**: poiché il canale vendor RGB (`0xFF1C:0x0092`) condivide l'interfaccia USB `IF=1` con le collezioni Keyboard/Mouse standard, abilita **Monitoraggio input** (`Impostazioni di Sistema -> Privacy e sicurezza -> Monitoraggio input`) per il terminale (o l'app che esegue Python) e riavvialo.
- L'apertura HID non esclusiva (`hid_darwin_set_open_exclusive(0)`) è gestita automaticamente.
- Usa `k87-rgb inspect --vendor-only --descriptors` per evitare errori di accesso sulle interfacce tastiera standard.

#### Linux
- **Permessi `udev` (senza root)**: installa il file `contrib/linux/99-k87-rgb.rules` oppure usa l'helper integrato:
  ```bash
  k87-rgb udev-rules --raw | sudo tee /etc/udev/rules.d/99-k87-rgb.rules >/dev/null
  sudo udevadm control --reload-rules && sudo udevadm trigger
  ```
  Poi scollega e ricollega la tastiera (o il dongle 2.4 GHz).
- **Librerie di sistema**: se PyPI non fornisce un wheel precompilato di `hidapi` per la tua distro/architettura, installa `libhidapi-dev` e `libudev-dev` (Debian/Ubuntu) oppure `hidapi` (Arch/Fedora) prima di `pip install`.
- **Fallback endpoint**: su configurazioni `libusb`/kernel datate dove `usage_page=0x0000`, `k87-rgb` usa automaticamente il fallback su `IF=1`; è comunque possibile forzare `--interface` o `--path`.

### Comandi Principali

```bash
# Abilita l'avvio automatico al login (Windows Startup .vbs / macOS LaunchAgent / Linux systemd --user o XDG .desktop)
k87-rgb autostart enable
k87-rgb autostart status
k87-rgb autostart disable

# Ispezione HID in sola lettura (rileva automaticamente 320F:50C3 e 320F:50C2)
k87-rgb inspect
k87-rgb inspect --vendor-only --descriptors

# Handshake EVision in sola lettura (nessuna scrittura su flash)
k87-rgb probe

# Test colore RGB live in RAM (zero usura flash)
k87-rgb set-color "#00A8FF"

# Accendi un singolo indice LED (0..127) spegnendo gli altri
k87-rgb set-key 0 "#FF0000" --clear

# Esci dalla modalità RAM diretta e ripristina l'illuminazione hardware
k87-rgb reset-direct
```

### Sviluppo e Test

```bash
pytest
```

### Licenza

Distribuito con [Licenza MIT](LICENSE).

---

Se trovi utile questo progetto, sentiti libero di offrirmi un caffè su [Ko-fi](https://ko-fi.com/gaskb) ☕
