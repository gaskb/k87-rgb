[English](#english) | [Italiano](#italiano)

---

# English

## k87-rgb

Open-source Windows software to inspect and configure RGB key lighting on the **Ziyoulang K87 RGB Tri-Mode** mechanical keyboard (equivalent to Mambasnake x Ziyoulang K87 / Free Wolf K87 RGB), built around the EVision / Sonix USB controller (`VID 0x320F`, `PID 0x50C3`).

> [!NOTE]
> Currently at `v0.8.0`: includes a local **gaskb-style Material 3 Web GUI (`k87-rgb ui`)** with a hardware-verified 87-key TKL per-key RGB editor, automatic 250 ms RAM streaming, **Windows Startup auto-start (`k87-rgb autostart enable`)** with automatic restore of the last per-key layout, built-in hardware modes (`CMD 0x06`), a 0–127 LED matrix mapper, and local presets.

### Target Hardware

- **Model**: Ziyoulang K87 RGB Tri-Mode (87-key TKL, USB-C wired + wireless)
- **USB VID / PID**: `320F:50C3`
- **Controller**: EVision / Sonix
- **OS**: Windows (PowerShell / Python 3.11+)

### Quick Start

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"

# Launch the local K87 RGB Studio graphical UI (http://127.0.0.1:8787)
k87-rgb ui --restore

# Enable silent Windows Startup auto-start (restores your last per-key colors automatically)
k87-rgb autostart enable
k87-rgb autostart status
k87-rgb autostart disable

# Read-only HID inspection of VID 320F / PID 50C3
k87-rgb inspect

# Read-only HID Report Descriptor inspection on vendor-defined channel(s)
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

```powershell
pytest
```

### License

Distributed under the [MIT License](LICENSE).

---

If you find this project useful, feel free to support its development on [Ko-fi](https://ko-fi.com/gaskb) ☕

---

# Italiano

## k87-rgb

Software open-source per PC Windows dedicato all'ispezione e configurazione dell'illuminazione RGB dei tasti della tastiera meccanica **Ziyoulang K87 RGB Tri-Mode** (equivalente a Mambasnake x Ziyoulang K87 / Free Wolf K87 RGB), basata su controller USB EVision / Sonix (`VID 0x320F`, `PID 0x50C3`).

> [!NOTE]
> Attualmente alla versione `v0.8.0`: include una **UI grafica locale in stile gaskb-style Material 3 (`k87-rgb ui`)** con editor visuale TKL 87 tasti verificato su hardware, streaming RAM continuo a 250 ms, **avvio automatico silenzioso con Windows (`k87-rgb autostart enable`)** con ripristino automatico dell'ultimo schema per-key, modalità hardware integrate (`CMD 0x06`), calibratore matrice LED 0–127 e preset locali.

### Hardware Supportato

- **Modello**: Ziyoulang K87 RGB Tri-Mode (87 tasti TKL, cablata USB-C + wireless)
- **USB VID / PID**: `320F:50C3`
- **Controller**: EVision / Sonix
- **Sistema Operativo**: Windows (PowerShell / Python 3.11+)

### Avvio Rapido

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"

# Avvia l'interfaccia grafica locale K87 RGB Studio (http://127.0.0.1:8787)
k87-rgb ui --restore

# Abilita l'avvio automatico silenzioso con Windows (ripristina i tuoi colori per-key)
k87-rgb autostart enable
k87-rgb autostart status
k87-rgb autostart disable

# Ispezione HID in sola lettura di VID 320F / PID 50C3
k87-rgb inspect

# Ispezione Report Descriptor in sola lettura sui canali vendor-defined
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

```powershell
pytest
```

### Licenza

Distribuito con [Licenza MIT](LICENSE).

---

Se trovi utile questo progetto, sentiti libero di offrirmi un caffè su [Ko-fi](https://ko-fi.com/gaskb) ☕
