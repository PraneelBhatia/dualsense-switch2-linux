#!/usr/bin/env python3
"""Stream an SDL2 gamepad to Controller Link. Diagnostics go to stderr."""
import signal
import sys
import time

CENTERS = (2159, 1916, 2070, 2013)


def stick(value, center):
    if abs(value) < 900:
        return center
    value = min(32767, max(-32768, value))
    if value < 0:
        return center + value * center // 32768
    return center + value * (4095 - center) // 32767


def frame(sdl, pad):
    if not pad:
        return (0, 0, 0, 0, 0, *CENTERS)

    def pressed(name):
        return int(sdl.SDL_GameControllerGetButton(pad, getattr(sdl, "SDL_CONTROLLER_BUTTON_" + name)))

    def axis(name):
        return sdl.SDL_GameControllerGetAxis(pad, getattr(sdl, "SDL_CONTROLLER_AXIS_" + name))

    right = (pressed("X") | pressed("Y") << 1 | pressed("A") << 2 | pressed("B") << 3 |
             pressed("RIGHTSHOULDER") << 6 | (axis("TRIGGERRIGHT") > 3200) << 7)
    middle = (pressed("BACK") | pressed("START") << 1 | pressed("RIGHTSTICK") << 2 |
              pressed("LEFTSTICK") << 3 | pressed("GUIDE") << 4)
    if hasattr(sdl, "SDL_CONTROLLER_BUTTON_TOUCHPAD"):
        middle |= pressed("TOUCHPAD") << 5
    left = (pressed("DPAD_DOWN") | pressed("DPAD_UP") << 1 | pressed("DPAD_RIGHT") << 2 |
            pressed("DPAD_LEFT") << 3 | pressed("LEFTSHOULDER") << 6 |
            (axis("TRIGGERLEFT") > 3200) << 7)
    axes = (axis("LEFTX"), -axis("LEFTY"), axis("RIGHTX"), -axis("RIGHTY"))
    return (1, 0, right, middle, left, *(stick(v, c) for v, c in zip(axes, CENTERS)))


def main():
    try:
        import sdl2 as sdl
    except ImportError as exc:
        sys.exit(f"Install PySDL2 and the SDL2 runtime on the input computer: {exc}")
    sdl.SDL_SetHint(b"SDL_NO_SIGNAL_HANDLERS", b"1")
    if sdl.SDL_Init(sdl.SDL_INIT_GAMECONTROLLER) < 0:
        sys.exit(sdl.SDL_GetError().decode(errors="replace"))
    pad = None
    try:
        while True:
            sdl.SDL_PumpEvents()
            sdl.SDL_FlushEvents(sdl.SDL_FIRSTEVENT, sdl.SDL_LASTEVENT)
            if pad and not sdl.SDL_GameControllerGetAttached(pad):
                sdl.SDL_GameControllerClose(pad)
                pad = None
            if not pad:
                for index in range(sdl.SDL_NumJoysticks()):
                    if sdl.SDL_IsGameController(index):
                        pad = sdl.SDL_GameControllerOpen(index)
                        if pad:
                            break
            print("M5PAD1", *frame(sdl, pad), flush=True)
            time.sleep(.016 if pad else .15)
    finally:
        if pad:
            sdl.SDL_GameControllerClose(pad)
        sdl.SDL_Quit()


if __name__ == "__main__":
    if hasattr(signal, "SIGPIPE"):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    main()
