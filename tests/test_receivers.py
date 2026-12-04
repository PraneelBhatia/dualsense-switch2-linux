import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "host"))
from inputs import CENTERS, Receiver
from pc_receiver import frame


class InputCommandTest(unittest.TestCase):
    def test_external_source_drops_held_buttons_on_eof(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(Path, "home", return_value=Path(directory)), patch.dict(os.environ, CONTROLLER_LINK_INPUT="command"):
            command = Path(directory) / ".config/controller-link/input-command"
            command.parent.mkdir(parents=True)
            command.write_text("#!/bin/sh\necho 'M5PAD1 1 0 8 0 0 2159 1916 2070 2013'\nexec sleep 0.4\n")
            command.chmod(0o700)
            r = Receiver()
            try:
                for _ in range(50):
                    r.update()
                    if r.connected: break
                    time.sleep(.01)
                self.assertEqual(r.frame(), ([8, 0, 0], CENTERS))
                with self.assertRaisesRegex(ValueError, "Bluetooth settings"):
                    r.pair()
                for _ in range(75):
                    r.update()
                    if not r.link: break
                    time.sleep(.01)
                self.assertFalse(r.connected)
                self.assertEqual(r.frame(), ([0, 0, 0], CENTERS))
            finally:
                if r.proc:
                    r.proc.kill()
                    r.proc.wait()
                    r.proc.stdout.close()


class SDLVirtualPadTest(unittest.TestCase):
    def test_virtual_pad_buttons_and_axes(self):
        try:
            import sdl2 as sdl
        except ImportError:
            self.skipTest("PySDL2 and SDL2 required for the virtual controller test")
        if not hasattr(sdl, "SDL_JoystickAttachVirtual"):
            self.skipTest("SDL virtual joystick bindings require a recent PySDL2")
        self.assertEqual(sdl.SDL_Init(sdl.SDL_INIT_GAMECONTROLLER), 0)
        self.addCleanup(sdl.SDL_Quit)
        index = sdl.SDL_JoystickAttachVirtual(sdl.SDL_JOYSTICK_TYPE_GAMECONTROLLER, 6, 21, 0)
        self.assertGreaterEqual(index, 0, sdl.SDL_GetError())
        self.addCleanup(sdl.SDL_JoystickDetachVirtual, index)
        pad = sdl.SDL_GameControllerOpen(index)
        self.assertTrue(pad, sdl.SDL_GetError())
        self.addCleanup(sdl.SDL_GameControllerClose, pad)
        joy = sdl.SDL_GameControllerGetJoystick(pad)
        self.assertEqual(sdl.SDL_JoystickSetVirtualButton(joy, sdl.SDL_CONTROLLER_BUTTON_B, 1), 0)
        self.assertEqual(sdl.SDL_JoystickSetVirtualAxis(joy, sdl.SDL_CONTROLLER_AXIS_LEFTX, 32767), 0)
        sdl.SDL_GameControllerUpdate()
        values = frame(sdl, pad)
        self.assertEqual(values[0], 1)
        self.assertEqual(values[2] & 8, 8)
        self.assertEqual(values[5], 4095)
        self.assertEqual(frame(sdl, None), (0, 0, 0, 0, 0, *CENTERS))
