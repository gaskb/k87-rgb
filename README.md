[English](#english) | [Italiano](#italiano)

---

# English

## k87-rgb

Open-source Windows software to inspect and configure RGB key lighting on the **Ziyoulang K87 RGB Tri-Mode** mechanical keyboard (equivalent to Mambasnake x Ziyoulang K87 / Free Wolf K87 RGB), built around the EVision / Sonix USB controller (`VID 0x320F`, `PID 0x50C3`).

> [!NOTE]
> Currently in early development (`v0.3.0`): includes a **safe, read-only HID interface & Report Descriptor inspector** plus a **read-only EVision protocol probe** (`CMD 0x03` / `CMD 0x05`) with zero flash writes.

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
> Attualmente nella fase iniziale di sviluppo (`v0.3.0`): include un **ispettore HID & Report Descriptor sicuro in sola lettura** e un **probe del protocollo EVision in sola lettura** (`CMD 0x03` / `CMD 0x05`) senza alcuna scrittura sulla flash.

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
```

### Sviluppo e Test

```powershell
pytest
```

### Licenza

Distribuito con [Licenza MIT](LICENSE).

---

Se trovi utile questo progetto, sentiti libero di offrirmi un caffè su [Ko-fi](https://ko-fi.com/gaskb) ☕
