"""Local DualSense to Switch controller bridge. Runs as the Linux login user."""
import asyncio
from collections import deque
from contextlib import suppress
from datetime import datetime
import errno
import json
import os
from pathlib import Path
import re
import socket
import time

from inputs import Receiver

CONTROL_DIR = Path.home() / ".local/share/controller-link/run"
CONTROL_SOCKET = CONTROL_DIR / "control.sock"
ADAPTER_CONFIG = Path("/etc/controller-link/adapter")
LAUNCH = Path("/run/controller-link-start.sock")
PRO = Path(f"/run/pcble2gamepad/{os.getuid()}/pro.sock")
SAVED = Path.home() / ".local/state/controller-link/console"
MAC = re.compile(r"(?:[\da-fA-F]{2}:){5}[\da-fA-F]{2}")
NEUTRAL = [2159, 1916, 2070, 2013]


async def pro(method, **fields):
    # Bound socket I/O even when the emulator stops answering.
    return await asyncio.wait_for(pro_request(method, fields), 2)


async def pro_request(method, fields):
    reader, writer = await asyncio.open_unix_connection(str(PRO), limit=262144)
    try:
        writer.write(json.dumps(dict(version=1, method=method, **fields)).encode() + b"\n")
        await writer.drain()
        reply = json.loads(await reader.readline())
        if not reply.get("ok"):
            raise ValueError(reply.get("error", "Controller request failed"))
        return reply["result"]
    finally:
        writer.close()


class Bridge:
    def __init__(self):
        self.receiver = Receiver()
        self.adapter = ADAPTER_CONFIG.read_text().strip() if ADAPTER_CONFIG.exists() else "hci0"
        self.session = None
        self.phase = "Idle"
        self.tx = 0
        self.rx = 0
        self.peer = ""
        self.saved = SAVED.read_text().strip() if SAVED.exists() else ""
        self.events = deque(maxlen=6)
        self.lock = asyncio.Lock()
        self.test_until = 0
        self.cancel = False
        self.verified = False
        self.last_input = ""
        self.note("Bridge ready")

    def note(self, message):
        self.events.appendleft([datetime.now().astimezone().strftime("%H:%M:%S"), message])

    def snapshot(self):
        radio = (Path("/sys/class/bluetooth") / self.adapter).exists()
        return dict(radio=radio, adapter=self.adapter, backend=LAUNCH.is_socket(), phase=self.phase,
                    active=self.session is not None, console_connected=self.phase == "Connected" and bool(self.peer),
                    peer=self.peer, saved=bool(self.saved),
                    tx=self.tx, rx=self.rx, confirmed=self.verified,
                    last_input=self.last_input, events=list(self.events), **self.receiver.status())

    async def action(self, action):
        async with self.lock:
            if action == "status":
                return self.snapshot()
            if action == "receiver":
                self.receiver.pair()
                self.note("DualSense pairing window opened")
            elif action in ("pair", "reconnect"):
                if self.session or not LAUNCH.is_socket():
                    raise ValueError("A session is active or the console backend is not installed.")
                if action == "reconnect" and not MAC.fullmatch(self.saved):
                    raise ValueError("Pair the Switch once before reconnecting.")
                command = "pair" if action == "pair" else f"reconnect {self.saved}"
                reader, writer = await asyncio.open_unix_connection(str(LAUNCH))
                writer.write((command + "\n").encode())
                await writer.drain()
                self.cancel = self.verified = False
                self.peer, self.tx, self.rx = "", 0, 0
                self.phase = "Reconnecting" if action == "reconnect" else "Starting"
                self.session = asyncio.create_task(self.run_session(reader, writer, action == "reconnect"))
                self.note("Starting console " + ("pairing" if action == "pair" else "reconnection"))
            elif action == "stop":
                if self.session and not self.cancel:
                    self.cancel = True
                    self.phase = "Stopping"
                    self.peer = ""
                    self.verified = False
                    self.note("Stopping session")
            elif action == "test" and self.phase == "Connected":
                self.test_until = time.monotonic() + 0.18
                self.verified = False
                self.note("Requested one A press")
            elif action == "confirm" and self.phase == "Connected" and self.test_until:
                self.verified = True
                self.note("Button press confirmed on Switch")
            else:
                raise ValueError("This action is unavailable in the current state.")
            return self.snapshot()

    async def run_session(self, reader, writer, reconnect=False):
        reason = "Session ended"
        last_line = ""
        deadline = time.monotonic() + 100
        async def logs():
            nonlocal last_line
            async for line in reader:
                decoded = line.decode(errors="replace").strip()
                if decoded and any(word in decoded.lower() for word in
                                   ("error", "failed", "already", "must", "connected bluetooth", "cannot", "missing")):
                    last_line = decoded[:180]
        output = asyncio.create_task(logs())
        self.test_until = 0
        saw_backend = False
        had_connection = False
        try:
            while not output.done():
                if self.cancel:
                    reason = "Session stopped"
                    break
                if self.phase != "Connected" and time.monotonic() > deadline:
                    reason = "Pairing timed out. Open Change Grip/Order and retry."
                    break
                if not PRO.is_socket():
                    if saw_backend:
                        reason = "Console service closed"
                        break
                else:
                    try:
                        if self.phase == "Connected":
                            buttons, sticks = self.receiver.frame()
                            if time.monotonic() < self.test_until:
                                buttons[0] |= 8
                            status = await pro("input", buttons=buttons, sticks=sticks)
                        else:
                            status = await pro("status")
                    except (FileNotFoundError, ConnectionRefusedError):
                        if saw_backend:
                            reason = "Console service disconnected"
                            break
                        await asyncio.sleep(.2)
                        continue
                    saw_backend = True
                    if status.get("simulated"):
                        raise ValueError("Simulator detected. A hardware backend is required.")
                    if self.cancel:
                        reason = "Session stopped"
                        break
                    phase = "Connected" if status["initialized"] and status["peer"] else (
                        "Negotiating" if status["peer"] else "Pairing")
                    if phase == "Pairing" and (had_connection or reconnect):
                        phase = "Reconnecting"
                    if phase == "Connected":
                        had_connection = True
                    if self.phase != phase:
                        self.note(phase)
                        if phase != "Connected":
                            self.verified = False
                            self.test_until = 0
                            deadline = time.monotonic() + 100
                        self.phase = phase
                    self.peer, self.tx, self.rx = status["peer"], status["tx"], status["rx"]
                    if phase == "Connected":
                        if MAC.fullmatch(self.peer) and self.saved != self.peer:
                            SAVED.parent.mkdir(parents=True, exist_ok=True)
                            SAVED.write_text(self.peer)
                            self.saved = self.peer
                await asyncio.sleep(.014 if self.phase == "Connected" else .20)
        except (OSError, ValueError, asyncio.TimeoutError) as exc:
            reason = str(exc) or "The console service stopped responding"
        finally:
            self.phase = "Stopping"
            self.peer = ""
            self.verified = False
            self.test_until = 0
            try:
                # A stop during startup may precede creation of the control socket.
                # If it never appears, the upstream five-second lease also expires.
                shutdown_deadline = time.monotonic() + 8
                while not output.done() and not saw_backend and not PRO.is_socket():
                    if time.monotonic() >= shutdown_deadline:
                        break
                    await asyncio.sleep(.10)
                if PRO.is_socket():
                    with suppress(OSError, ValueError, asyncio.TimeoutError):
                        await pro("stop")
                await asyncio.wait_for(output, max(.1, shutdown_deadline - time.monotonic()))
            except (OSError, ValueError, asyncio.TimeoutError):
                # A launcher may reset the log socket as its unit exits.
                pass
            finally:
                writer.close()
                self.phase = "Idle"
                self.session = None
                self.cancel = False
                self.tx = self.rx = 0
                self.note(reason if reason == "Session stopped" else last_line or reason)

    async def serve(self, reader, writer):
        try:
            request = json.loads(await asyncio.wait_for(reader.readline(), 3))
            state = await self.action(request["action"])
            reply = {"ok": True, "state": state}
        except (ValueError, KeyError, TypeError, TimeoutError, OSError) as exc:
            reply = {"ok": False, "error": str(exc) or "Request timed out"}
        try:
            writer.write(json.dumps(reply).encode() + b"\n")
            await writer.drain()
        finally:
            writer.close()

    async def poll_input(self):
        next_display = 0
        was_connected = None
        while True:
            self.receiver.update()
            # A remembered console can be used without opening the dashboard.
            connected = self.receiver.connected
            if connected and was_connected is False and self.saved and not self.session and LAUNCH.is_socket():
                try:
                    await self.action("reconnect")
                except (OSError, ValueError) as exc:
                    self.note(str(exc))
            if self.receiver.link:
                was_connected = connected
            if self.receiver.action:
                action, self.receiver.action = self.receiver.action, None
                if action == "link":
                    action = "reconnect" if self.saved else "pair"
                try:
                    await self.action(action)
                except (OSError, ValueError) as exc:
                    self.note(str(exc))
            if self.receiver.mode == "serial" and self.receiver.link and time.monotonic() >= next_display:
                next_display = time.monotonic() + 1
                status = self.phase if LAUNCH.is_socket() else "Install console service"
                with suppress(OSError):
                    os.write(self.receiver.fd, ("STATE " + status + "\n").encode())
            if self.receiver.activity:
                self.last_input = datetime.now().astimezone().strftime("%H:%M:%S")
            await asyncio.sleep(.016)


async def main():
    bridge = Bridge()
    os.umask(0o077)
    CONTROL_DIR.mkdir(parents=True, mode=0o700, exist_ok=True)
    if CONTROL_SOCKET.exists():
        with socket.socket(socket.AF_UNIX) as probe:
            if probe.connect_ex(str(CONTROL_SOCKET)) != errno.ECONNREFUSED:
                raise RuntimeError("The bridge socket is already in use.")
        CONTROL_SOCKET.unlink()
    server = await asyncio.start_unix_server(bridge.serve, path=CONTROL_SOCKET, limit=1024)
    async with server:
        await asyncio.gather(server.serve_forever(), bridge.poll_input())


if __name__ == "__main__":
    asyncio.run(main())
