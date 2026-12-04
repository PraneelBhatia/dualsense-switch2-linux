#include <Bluepad32.h>
#if defined(ARDUINO_M5Stack_Core_ESP32)
#include <M5GFX.h>
M5GFX display;
#endif
#include <Preferences.h>

Preferences settings;
ControllerPtr pad = nullptr;
uint8_t known[6] = {};
uint32_t pairUntil = 0;
String console = "Waiting for host";
String oldScreen, line;
#if defined(ARDUINO_M5Stack_Core_ESP32)
const uint8_t keys[] = {39, 38, 37};
bool held[3] = {};
uint32_t lastEdge[3] = {};
#endif

void beginPairing() {
    if (!pad) pairUntil = millis() + 60000;
}

void onConnect(ControllerPtr controller) {
    auto info = controller->getProperties();
    bool sonyPad = info.vendor_id == 0x054c &&
                   (info.product_id == 0x0ce6 || info.product_id == 0x0df2);
    bool remembered = memcmp(known, info.btaddr, sizeof(known)) == 0;
    if (pad || !controller->isGamepad() || !sonyPad || (!remembered && !pairUntil)) {
        controller->disconnect();
        return;
    }
    pad = controller;
    pairUntil = 0;
    if (!remembered) {
        memcpy(known, info.btaddr, sizeof(known));
        settings.putBytes("pad", known, sizeof(known));
    }
}

void onDisconnect(ControllerPtr controller) {
    if (controller == pad) pad = nullptr;
}

int stick(int value, int center) {
    value = constrain(value, -512, 512);
    if (abs(value) < 14) return center;
    return value < 0 ? center + value * center / 512 :
                       center + value * (4095 - center) / 512;
}

void sendReport() {
    int right = 0, middle = 0, left = 0;
    int axes[] = {2159, 1916, 2070, 2013};
    if (pad) {
        // Preserve physical face positions: circle -> A, cross -> B.
        right = pad->x() | (pad->y()<<1) | (pad->a()<<2) | (pad->b()<<3) |
                (pad->r1()<<6) | ((pad->r2() || pad->throttle()>100)<<7);
        middle = pad->miscSelect() | (pad->miscStart()<<1) | (pad->thumbR()<<2) |
                 (pad->thumbL()<<3) | (pad->miscSystem()<<4) | (pad->miscCapture()<<5);
        auto d = pad->dpad();
        left = !!(d & DPAD_DOWN) | (!!(d & DPAD_UP)<<1) | (!!(d & DPAD_RIGHT)<<2) |
               (!!(d & DPAD_LEFT)<<3) | (pad->l1()<<6) | ((pad->l2() || pad->brake()>100)<<7);
        axes[0] = stick(pad->axisX(), axes[0]);
        axes[1] = stick(-pad->axisY(), axes[1]);
        axes[2] = stick(pad->axisRX(), axes[2]);
        axes[3] = stick(-pad->axisRY(), axes[3]);
    }
    Serial.printf("M5PAD1 %d %d %d %d %d %d %d %d %d\n", pad != nullptr,
                  pairUntil != 0, right, middle, left, axes[0], axes[1], axes[2], axes[3]);
}

void drawStatus() {
#if defined(ARDUINO_M5Stack_Core_ESP32)
    String status = pad ? "Connected" : pairUntil ? "Hold Create + PS" : "Disconnected";
    String next = status + console;
    if (next == oldScreen) return;
    oldScreen = next;
    display.fillScreen(0x102126U);
    display.setTextColor(0xa6e7d0U);
    display.setTextSize(2);
    display.setCursor(14, 14); display.print("Controller Link");
    display.setTextColor(0xffffffU);
    display.setCursor(14, 62); display.print("DualSense");
    display.setCursor(14, 85); display.print(status);
    display.setCursor(14, 132); display.print("Switch 2");
    display.setCursor(14, 155); display.print(console);
    display.setTextSize(1);
    display.setCursor(16, 215); display.print("A: Pair pad     B: Link Switch     C: Stop");
#endif
}

void setup() {
    Serial.begin(115200);
#if defined(ARDUINO_M5Stack_Core_ESP32)
    for (auto key : keys) pinMode(key, INPUT);
    display.begin();
    if (display.width() < display.height()) display.setRotation(1);
#endif
    settings.begin("pad-receiver", false);
    if (settings.getBytesLength("pad") == sizeof(known)) settings.getBytes("pad", known, sizeof(known));
    BP32.setup(&onConnect, &onDisconnect);
    BP32.enableVirtualDevice(false);
    drawStatus();
}

void loop() {
    BP32.update();
    uint32_t now = millis();
    if (pairUntil && int32_t(now - pairUntil) >= 0) pairUntil = 0;
    while (Serial.available()) {
        char c = Serial.read();
        if (c == '\n') {
            line.trim();
            if (line == "PAIR") beginPairing();
            if (line.startsWith("STATE ")) console = line.substring(6, 32);
            line = "";
        } else if (line.length() < 64) line += c;
    }
#if defined(ARDUINO_M5Stack_Core_ESP32)
    for (int i=0; i<3; ++i) {
        bool down = digitalRead(keys[i]) == LOW;
        if (down && !held[i] && now-lastEdge[i] > 170) {
            lastEdge[i] = now;
            if (i==0) beginPairing();
            else if (i==2) Serial.println("M5ACTION stop");
        }
        if (i==1 && !down && held[i]) {
            Serial.println(now-lastEdge[i] >= 1000 ? "M5ACTION pair" : "M5ACTION link");
        }
        held[i] = down;
    }
#endif
    static uint32_t reported = 0;
    if (now-reported >= (pad ? 16 : 150)) {
        reported = now;
        sendReport();
        drawStatus();
    }
    delay(2);
}
