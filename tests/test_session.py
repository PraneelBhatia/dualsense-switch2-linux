"""Regression cases for a disappearing Switch and a launcher that exits mid-stop."""
import asyncio
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "host"))
import bridge


class SessionTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        for key in ("PRO", "LAUNCH", "SAVED"):
            setting = patch.object(bridge, key, root / key)
            setting.start()
            self.addCleanup(setting.stop)
        self.b = bridge.Bridge()
        self.log = asyncio.StreamReader()
        self.peer = "00:11:22:33:44:55"
        self.stopped = asyncio.Event()

    async def backend(self, reader, writer):
        request = json.loads(await reader.readline())
        if request["method"] == "stop":
            self.stopped.set()
            self.log.feed_eof()
        status = dict(initialized=bool(self.peer), peer=self.peer, tx=10, rx=2)
        writer.write(json.dumps({"ok": True, "result": status}).encode() + b"\n")
        await writer.drain()
        writer.close()

    async def start_backend(self):
        server = await asyncio.start_unix_server(self.backend, bridge.PRO)
        self.addCleanup(server.close)

    def start_session(self):
        class Writer:
            def close(self):
                pass
        self.b.phase = "Starting"
        task = asyncio.create_task(self.b.run_session(self.log, Writer()))
        self.b.session = task
        return task

    async def wait_phase(self, phase):
        async def wait():
            while self.b.phase != phase:
                await asyncio.sleep(.01)
        await asyncio.wait_for(wait(), 2)

    async def test_console_disconnect_can_be_stopped_while_pad_stays_connected(self):
        await self.start_backend()
        self.b.receiver.report(b"M5PAD1 1 0 0 0 0 2159 1916 2070 2013")
        task = self.start_session()
        await self.wait_phase("Connected")
        self.peer = ""
        await self.wait_phase("Reconnecting")
        state = self.b.snapshot()
        self.assertTrue(state["controller"])
        self.assertFalse(state["console_connected"])
        self.assertTrue(state["active"])
        await self.b.action("stop")
        await asyncio.wait_for(task, 2)
        self.assertTrue(self.stopped.is_set())
        self.assertFalse((await self.b.action("stop"))["active"])
        self.assertTrue(self.b.snapshot()["controller"])

    async def test_launcher_reset_always_clears_session(self):
        task = self.start_session()
        self.log.set_exception(ConnectionResetError("launcher exited"))
        await asyncio.wait_for(task, 2)
        self.assertEqual(self.b.phase, "Idle")
        self.assertIsNone(self.b.session)

    async def test_stop_before_socket_exists(self):
        task = self.start_session()
        await self.b.action("stop")
        await asyncio.sleep(.1)
        await self.start_backend()
        await asyncio.wait_for(task, 2)
        self.assertTrue(self.stopped.is_set())
        self.assertFalse(self.b.snapshot()["active"])


if __name__ == "__main__":
    unittest.main()
