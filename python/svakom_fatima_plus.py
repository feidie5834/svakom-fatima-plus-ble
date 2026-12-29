"""
SVAKOM Fatima Plus (SL278K) — Async Python BLE SDK (via bleak)

Verified 7-byte BLE GATT protocol over Service 0xFFE0 / TX 0xFFE1 / RX 0xFFE2:
  - Thrusting (0x08): [0x55, 0x08, 0x00, 0x00, speed(0..5), 0x00, 0x00]
  - Vibration (0x03): [0x55, 0x03, 0x00, 0x00, mode(0/1), speed(0..10), 0x00]
  - Suction   (0x09): [0x55, 0x09, 0x00, 0x00, mode(0/1), speed(0..10), 0x00]
  - Heat/Aux  (0x07): [0x55, 0x07, 0x00, 0x00, state(0/1), 0x00, 0x00]
"""

import asyncio
from typing import Optional, Callable
from bleak import BleakScanner, BleakClient

FFE1_TX = "0000ffe1-0000-1000-8000-00805f9b34fb"
FFE2_RX = "0000ffe2-0000-1000-8000-00805f9b34fb"


def build_thrust_frame(percent: int) -> bytes:
    """Thrusting channel (0x08): maps 0-100% -> 0..5."""
    pct = max(0, min(100, int(round(percent))))
    speed = 0 if pct == 0 else max(1, min(5, round(pct / 20)))
    return bytes([0x55, 0x08, 0x00, 0x00, speed, 0x00, 0x00])


def build_vibration_frame(percent: int, mode: int = 1) -> bytes:
    """Vibration channel (0x03): maps 0-100% -> 0..10."""
    pct = max(0, min(100, int(round(percent))))
    speed = 0 if pct == 0 else max(1, min(10, round(pct / 10)))
    m = mode if speed > 0 else 0
    return bytes([0x55, 0x03, 0x00, 0x00, m, speed, 0x00])


def build_suction_frame(percent: int, mode: int = 1) -> bytes:
    """Suction channel (0x09): maps 0-100% -> 0..10."""
    pct = max(0, min(100, int(round(percent))))
    speed = 0 if pct == 0 else max(1, min(10, round(pct / 10)))
    m = mode if speed > 0 else 0
    return bytes([0x55, 0x09, 0x00, 0x00, m, speed, 0x00])


def build_heat_frame(enabled: bool) -> bytes:
    """Heat / Aux channel (0x07): 0x00=off, 0x01=on."""
    return bytes([0x55, 0x07, 0x00, 0x00, 1 if enabled else 0, 0x00, 0x00])


class SvakomFatimaPlus:
    def __init__(self, address: Optional[str] = None, on_notify: Optional[Callable[[bytes], None]] = None):
        self.address = address
        self.on_notify = on_notify
        self.client: Optional[BleakClient] = None

    async def __aenter__(self) -> "SvakomFatimaPlus":
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc, tb):
        await self.disconnect()

    async def connect(self, scan_timeout: float = 8.0):
        if not self.address:
            devices = await BleakScanner.discover(timeout=scan_timeout)
            match = next((d for d in devices if (d.name or "").upper().startswith("SL278")), None)
            if not match:
                raise RuntimeError("SVAKOM Fatima Plus (SL278K) not found. Ensure it is powered on and disconnected from other apps.")
            self.address = match.address

        self.client = BleakClient(self.address, timeout=12.0)
        await self.client.connect()

        def _handle_rx(_, data: bytearray):
            if bytes(data) == b"\x55\xaa":
                return  # ignore periodic heartbeat
            if self.on_notify:
                self.on_notify(bytes(data))

        try:
            await self.client.start_notify(FFE2_RX, _handle_rx)
        except Exception:
            pass

    async def disconnect(self):
        if self.client and self.client.is_connected:
            try:
                await self.stop_all()
            except Exception:
                pass
            await self.client.disconnect()

    async def _send(self, frame: bytes):
        if not self.client or not self.client.is_connected:
            raise RuntimeError("Not connected to SL278K")
        await self.client.write_gatt_char(FFE1_TX, frame, response=False)

    async def set_thrust(self, percent: int):
        await self._send(build_thrust_frame(percent))

    async def set_vibration(self, percent: int, mode: int = 1):
        await self._send(build_vibration_frame(percent, mode=mode))

    async def set_suction(self, percent: int, mode: int = 1):
        await self._send(build_suction_frame(percent, mode=mode))

    async def set_heat(self, enabled: bool):
        await self._send(build_heat_frame(enabled))

    async def stop_all(self):
        for frame in (
            build_thrust_frame(0),
            build_vibration_frame(0),
            build_suction_frame(0),
            build_heat_frame(False),
        ):
            await self._send(frame)
            await asyncio.sleep(0.05)


async def _demo():
    print("Scanning for SVAKOM Fatima Plus (SL278K)...")
    async with SvakomFatimaPlus(on_notify=lambda b: print("  << RX:", b.hex(" "))) as toy:
        print(f"Connected to {toy.address}!")
        print("Testing Vibration 30% for 2s...")
        await toy.set_vibration(30)
        await asyncio.sleep(2)
        await toy.set_vibration(0)

        print("Testing Thrust 40% for 2s...")
        await toy.set_thrust(40)
        await asyncio.sleep(2)
        await toy.set_thrust(0)

        print("Testing Suction 30% for 2s...")
        await toy.set_suction(30)
        await asyncio.sleep(2)
        await toy.stop_all()
        print("Done — all motors stopped.")


if __name__ == "__main__":
    asyncio.run(_demo())
