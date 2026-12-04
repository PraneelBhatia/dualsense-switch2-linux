"""Read controller state from a serial receiver or a user-owned input process."""
import os
from pathlib import Path
import subprocess
import sys
import termios
import time
import tty

CENTERS = [2159, 1916, 2070, 2013]


class Receiver:
    def __init__(self):
        self.mode = os.environ.get("CONTROLLER_LINK_INPUT", "serial")
        self.name = {"serial": "Serial receiver", "local": "Local gamepad", "command": "External receiver"}.get(self.mode, "Unknown receiver")
        self.proc = None
        self.opened = 0
        self.fd = None
        self.buffer = b""
        self.last = self.retry = 0
        self.link = self.connected = self.activity = self.pairing = False
        self.present = False
        self.error = ""
        self.action = None
        self.buttons = [0, 0, 0]
        self.sticks = CENTERS[:]

    def status(self):
        return dict(receiver_name=self.name, receiver_can_pair=self.mode=="serial", receiver_present=self.present, receiver_ready=self.link,
                    controller=self.connected, receiver_pairing=self.pairing,
                    receiver_error=self.error, buttons=self.buttons[:], sticks=self.sticks[:])

    def frame(self):
        if self.connected:
            return self.buttons[:], self.sticks[:]
        return [0, 0, 0], CENTERS[:]

    def pair(self):
        if self.mode != "serial":
            raise ValueError("Connect the gamepad by USB or pair it in the input computer's Bluetooth settings.")
        if not self.link or self.fd is None:
            raise ValueError("Connect a serial receiver running compatible firmware first.")
        os.write(self.fd, b"PAIR\n")

    def connect(self):
        self.retry = time.monotonic() + 2
        if self.mode != "serial":
            if self.mode == "local":
                argv = [sys.executable, str(Path(__file__).with_name("pc_receiver.py"))]
            elif self.mode == "command":
                argv = [str(Path.home() / ".config/controller-link/input-command")]
            else:
                raise ValueError("CONTROLLER_LINK_INPUT must be serial, local or command")
            self.proc = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE)
            self.fd = self.proc.stdout.fileno()
            os.set_blocking(self.fd, False)
            self.opened = time.monotonic()
            self.present = True
            self.buffer = b""
            return
        configured = os.environ.get("CONTROLLER_LINK_PORT") or os.environ.get("M5GO_PORT")
        self.present = bool(configured and Path(configured).exists())
        if not configured or not Path(configured).exists():
            return
        self.fd = os.open(configured, os.O_RDWR | os.O_NONBLOCK | os.O_NOCTTY)
        tty.setraw(self.fd)
        settings = termios.tcgetattr(self.fd)
        settings[4] = settings[5] = termios.B115200
        termios.tcsetattr(self.fd, termios.TCSANOW, settings)
        self.error = ""
        self.buffer = b""

    def report(self, line):
        if self.mode == "serial" and self.link and line in (b"M5ACTION link", b"M5ACTION stop", b"M5ACTION pair"):
            self.action = line.split()[1].decode("ascii")
            return
        try:
            prefix, *words = line.decode("ascii").split()
            if prefix != "M5PAD1" or len(words) != 9:
                return
            connected, pairing, *values = map(int, words)
            if connected not in (0, 1) or pairing not in (0, 1):
                return
            if any(not 0 <= v <= 255 for v in values[:3]) or any(not 0 <= v <= 4095 for v in values[3:]):
                return
        except (ValueError, UnicodeError):
            return
        self.error = ""
        self.last = time.monotonic()
        self.connected, self.pairing, self.link = bool(connected), bool(pairing), True
        self.activity |= bool(connected and (values[:3] != self.buttons or any(
            abs(a-b) > 40 for a,b in zip(values[3:], self.sticks))))
        self.buttons, self.sticks = values[:3], values[3:]

    def update(self):
        self.activity = False
        now = time.monotonic()
        try:
            if self.fd is None and now >= self.retry:
                self.connect()
            if self.fd is not None:
                if self.proc and now - max(self.opened, self.last) > (3 if self.last else 15):
                    raise OSError("Input process stopped sending reports; retrying.")
                data = os.read(self.fd, 8192)
                if not data:
                    raise OSError("Receiver stream closed; retrying.")
                self.buffer += data
                lines = self.buffer.split(b"\n")
                self.buffer = lines.pop()[-256:]
                for line in lines:
                    self.report(line.strip())
        except BlockingIOError:
            pass
        except (ValueError, OSError) as exc:
            self.error = str(exc)
            if self.proc:
                self.proc.stdout.close()
                self.proc.kill()
                self.proc.wait()
                self.proc = None
            elif self.fd is not None:
                os.close(self.fd)
            self.fd = None
            self.present = False
            self.retry = now + 2
            self.last = 0
        if now - self.last > .6:
            self.connected = self.link = self.pairing = False
            self.buttons, self.sticks = [0, 0, 0], CENTERS[:]
