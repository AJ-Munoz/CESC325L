"""BLE 1 — online module (no Word document). Built from BLE_Starter and BLE_Tutorial_Sketches.
Run: python3 -I src/ble1.py  ->  build/base/ble1.json   (then src/assemble.py)

Markers in code:  [[gap:id|label]] fill-in (checked in extras.py)   [[ask:id|question]] comment question
"""
import json, pathlib

def code(s):
    return s.strip("\n").split("\n")

DL = "files/BLE_Starter.zip"
DT = "files/BLE_Tutorial_Sketches.zip"

ble = {
 "id": "ble1", "kind": "module",
 "course": "CESC 325L — Fundamentals of Applied Microcontrollers Lab",
 "title": "BLE 1: Bluetooth Low Energy",
 "subtitle": "From one radio to a tilt-controlled rover",
 "libraries": "ArduinoBLE, Arduino_LSM6DSOX (Tools → Manage Libraries). Phone app: nRF Connect (Nordic) or LightBlue (Punch Through), both free.",
 "libraries_label": "You need",
 "note": "Online module: no TA sign-offs. Try each fill-in first; Hint and Show answer are there when you need them. Print the summary at the end.",
 "sections": [
  {"id": "start", "title": "Before you start", "blocks": [
   {"t": "p", "text": "Do the steps in order: each one adds one idea and takes 5–10 minutes. Everything runs on the Arduino Nano RP2040 Connect on your CESC 325 board."},
   {"t": "links", "items": [
     {"href": DL, "label": "Starter sketches (01–06)", "note": "BLE_Starter.zip"},
     {"href": DT, "label": "Tutorial sketches (pod, station, rover, remote)", "note": "BLE_Tutorial_Sketches.zip"}]},
   {"t": "list", "items": [
     "Board: Tools → Board → Arduino Mbed OS Nano Boards → **Arduino Nano RP2040 Connect**.",
     "Serial Monitor at **115200** baud.",
     "Every sketch with a name like `NANO-07`: change **07** to your team number, so your phone finds *your* board and not the next bench's.",
     "Upload stuck? Double-press the reset button when the IDE starts uploading."]},
   {"t": "callout", "kind": "warn", "title": "Three rules for every BLE sketch", "text": "Call `BLE.poll()` on every pass of `loop()` and avoid long `delay()` while connected: the radio only works when you let it.\n\nUse the plain LED on pin 13 (`LED_BUILTIN`). The RGB LED and pins A4–A7 go through the radio chip and stop working while BLE is on.\n\nNever use `while(!Serial);`. It waits forever for a Serial Monitor, so on battery the board just hangs."}
  ]},
  {"id": "background", "title": "Background", "fold": True, "blocks": [
   {"t": "h", "text": "Two roles"},
   {"t": "p", "text": "A **peripheral** advertises (\"I am here, this is what I offer\") and waits. A **central** scans, picks one peripheral and connects to it. Your phone is usually the central; your board is usually the peripheral. A peripheral talks to one central at a time."},
   {"t": "h", "text": "What a peripheral offers"},
   {"t": "table", "head": ["Word", "What it is", "In these sketches"], "rows": [
     ["Service", "A group of related values, named by a UUID", "ledService, pod, roverSvc"],
     ["Characteristic", "One value inside a service, with its own UUID and properties", "led, button, beep, DRIVE"],
     ["UUID", "A 128-bit name. Both sides must use the exact same text", "\"832e9531-b6bc-…\""],
     ["Descriptor", "Extra information about a characteristic", "\"2901\" = a human-readable label"]]},
   {"t": "h", "text": "Three ways to move a value"},
   {"t": "table", "head": ["Property", "Direction", "Who starts it"], "rows": [
     ["READ", "peripheral → central", "the central asks"],
     ["WRITE", "central → peripheral", "the central sends"],
     ["NOTIFY", "peripheral → central", "the peripheral pushes, to centrals that subscribed"]]},
   {"t": "p", "text": "**RSSI** is the received signal strength in dBm: around −40 is right next to you, around −90 is far away or through walls. Make your own UUIDs at uuidgenerator.net: one per service, one per characteristic. Copy-paste them, never retype."}
  ]},
  {"id": "s1", "title": "Step 1 — Does the radio start?", "lead": "Sketch 01_ble_check.", "blocks": [
   {"t": "p", "text": "The simplest possible test: start the radio and print this board's Bluetooth address. The LED tells you the result without the Serial Monitor."},
   {"t": "code", "code": code("""
bool bleOk = false;

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  Serial.begin(115200);
  delay(1500);                    // time to open the Serial Monitor

  bleOk = BLE.begin();
  if (bleOk) {
    Serial.println("BLE OK");
    Serial.print("My address: ");
    Serial.println(BLE.address());
  } else {
    Serial.println("BLE FAILED: is ArduinoBLE installed and the board set to");
    Serial.println("'Arduino Nano RP2040 Connect'? Try unplugging and re-plugging.");
  }
}

void loop() {
  int wait = bleOk ? [[gap:g1|slow blink when BLE is OK (ms)]] : 100;  // slow = good, fast = problem
  digitalWrite(LED_BUILTIN, HIGH);
  delay(wait);
  digitalWrite(LED_BUILTIN, LOW);
  delay(wait);
}
""")},
   {"t": "output", "code": code("""
BLE OK
My address: xx:xx:xx:xx:xx:xx
""")},
   {"t": "mc", "id": "m1", "q": "Why does the sketch use `delay(1500)` and not `while(!Serial);`?", "options": [
     "`delay()` uses less power than `while`",
     "`while(!Serial);` waits for a Serial Monitor forever, so on battery the board would never start",
     "`Serial.begin()` needs exactly 1.5 s to finish",
     "There is no difference"], "answer": 1,
    "why": "With USB and the Serial Monitor open, both work. On battery nobody ever opens a monitor, so `while(!Serial);` never ends. A fixed delay gives you time to open the monitor and then carries on regardless."}
  ]},
  {"id": "s2", "title": "Step 2 — Listen to the room", "lead": "Sketch 02_scanner. The board is a central that only scans.", "blocks": [
   {"t": "code", "code": code("""
void setup() {
  Serial.begin(115200);
  delay(1500);

  if (!BLE.begin()) {
    Serial.println("BLE failed to start");
    while (true);
  }
  Serial.println("Scanning...");
  BLE.scan();                     // report every device, once per discovery
}

void loop() {
  BLEDevice dev = BLE.available();
  if (!dev) return;

  Serial.print(dev.address());
  Serial.print("  RSSI ");
  Serial.print(dev.rssi());
  if (dev.hasLocalName()) {
    Serial.print("  name: ");
    Serial.print(dev.localName());
  }
  Serial.println();
}
""")},
   {"t": "p", "text": "Hold your phone (Bluetooth on) next to the board and watch its RSSI rise; walk away and watch it fall. Many devices show no name: a name is optional in an advert."},
   {"t": "mc", "id": "m2", "q": "Your phone shows RSSI −42 next to the board and −88 across the room. What does that tell you?", "options": [
     "The phone's transmit power changed",
     "The signal arriving at the board is much weaker across the room, so the phone is far or blocked",
     "−88 is stronger because the number is bigger",
     "RSSI only says whether a device has a name"], "answer": 1,
    "why": "RSSI is received power in dBm. Closer to zero is stronger: −42 is very close, −88 is far or through walls. Every 10 dB is a factor of 10 in power."}
  ]},
  {"id": "s3", "title": "Step 3 — Your phone writes", "lead": "Sketch 03_led_from_phone. Phone = central, board = peripheral.", "blocks": [
   {"t": "p", "text": "One service with one characteristic, `led`: one byte, read and write. Write `01` from the phone and the LED turns on; write `00` and it turns off."},
   {"t": "code", "code": code("""
#define MY_NAME "NANO-07"         // CHANGE 07 to your team number

BLEService ledService("832e9531-b6bc-48c3-a2ef-ee3f7d0a6970");
BLEByteCharacteristic ledChar("0427ced5-cc2e-414f-8666-2c525522fb81",
                              BLERead | BLEWrite);

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  Serial.begin(115200);
  delay(1500);

  if (!BLE.begin()) {
    Serial.println("BLE failed to start");
    while (true);
  }
  BLE.setLocalName(MY_NAME);
  BLE.setAdvertisedService(ledService);
  ledService.addCharacteristic(ledChar);
  BLE.addService(ledService);
  ledChar.writeValue(0);          // start with the LED off
  BLE.advertise();
  Serial.println("Advertising as " MY_NAME);
}

void loop() {
  BLE.poll();                     // let the radio work

  if ([[gap:g2|did the phone send something?]]) {        // the phone sent something
    byte v = ledChar.value();
    digitalWrite(LED_BUILTIN, v ? [[gap:g3|LED level when v is not 0]] : LOW);
    Serial.print("phone wrote ");
    Serial.println(v);
  }
}
""")},
   {"t": "p", "text": "In the app: scan, connect to `NANO-xx`, open the service, write `01` to the characteristic. The order in `setup()` matters: name, advertised service, characteristics into the service, service into BLE, a starting value, and only then `advertise()`."}
  ]},
  {"id": "s4", "title": "Step 4 — The board tells the phone", "lead": "Sketch 04_button_notify. NOTIFY and READ.", "blocks": [
   {"t": "p", "text": "Now the board starts the conversation. `button` (read + notify) changes by itself on the phone when you press; `presses` (read only) is a counter the phone reads when it asks. The right button on the CESC 325 board is A0, active LOW."},
   {"t": "code", "code": code("""
BLEService btnService("1a3b93c0-a4b9-4f3b-be19-f30122c3de92");
BLEByteCharacteristic btnChar("ae44495d-819d-4b9f-a284-81b924acf9ae",
                              BLERead | BLENotify);
BLEByteCharacteristic countChar("da8d3e95-4bee-43bc-b497-bb2041bfccad",
                                BLERead);

byte presses = 0;

void loop() {
  BLE.poll();

  static byte last = 0;
  static unsigned long lastChange = 0;
  byte pressed = [[gap:g4|1 while the active-LOW button is held]];

  if (pressed != last && millis() - lastChange > 30) {   // changed (debounced)
    btnChar.writeValue([[gap:g5|what the phone should see]]);  // phone gets it at once if subscribed
    if (pressed) {
      presses++;
      countChar.writeValue(presses);
    }
    Serial.print(pressed ? "down, presses = " : "up, presses = ");
    Serial.println(presses);
    last = pressed;
    lastChange = millis();
  }
}
""")},
   {"t": "p", "text": "`setup()` is the same as Step 3 with two characteristics added to `btnService`. In the app, tap the notify (subscribe) icon on the first characteristic and press the button: `01` / `00` appear by themselves. Tap read on the second one to get the count."},
   {"t": "mc", "id": "m3", "q": "You press the button and nothing appears on the phone, but read shows the right value. Most likely cause?", "options": [
     "The UUID is wrong",
     "You did not tap the notify / subscribe icon",
     "`presses` overflowed",
     "The board is out of range"], "answer": 1,
    "why": "NOTIFY only reaches centrals that subscribed. READ working proves the UUID and the connection are fine."},
   {"t": "callout", "kind": "info", "title": "Same idea, one sketch", "text": "The tutorial's `ex1_phone_pod` puts Steps 3 and 4 together: a `button` that notifies and a `beep` the phone writes (the buzzer beeps N × 100 ms). It also labels each characteristic with a `2901` descriptor, so the app shows \"button\" and \"beep\" instead of bare UUIDs."}
  ]},
  {"id": "s5", "title": "Step 5 — A live sensor stream", "lead": "Sketch 05_imu_to_phone. Text over BLE, 5 times a second.", "blocks": [
   {"t": "code", "code": code("""
#define SEND_MS 200

BLEStringCharacteristic accelChar("fcbfdf4f-0153-4b0f-8fb4-53c3a6d633e2",
                                  BLERead | BLENotify, 20);   [[ask:a1|Why a 20-character limit? What happens to "-0.51,0.86,-1.02,ok"?]]

void loop() {
  BLE.poll();

  static unsigned long lastSend = 0;
  if (millis() - lastSend < [[gap:g6|how long to wait between sends]]) return;   // not time yet
  lastSend = millis();

  float x, y, z;
  if (IMU.accelerationAvailable()) {
    IMU.readAcceleration(x, y, z);
    String msg = String(x, 2) + "," + String(y, 2) + "," + String(z, 2);
    accelChar.writeValue(msg);
    Serial.println(msg);
  }
}
""")},
   {"t": "p", "text": "In nRF Connect, tap notify, then switch the value display to UTF-8 / text (the quote icon). Tilt the board and watch `x,y,z` in g. `setup()` also starts the IMU with `IMU.begin()` before `BLE.begin()`."},
   {"t": "mc", "id": "m4", "q": "Why does `loop()` return early instead of calling `delay(200)`?", "options": [
     "`return` is faster than `delay`",
     "So `BLE.poll()` still runs on every pass and the radio keeps working between sends",
     "`delay()` does not work with the IMU",
     "To save memory"], "answer": 1,
    "why": "A `delay(200)` would stop everything, including `BLE.poll()`. Checking `millis()` and returning keeps the loop spinning fast while sending only 5 times a second."}
  ]},
  {"id": "s6", "title": "Step 6 — Robot to robot", "lead": "Tutorial example 2: ex2_pod (peripheral) and ex2_station (central). No phone.", "blocks": [
   {"t": "p", "text": "Board A runs the pod from Step 4, now with a `beep` it obeys. Board B is the central: it scans, checks the name, connects, discovers, subscribes to the pod's button and writes the pod's beep. Press A's button and B beeps low; press B's button and A beeps high."},
   {"t": "p", "text": "Both sketches `#include \"link.h\"`: the contract between them. The **same file** lives in both sketch folders: name, service and characteristic UUIDs, pins. Edit one, copy it to the other."},
   {"t": "code", "code": code("""
// link.h - the contract between the pod and the station.
#pragma once

#define POD_NAME "POD-07"        // CHANGE 07 to your team number

#define SERVICE "076705cb-af0f-4129-b35c-9dc3d70440eb"
#define BUTTON  "cde757bf-6df2-40ca-8da9-2e12166dbdcf"   // read + notify
#define BEEP    "e0a40210-6c2b-4cae-bd95-a1e5cdfbc2d9"   // write

#define RIGHT_BUTTON A0          // active LOW on the CESC 325 board
#define BUZZ_PIN     2
""")},
   {"t": "p", "text": "The station's `loop()`: the central's job in order, scan → check name → connect → discover → talk. If the link drops it goes back to scanning by itself."},
   {"t": "code", "code": code("""
void loop() {
  BLEDevice dev = BLE.available(); // found one?
  if (!dev) return;

  Serial.print("saw ");
  Serial.println(dev.localName());
  if (dev.localName() != [[gap:g7|the name we are looking for]]) return;   // another team's pod: ignore

  BLE.stopScan();                  [[ask:a2|Why stop scanning before connecting?]]
  Serial.println("connecting...");
  if (dev.connect()) {
    if (dev.discoverAttributes()) {
      talk(dev);                   // stays here while the link is up
    } else {
      Serial.println("discovery failed");
    }
    dev.disconnect();
  } else {
    Serial.println("connect failed");
  }
  Serial.println("link down, scanning again");
  BLE.scanForUuid(SERVICE);        // look again
}
""")},
   {"t": "code", "code": code("""
void talk(BLEDevice dev) {
  BLECharacteristic btn  = dev.characteristic(BUTTON);
  BLECharacteristic beep = dev.characteristic(BEEP);
  if (!btn || !beep) {
    Serial.println("pod is missing a characteristic: check the UUIDs");
    return;
  }
  if (!btn.canSubscribe() || !btn.subscribe()) {
    Serial.println("could not subscribe to the button");
    return;
  }
  Serial.println("linked");
  tone(BUZZ_PIN, 1500, 60);

  uint8_t lastMine = 0;            // our own button, for edge detection
  unsigned long lastEdge = 0;

  while (dev.connected()) {
    BLE.poll();                    // let the radio work

    // A: news from the pod
    if (btn.valueUpdated()) {
      uint8_t pressed = 0;
      btn.readValue(pressed);
      Serial.println(pressed ? "pod button down" : "pod button up");
      if (pressed) tone(BUZZ_PIN, 400, 200);   // low beep: "the pod called"
    }

    // B: our button, on the falling edge only (one write per press)
    uint8_t mine = !digitalRead(RIGHT_BUTTON);
    if (mine != lastMine && millis() - lastEdge > 30) {
      if (mine) {
        beep.writeValue((uint8_t)1);   // beep over there
        Serial.println("sent beep");
      }
      lastMine = mine;
      lastEdge = millis();
    }
  }
}
""")},
   {"t": "callout", "kind": "info", "title": "Smaller version", "text": "The starter sketches `06_pair_peripheral` and `06_pair_central` do the same with less: B's button toggles A's LED, one direction only. Test A with your phone first, then disconnect the phone: a peripheral accepts one central at a time."},
   {"t": "mc", "id": "m5", "q": "The station prints \"saw POD-12\" over and over and never connects. Your team is 07. What is wrong?", "options": [
     "The UUIDs are wrong",
     "Nothing: it is ignoring another team's pod until it hears POD-07",
     "The pod needs `BLE.poll()`",
     "Notify is not enabled"], "answer": 1,
    "why": "`scanForUuid` finds every pod in the room that advertises the same service. The name check skips the ones that are not yours. If you never see your own name, check POD_NAME in both copies of link.h."}
  ]},
  {"id": "s7", "title": "Step 7 — Tilt-controlled rover", "lead": "Tutorial example 3: ex3_rover (peripheral) and ex3_tilt_remote (central).", "blocks": [
   {"t": "callout", "kind": "warn", "title": "Before the first run", "text": "Wheels OFF the floor, motor jumpers on BAT, power switch ON."},
   {"t": "p", "text": "The remote reads its own accelerometer, turns tilt into `{throttle, turn}` and writes those two signed bytes to the rover 20 times a second. Hold the right button to drive; release it and the rover stops (dead-man switch). If packets stop for 500 ms, the rover stops by itself (loss-of-link failsafe)."},
   {"t": "code", "code": code("""
// link.h (ex3) - the contract between the tilt remote and the rover.
#define ROVER_NAME "BOT-07"      // CHANGE 07 to your team number

#define SERVICE "0a2d526f-bfdb-413b-adc5-ebc2adbdf469"
#define DRIVE   "8a121450-ee01-40a8-93b7-172a3921c12e"   // write, 2 bytes

// The DRIVE packet: two signed bytes, each -100 .. +100
//   byte 0: throttle  (+ forward, - reverse)
//   byte 1: turn      (+ right,   - left)
#define CMD_MAX 100

// Motor pins (Lab 7)
#define AIN1 0
#define AIN2 1
#define BIN1 8
#define BIN2 A2
""")},
   {"t": "h", "text": "The remote: tilt to command"},
   {"t": "p", "text": "First calibrate: with the rover OFF, watch `ax ay az` in the Serial Monitor while you tip the board, then set which axis is throttle and which is turn (and their signs) at the top of the sketch."},
   {"t": "code", "code": code("""
#define DEAD_G 0.10              // ignore tilts under ~6 degrees
#define FULL_G 0.50              // full command at ~30 degrees

// g of tilt -> command, with a dead zone in the middle
int tiltToCmd(float g) {
  if (fabs(g) < DEAD_G) return 0;
  float span = (fabs(g) - DEAD_G) / (FULL_G - DEAD_G);   // 0 .. 1+
  int c = (int)(span * CMD_MAX);
  c = constrain(c, 0, CMD_MAX);
  return g > 0 ? c : -c;
}
""")},
   {"t": "code", "code": code("""
  unsigned long lastSend = 0;
  while (dev.connected()) {
    BLE.poll();
    if (millis() - lastSend < SEND_MS) continue;   // not time yet
    lastSend = millis();

    readTilt();
    int throttle = tiltToCmd(THR_SIGN  * THR_AXIS);
    int turn     = tiltToCmd(TURN_SIGN * TURN_AXIS);

    bool armed = [[gap:g8|true while the right button is held]];        // held = drive
    if (!armed) { throttle = 0; turn = 0; }

    int8_t packet[2] = { (int8_t)throttle, (int8_t)turn };
    drv.writeValue((uint8_t*)packet, 2);           // one radio packet
  }
""")},
   {"t": "h", "text": "The rover: command to wheels"},
   {"t": "code", "code": code("""
#define FAILSAFE_MS 500          // no command for this long -> stop
#define MIN_PWM      55          // your Lab 7 deadband: below this, no motion

// -100..100 command -> -255..255 PWM, jumping over the deadband
int toPwm(int cmd) {
  if (cmd == 0) return 0;
  int s = map(abs(cmd), 1, CMD_MAX, MIN_PWM, 255);
  return cmd > 0 ? s : -s;
}
""")},
   {"t": "code", "code": code("""
void loop() {
  BLE.poll();

  if (driveChar.written()) {
    uint8_t buf[2] = {0, 0};
    driveChar.readValue(buf, 2);
    int throttle = (int8_t)buf[0];   [[ask:a3|What would go wrong without the (int8_t) cast?]]
    int turn     = (int8_t)buf[1];

    // Mix: arcade drive. Turn adds to one side, subtracts from the other.
    int left  = constrain(throttle + turn, -CMD_MAX, CMD_MAX);
    int right = constrain([[gap:g9|the other side of the mix]], -CMD_MAX, CMD_MAX);
    drive(toPwm(left), toPwm(right));
    lastCmd = millis();
  }

  if (millis() - lastCmd > [[gap:g10|how long without a command before stopping]]) {
    drive(0, 0);                     // nobody is talking to us: stop
  }
}
""")},
   {"t": "p", "text": "`drive()` is your Lab 7 helper with signed speeds; swap BIN1/BIN2 if one wheel runs backward. The DRIVE characteristic also allows `BLEWriteWithoutResponse`: faster, because the remote does not wait for an acknowledgement on every packet."},
   {"t": "mc", "id": "m6", "q": "The remote's battery dies while the rover is driving forward. What happens?", "options": [
     "The rover keeps driving at the last command",
     "The rover stops within about half a second",
     "The rover reverses",
     "The rover waits for a new connection, still moving"], "answer": 1,
    "why": "No more packets arrive, so `millis() - lastCmd` passes FAILSAFE_MS (500 ms) and `drive(0, 0)` stops the motors. The dead-man button does the same thing on purpose."}
  ]},
  {"id": "summary", "title": "Summary", "lead": "Answer, then print the summary as a PDF.", "blocks": [
   {"t": "q", "id": "q1", "label": "Q1", "text": "In your own words: what is the difference between a peripheral and a central? Which role did your phone play, and which role did each board play in Steps 6 and 7?"},
   {"t": "q", "id": "q2", "label": "Q2", "text": "READ, WRITE and NOTIFY: give one characteristic from these sketches for each, and say who starts the transfer."},
   {"t": "q", "id": "q3", "label": "Q3", "text": "The rover has two independent ways to stop: the dead-man button and the 500 ms failsafe. Describe a failure each one catches that the other does not."},
   {"t": "q", "id": "q4", "label": "Q4", "text": "Anyone in the room can connect to your rover and write DRIVE. Name one thing you would add so only your remote can drive it, and say why checking the device name is not enough."},
   {"t": "q", "id": "q5", "label": "Q5", "text": "Paste the sketch you are most proud of from this module (or the part you changed), with comments.", "mono": True}
  ]},
  {"id": "reference", "title": "Troubleshooting", "fold": True, "blocks": [
   {"t": "table", "head": ["Symptom", "Check"], "rows": [
     ["The app does not show the board", "Is it already connected to something else? \"BLE failed\" in the Serial Monitor? Re-scan."],
     ["The central never connects", "The names differ between the two sketches (or the two link.h copies)."],
     ["\"no LED characteristic\" / \"missing a characteristic\"", "A UUID typo. Copy-paste, never retype."],
     ["Notify shows nothing", "You did not tap the notify / subscribe icon."],
     ["The RGB LED stopped working", "Expected: it goes through the radio chip. Use LED_BUILTIN."],
     ["Works on USB, hangs on battery", "A `while(!Serial);` somewhere."]]}
  ]}
 ]
}

out = pathlib.Path(__file__).resolve().parent.parent / "build" / "base" / "ble1.json"
out.write_text(json.dumps(ble, ensure_ascii=False, indent=1))
print("wrote", out)
