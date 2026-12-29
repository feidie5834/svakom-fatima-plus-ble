# SVAKOM Fatima Plus (`SL278K`) — Open-Source BLE Protocol & SDK

Reverse-engineered **Bluetooth Low Energy (BLE)** 7-byte control protocol, Python SDK (`bleak`), and standalone Web Bluetooth controller for the **SVAKOM Fatima Plus** (*Fenxin Plus*, BLE advertising name: `SL278K`).

> **Why this repo exists:** Unlike older 6-byte SVAKOM devices (`55 03 ...`), the `SL278K` firmware requires **7-byte command frames** and returns `55 ff 04 00 00 00 00` when sent legacy 6-byte frames or misaligned parameter bytes. This repository documents the verified 7-byte protocol for all channels so developers and communities (e.g. Buttplug.io / Intiface) can integrate it cleanly.

---

## 1. BLE GATT Profile

| Field | Value |
| :--- | :--- |
| **Advertised Name** | `SL278K` |
| **Advertised Service UUID** | `0xE0FF` |
| **Primary Control Service** | `0000ffe0-0000-1000-8000-00805f9b34fb` (`0xFFE0`) |
| **TX (Write Without Response)** | `0000ffe1-0000-1000-8000-00805f9b34fb` (`0xFFE1`) |
| **RX (Notify / Read)** | `0000ffe2-0000-1000-8000-00805f9b34fb` (`0xFFE2`) |
| **Secondary Service (unused for motor control)** | `0xAE00` (`0xAE01` / `0xAE02`) |

> **Important:** Make sure your client writes to **`0xFFE1`** (do not let `0xAE01` overwrite the TX characteristic during GATT discovery).

---

## 2. Verified 7-Byte Command Protocol

All motor/control commands written to `0xFFE1` are **7 bytes**:

```text
[ 0x55, CMD, 0x00, 0x00, PARAM_A, PARAM_B, 0x00 ]
```

### Channel Reference

| Feature | `CMD` | Frame Format (7 bytes hex) | Range | Stop Command |
| :--- | :---: | :--- | :--- | :--- |
| **Thrusting (伸缩)** | `0x08` | `55 08 00 00 [SPEED] 00 00` | `SPEED`: `0x00`–`0x05` (0–5) | `55 08 00 00 00 00 00` |
| **Vibration (震动)** | `0x03` | `55 03 00 00 [MODE] [SPEED] 00` | `MODE`: `0x01` (steady)<br>`SPEED`: `0x00`–`0x0A` (0–10) | `55 03 00 00 00 00 00` |
| **Suction (吮吸)** | `0x09` | `55 09 00 00 [MODE] [SPEED] 00` | `MODE`: `0x01` (steady)<br>`SPEED`: `0x00`–`0x0A` (0–10) | `55 09 00 00 00 00 00` |
| **Heat / Aux (加热/辅助)** | `0x07` | `55 07 00 00 [STATE] 00 00` | `STATE`: `0x00` (off) / `0x01` (on) | `55 07 00 00 00 00 00` |

### Responses on `0xFFE2` (Notify)

- **Heartbeat**: `55 aa` (periodic keep-alive)
- **Accepted ACK**: Device echoes the exact 7-byte command back (e.g., `55 03 00 00 01 05 00`)
- **Rejected / Invalid Length or Format**: `55 ff 04 00 00 00 00`
  - Commonly triggered if you send a legacy 6-byte frame, or put non-zero `PARAM_B` on `0x08` (Thrusting).

---

## 3. Quick Start

### Option A: Web Bluetooth Demo (`web/index.html`)
Host `web/index.html` on **GitHub Pages** (HTTPS) or `localhost`, open in **Chrome / Edge** (Android/Desktop) or **Bluefy** (iOS), close the official SVAKOM app so the BLE peripheral is free, and click **Connect `SL278K`**.

### Option B: Python SDK (`python/svakom_fatima_plus.py`)
```bash
pip install bleak
python python/svakom_fatima_plus.py
```

```python
import asyncio
from python.svakom_fatima_plus import SvakomFatimaPlus

async def main():
    async with SvakomFatimaPlus() as toy:
        await toy.set_vibration(30)   # 0-100%
        await toy.set_thrust(40)      # 0-100%
        await toy.set_suction(20)     # 0-100%
        await asyncio.sleep(3)
        await toy.stop_all()

asyncio.run(main())
```

---

## 4. 中文说明

本项目开源了 **斯沃康 Fatima Plus（粉心 Plus，蓝牙广播名 `SL278K`）** 的实测 **7 字节 BLE 蓝牙控制协议**、Python 控制库以及零依赖的纯前端 Web Bluetooth 控制页面：

- **三通道独立控制**：伸缩（`0x08`，0～5 档）、震动（`0x03`，0～10 档）、吮吸（`0x09`，0～10 档）+ 辅助开关（`0x07`）。
- **常见坑说明**：老款斯沃康是 6 字节指令，给 `SL278K` 发 6 字节会返回错误码 `55 ff 04 00 00 00 00`；必须使用 **7 字节**且严格写入 **`0xFFE1`** 特征值。
- 将本仓库开启 **GitHub Pages**（指向 `web/`）后，即可在安卓 Chrome/Edge 或 iPhone Bluefy 上直接通过 HTTPS 网页连蓝牙控制。

---

## License

MIT License — for educational, personal automation, and open-source interoperability research.
