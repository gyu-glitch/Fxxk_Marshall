#!/usr/bin/env python3
"""Read / change the "Interaction Sounds" flags of a Marshall Stanmore II over BLE.

Protocol taken from the Marshall Bluetooth Android app (Tymphany "TAProtocol",
Standard mode, see ANALYSIS.md):

  service        0000fe8f-0000-1000-8000-00805f9b34fb
  characteristic 4446cf5f-12f2-4c1e-afe1-b15797535ba8  (AudioControl)

  read  -> [source, playback, volume, power_sound, media_sound(, anc_sound, button_sound)]
  write -> one byte command:
           0x10/0x11 power sound off/on        (the only toggle the app shows for Stanmore II)
           0x12/0x13 media-control sound off/on (hidden in the app for Stanmore II)
           0x14/0x15 ANC sound off/on           (headphone code, never sent to Stanmore II)
           0x16/0x17 config-button sound off/on (headphone code, never sent to Stanmore II)

Usage:
  pip install bleak
  python stanmore2_sounds.py scan
  python stanmore2_sounds.py status  <ADDRESS>
  python stanmore2_sounds.py set     <ADDRESS> power|media|anc|button on|off
  python stanmore2_sounds.py raw     <ADDRESS> <byte, e.g. 0x12>
"""

import argparse
import asyncio
import sys

from bleak import BleakClient, BleakScanner

SERVICE_UUID = "0000fe8f-0000-1000-8000-00805f9b34fb"
AUDIO_CONTROL_UUID = "4446cf5f-12f2-4c1e-afe1-b15797535ba8"

# (off, on) command bytes, from TAPlayControlService.K0 / g / T / a0
COMMANDS = {
    "power": (0x10, 0x11),
    "media": (0x12, 0x13),
    "anc": (0x14, 0x15),
    "button": (0x16, 0x17),
}

SOURCES = ["NotSource", "Aux", "USB", "Bluetooth", "RCA"]
PLAYBACK = ["Playing", "Pause", "Stop"]


def describe(data: bytes) -> str:
    if len(data) < 3:
        return f"unexpected length {len(data)}: {data.hex(' ')}"
    src = SOURCES[data[0]] if data[0] < len(SOURCES) else f"?{data[0]}"
    pb = PLAYBACK[data[1]] if data[1] < len(PLAYBACK) else f"?{data[1]}"
    lines = [f"raw          : {data.hex(' ')}",
             f"source       : {src}",
             f"playback     : {pb}",
             f"volume       : {data[2]}"]
    names = ["power sound", "media sound", "anc sound", "button sound"]
    for i, name in enumerate(names, start=3):
        if i < len(data):
            lines.append(f"{name:<13}: {'ON' if data[i] == 1 else 'OFF'} ({data[i]})")
    return "\n".join(lines)


async def scan() -> None:
    devices = await BleakScanner.discover(timeout=8.0, service_uuids=[SERVICE_UUID])
    if not devices:
        devices = await BleakScanner.discover(timeout=8.0)
    for d in devices:
        print(f"{d.address}  {d.name}")


async def read_status(client: BleakClient) -> bytes:
    return bytes(await client.read_gatt_char(AUDIO_CONTROL_UUID))


async def write_cmd(client: BleakClient, value: int) -> None:
    try:
        await client.write_gatt_char(AUDIO_CONTROL_UUID, bytes([value]), response=True)
    except Exception:
        await client.write_gatt_char(AUDIO_CONTROL_UUID, bytes([value]), response=False)


async def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("scan")
    s = sub.add_parser("status")
    s.add_argument("address")
    s = sub.add_parser("set")
    s.add_argument("address")
    s.add_argument("item", choices=COMMANDS)
    s.add_argument("state", choices=["on", "off"])
    s = sub.add_parser("raw")
    s.add_argument("address")
    s.add_argument("byte")
    args = p.parse_args()

    if args.cmd == "scan":
        await scan()
        return 0

    async with BleakClient(args.address) as client:
        print("before:\n" + describe(await read_status(client)))
        if args.cmd == "status":
            return 0
        if args.cmd == "set":
            value = COMMANDS[args.item][1 if args.state == "on" else 0]
        else:
            value = int(args.byte, 0)
        print(f"\nwriting 0x{value:02x}")
        await write_cmd(client, value)
        await asyncio.sleep(0.5)
        print("\nafter:\n" + describe(await read_status(client)))
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
