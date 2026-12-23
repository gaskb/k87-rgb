[English](#english) | [Italiano](#italiano)

---

# English

## k87-rgb

Open-source Windows software to inspect and configure RGB key lighting on the **Ziyoulang K87 RGB Tri-Mode** mechanical keyboard (equivalent to Mambasnake x Ziyoulang K87 / Free Wolf K87 RGB), built around the EVision / Sonix USB controller (`VID 0x320F`, `PID 0x50C3`).

> [!NOTE]
> Currently in development (`v0.4.0`): supports read-only HID & Report Descriptor inspection, EVision V2 protocol probing, and **live RGB control** (RAM-direct per-key / full-board colors and persistent hardware Static mode).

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
> Attualmente in sviluppo (`v0.4.0`): supporta ispezione HID & Report Descriptor in sola lettura, probe del protocollo EVision V2 e **controllo RGB live** (colori per-key / tastiera intera in RAM e modalità Static persistente).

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
