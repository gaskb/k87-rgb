[English](#english) | [Italiano](#italiano)

---

# English

## k87-rgb

Open-source Windows software to inspect and configure RGB key lighting on the **Ziyoulang K87 RGB Tri-Mode** mechanical keyboard (equivalent to Mambasnake x Ziyoulang K87 / Free Wolf K87 RGB), built around the EVision / Sonix USB controller (`VID 0x320F`, `PID 0x50C3`).

> [!NOTE]
> Currently in early development (`v0.1.0`): includes a **safe, read-only HID interface inspector** to enumerate all exposed HID endpoints, usage pages, usages, and interface numbers without sending any write or firmware-modifying commands.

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
> Attualmente nella fase iniziale di sviluppo (`v0.1.0`): include un **ispettore HID sicuro in sola lettura** per elencare tutti gli endpoint HID esposti, usage page, usage e numeri di interfaccia senza inviare alcun comando di scrittura o modifica firmware.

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
```

### Sviluppo e Test

```powershell
pytest
```

### Licenza

Distribuito con [Licenza MIT](LICENSE).

---

Se trovi utile questo progetto, sentiti libero di offrirmi un caffè su [Ko-fi](https://ko-fi.com/gaskb) ☕
