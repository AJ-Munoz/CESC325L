"""Per-lab additions layered on top of the converted Word content.

builds : functions that open in "Build it yourself" (max 3 per lab, never globals)
         keyed by function name; the function is split out of its code block.
learn  : "Learn more" notes for a code block, found by a line it contains.
checks : self-check specs for gaps (g1, g2 ... in document order).
         mode "stmt": the student's whole statement is run; "expr": an expression.
         num "int" uses C integer math; "float" uses floating point.
         soft: a mismatch shows "? TA will check" instead of "✗ not quite".
tools  : CSV tools inserted after the code block that contains a given line.
words  : Word-only labs (listed, no companion page).
"""

LABS = [
    ("01", "companion"), ("02", "companion"), ("03", "companion"), ("04", "companion"),
    ("05", "companion"), ("06", "companion"), ("06s", "companion"), ("07", "companion"),
    ("08", "companion"), ("09", "companion"), ("10", "companion"), ("11", "companion"),
    ("ble1", "online"),
]

EXTRAS = {
 "01": {
  "checks": {
   "b1": {"mode": "expr", "num": "float", "vars": {}, "tol": 0.01, "ref": ["1 / 1.5"]},
   "b2": {"mode": "expr", "num": "float", "vars": {}, "tol": 1, "ref": ["1000 / 1.5"]},
   "b3": {"mode": "expr", "num": "float", "vars": {}, "tol": 1, "ref": ["500 / 1.5"]},
   "b4": {"mode": "expr", "num": "float", "vars": {}, "ref": ["15"]},
  },
  "builds": {
   "dot": {"title": "dot()",
    "goal": "Send one Morse dot: LED on for one unit (200 ms), then off for one unit, and log a dot to the Serial Monitor.",
    "guide": ["Turn the built-in LED on.", "Print `·` to Serial (no newline).", "Wait 200 ms: the dot itself.", "Turn the LED off.", "Wait 200 ms: the gap before the next element."],
    "hints": ["The LED pin has a name: `LED_BUILTIN`. On is `HIGH`, off is `LOW`.", "`Serial.print` keeps the symbols on one line; `println` would start a new line each time.", "Both delays are 200 ms: one unit on, one unit off."]},
   "natoPhonetic": {"title": "natoPhonetic()",
    "goal": "Print the NATO word for one letter, followed by a space, using a switch on the character.",
    "guide": ["The function takes one `char` and returns nothing.", "`switch` on the character.", "One `case` per letter your call sign needs; each prints its NATO word and a space, then `break`.", "Use the NATO table in the Background section."],
    "hints": ["Same shape as `morseChar()`: `switch (c) { case 'A': ... break; }`", "`case 'A': Serial.print(\"Alpha \"); break;`", "Characters go in single quotes, words in double quotes."]},
  },
 },
 "03": {
  "builds": {
   "printWeaponStatus": {"title": "printWeaponStatus()",
    "goal": "Print the four turret bits from bit 3 down to bit 0, then list which turrets are armed, in the format shown below.",
    "guide": ["Print `Weapons: [` first.", "Loop `i` from 3 down to 0. Shift the register right by `i` and keep only the lowest bit, then print it. Put a space between bits.", "Print `] — `.", "Loop `i` from 0 up to 3. If bit `i` is set, print `T` followed by `i + 1` and a space.", "End the line."],
    "hints": ["Bits print most-significant first, so the first loop counts down: `for (int i = 3; i >= 0; i--)`.", "`(weaponStatus >> i) & 1` gives 0 or 1 for bit i.", "For the armed list, test each bit with `weaponStatus & (1 << i)`."],
    "learn": [
     {"c": "(weaponStatus >> i) & 1", "t": "Slides bit i down to position 0, then masks everything else away: the result is exactly 0 or 1."},
     {"c": "for (int i = 3; i >= 0; i--)", "t": "Counts down so bit 3 prints first, like reading a binary number left to right."}]},
   "fire": {"title": "fire()",
    "goal": "Fire every armed turret in order, each with its own tone, and log it on Serial between a WEAPONS FREE and a CEASE FIRE line.",
    "guide": ["Print `>>> WEAPONS FREE <<<`.", "Keep an array of four frequencies, one per turret: 30, 60, 90 and 120 Hz.", "Loop over the four turrets. If a turret's bit is set: print `Turret n — FIRING`, play its tone on the buzzer for 200 ms, then pause 500 ms.", "Print `>>> CEASE FIRE <<<`."],
    "hints": ["`int freqs[] = {30, 60, 90, 120};`", "Same bit check as `printWeaponStatus()`: `if (weaponStatus & (1 << i))`.", "`tone(BUZZ_PIN, freqs[i], 200);` then `delay(500);` so the tones don't overlap."],
    "learn": [
     {"c": "tone(BUZZ_PIN, freqs[i], 200);", "t": "Starts the tone and returns immediately: it does not wait for the 200 ms to finish."},
     {"c": "delay(500);", "t": "Because `tone()` doesn't wait, this pause keeps the next turret's tone from cutting off the current one."}]},
  },
  "learn": [
   {"at": "muxU31.attach(Wire, 0x20);", "notes": [
     {"c": "Serial.begin(115200);", "t": "Opens the USB serial link at 115200 baud. The Serial Monitor must be set to the same speed."},
     {"c": "delay(3000);", "t": "Gives you time to open the Serial Monitor before the first message is printed."},
     {"c": "Wire.begin();", "t": "Starts the I2C bus. Every I2C chip on the board talks over these two wires."},
     {"c": "muxU31.attach(Wire, 0x20);", "t": "Tells the library which bus and which address this object talks to. The LED display expander is the same chip at 0x21."},
     {"c": "muxU31.direction(0xFCFF);", "t": "One bit per pin: 1 = input, 0 = output. Low byte (IO0) 0xFF: all inputs. High byte (IO1) 0xFC = 1111 1100: only bits 0 and 1 are outputs."}]},
   {"at": "bool lastSW1 = true;", "notes": [
     {"c": "bool lastSW1 = true;", "t": "Declared outside `loop()` so it keeps its value between loops. It starts at the idle level (HIGH)."},
     {"c": "if (!sw1 && lastSW1)", "t": "An edge: LOW now but HIGH one loop ago. That happens once per press; `!sw1` alone stays true for as long as you hold the button."},
     {"c": "lastSW1 = sw1;", "t": "Must be the last thing in the loop, or the two values are always equal and no press is detected."}]},
   {"at": "while (Serial.available() > 0) {", "notes": [
     {"c": "while (Serial.available() > 0)", "t": "`while`, not `if`: typing `13` and Enter sends several characters at once, and the loop handles all of them."},
     {"c": "char cmd = Serial.read();", "t": "One character: '1' is the character, not the number 1, so the cases use single quotes."},
     {"c": "break;", "t": "Ends the case. Without it, the next case's code runs too."}]},
  ],
  "checks": {
   "g1": {"mode": "stmt", "num": "int", "vars": {"weaponStatus": [0, 1, 4, 5, 10, 15]}, "mask": 255, "ref": ["weaponStatus ^= (1 << 2)"]},
   "g2": {"mode": "stmt", "num": "int", "vars": {"weaponStatus": [0, 1, 8, 9, 10, 15]}, "mask": 255, "ref": ["weaponStatus ^= (1 << 3)"]},
   "g3": {"mode": "stmt", "num": "int", "vars": {"weaponStatus": [0, 1, 6, 10, 15]}, "mask": 255, "ref": ["weaponStatus = 0"]},
  },
 },
 "02": {
  "checks": {
   "g1": {"mode": "expr", "num": "int", "lhs": "thousands", "vars": {"count": [0, 7, 10, 999, 1000, 1234, 9876]}, "ref": ["(count / 1000) % 10"]},
   "g2": {"mode": "expr", "num": "int", "lhs": "hundreds", "vars": {"count": [0, 7, 10, 99, 100, 1234, 9876]}, "ref": ["(count / 100) % 10"]},
   "g3": {"mode": "expr", "num": "int", "vars": {"thousands": [0, 1, 5, 9], "SEG": [0x3F00, 0x0600, 0x5B00, 0x4F00, 0x6600, 0x6D00, 0x7D00, 0x0700, 0x7F00, 0x6F00], "POS": [0x0007, 0x000B, 0x000D, 0x000E]}, "ref": ["SEG[thousands] + POS[3]"]},
   "g4": {"mode": "expr", "num": "int", "vars": {"hundreds": [0, 2, 5, 9], "SEG": [0x3F00, 0x0600, 0x5B00, 0x4F00, 0x6600, 0x6D00, 0x7D00, 0x0700, 0x7F00, 0x6F00], "POS": [0x0007, 0x000B, 0x000D, 0x000E]}, "ref": ["SEG[hundreds] + POS[2]"]},
  },
 },
 "04": {
  "builds": {
   "drawStars": {"title": "drawStars()",
    "goal": "Scatter 30 white pixels at random positions on the 240 × 135 canvas.",
    "guide": ["Loop 30 times.", "Each time, pick a random x between 0 and 239 and a random y between 0 and 134.", "Draw one white pixel there on the canvas (not straight on the screen)."],
    "hints": ["`random(240)` returns 0 to 239.", "`canvas.drawPixel(x, y, color)` draws one pixel.", "White is `ST77XX_WHITE`."]},
   "initAsteroids": {"title": "initAsteroids()",
    "goal": "Give every asteroid a random x position, a starting y above the screen, and a random speed.",
    "guide": ["Loop over all `MAX_ASTEROIDS` asteroids.", "x: random between 20 and 219, so they don't start on the edge.", "y: random between -135 and -1, so they start above the screen and fall in at different times.", "speed: random 1 to 3."],
    "hints": ["`random(a, b)` returns a value from a up to b − 1.", "The arrays are `astX[i]`, `astY[i]` and `astSpeed[i]`.", "Negative y means above the top edge."]},
   "drawAsteroids": {"title": "drawAsteroids()",
    "goal": "Draw every asteroid that has reached the screen as a red filled circle.",
    "guide": ["Loop over all `MAX_ASTEROIDS` asteroids.", "Skip any asteroid that is still above the screen (y below 0).", "Draw a filled red circle of radius `astRadius` at its position, on the canvas."],
    "hints": ["`if (astY[i] >= 0)` keeps only the ones on screen.", "`canvas.fillCircle(x, y, r, color)`", "Red is `ST77XX_RED`."]},
  },
 },
 "05": {
  "builds": {
   "updateHullLights": {"title": "updateHullLights()",
    "goal": "Colour every NeoPixel from blue (0 V) to red (3.3 V) according to the voltage passed in.",
    "guide": ["Turn the voltage into an integer from 0 to 330 (hundredths of a volt).", "Keep it inside 0–330.", "Map it to a red level (0 → 0, 330 → 255) and a blue level (0 → 255, 330 → 0).", "Set every pixel of the strip to that colour, then show the strip."],
    "hints": ["`map()` works on integers only, which is why the voltage is multiplied by 100 first.", "`strip.setPixelColor(i, strip.Color(red, 0, blu));` inside a loop to `NEO_COUNT`.", "Nothing changes on the LEDs until `strip.show();`."]},
  },
  "checks": {
   "g1": {"mode": "expr", "num": "float", "lhs": "pot_v", "prefix": "pot_raw", "vars": {"pot_raw": [0, 1000, 32768, 65535]}, "ref": ["pot_raw * 3.3 / 65535.0"]},
  },
 },
 "06": {
  "checks": {
   "g1": {"mode": "match", "accept": ["gy"]},
   "g2": {"mode": "match", "accept": ["theta_g", "(theta + gy * dt)", "theta + gy * dt"]},
   "g3": {"mode": "match", "accept": ["theta_a"]},
   "g4": {"mode": "expr", "num": "float", "lhs": "x", "cast": "int", "tol": 1, "soft": True, "vars": {"clamped": [-45, -20.5, 0, 12.3, 45]}, "ref": ["(239 * (clamped + 45)) / 90"]},
  },
 },
 "07": {
  "builds": {
   "pulseServo": {"title": "pulseServo()",
    "goal": "Make one servo frame by hand: a HIGH pulse as wide as the microseconds passed in, then the rest of a ~20 ms frame LOW.",
    "guide": ["The function takes the pulse width in microseconds.", "Drive the servo pin HIGH.", "Wait that many microseconds.", "Drive the pin LOW.", "Wait 20 ms before the next frame."],
    "hints": ["Microseconds need `delayMicroseconds()`, not `delay()`.", "1000 µs is one end, 1500 the centre, 2000 the other end.", "The 20 ms frame is about 50 Hz."]},
   "scan": {"title": "scan()",
    "goal": "Sweep the mast from 60° to 120° in 5° steps, plot every return on the radar, and remember the angle with the longest distance.",
    "guide": ["Clear the screen and reset the best distance.", "Loop the angle from 60 to 120 in steps of 5.", "Move the servo, wait 100 ms for it to arrive, read the distance.", "Plot the return.", "If this distance beats the best so far, remember it and its angle."],
    "hints": ["`for (int a = 60; a <= 120; a += 5)`", "`myServo.write(a); delay(100); int d = sensor.readRangeSingleMillimeters();`", "`if (d > bestDist) { bestDist = d; bestAngle = a; }`"]},
  },
  "checks": {
   "g1": {"mode": "expr", "num": "float", "lhs": "r", "soft": True, "vars": {"distMm": [0, 100, 382, 765], "R_MAX_PX": 100, "D_MAX_MM": 765}, "ref": ["distMm * R_MAX_PX / D_MAX_MM"]},
   "g2": {"mode": "expr", "num": "int", "vars": {"right": [-255, -100, 0, 100, 255]}, "ref": ["right > 0 ? right : 0", "right < 0 ? -right : 0"]},
   "g3": {"mode": "expr", "num": "int", "vars": {"right": [-255, -100, 0, 100, 255]}, "ref": ["right < 0 ? -right : 0", "right > 0 ? right : 0"]},
  },
 },
 "08": {
  "checks": {
   "g1": {"mode": "expr", "num": "float", "lhs": "s", "soft": True, "vars": {"sq": [0, 4, 50, 123.4], "count": [1, 5, 50]}, "ref": ["sqrt(sq / count)"]},
   "g2": {"mode": "match", "accept": ["1", "+1"]},
   "g3": {"mode": "match", "accept": ["-1"]},
   "g4": {"mode": "expr", "num": "int", "lhs": "idx", "vars": {"idx": [0, 1, 25, 48, 49], "LAG": 50}, "ref": ["(idx + 1) % LAG"]},
  },
 },
 "09": {
  "builds": {
   "drive": {"title": "drive()",
    "goal": "Drive both wheels at the same speed: forward for a positive speed, backward for a negative one, stopped at 0.",
    "guide": ["Clamp the size of the speed to 0–255.", "Positive: PWM on AIN1 and BIN1, 0 on AIN2 and BIN2.", "Negative: the other way round.", "Zero: all four pins 0."],
    "hints": ["`int s = constrain(abs(speed), 0, 255);`", "Same idea as Lab 7's `drive()`, with both wheels doing the same thing.", "If the rover goes the wrong way, swap the pin order (the doc warns about this)."]},
   "updateDisplay": {"title": "updateDisplay()",
    "goal": "Show setpoint, distance, error, control output and overruns on the screen, drawn on the canvas and pushed to the display in one go.",
    "guide": ["Clear the canvas, text size 2, cursor at the top-left.", "Print `SP:` with the setpoint in cyan and `DIST:` with the measurement in white.", "Print `ERR:` in red when the error is positive, green otherwise.", "Print `U:` and `OVR:` in yellow.", "Copy the canvas to the screen."],
    "hints": ["`canvas.setTextColor(error > 0 ? ST77XX_RED : ST77XX_GREEN);`", "Cast the error to `int` so it prints without decimals.", "`tft.drawRGBBitmap(0, 0, canvas.getBuffer(), 240, 135);`"]},
  },
  "checks": {
   "g1": {"mode": "expr", "num": "float", "lhs": "u", "soft": True, "vars": {"Kp": 2.5, "Ki": 0.7, "Kd": 0.3, "error": [-40, 0, 25], "integral": [-10, 0, 30], "derivative": [-5, 0, 12], "dFiltered": [-3, 2]}, "ref": ["Kp * error + Ki * integral + Kd * derivative", "Kp * error + Ki * integral + Kd * dFiltered"]},
   "g2": {"mode": "expr", "num": "float", "lhs": "error", "vars": {"setpoint": [200, 400], "measured": [150, 200, 420]}, "ref": ["setpoint - measured"]},
  },
  "tools": [{"after": "python3 step_response.py run_P.csv", "tool": "step"}],
 },
 "06s": {
  "tools": [{"after": "d = readtable(\"ATT01.csv\");", "tool": "attitude"}],
 },
 "10": {
  "downloads": [{"at": "const char MAIN_page[] PROGMEM", "name": "index.h"}],
 },
 "ble1": {
  "builds": {
   "tiltToCmd": {"title": "tiltToCmd()",
    "goal": "Turn a tilt in g into a command from −100 to +100: nothing for small tilts, full command at about 30°, same sign as the tilt.",
    "guide": ["If the size of the tilt is under `DEAD_G`, return 0.", "Otherwise work out how far past the dead zone it is, as a fraction of the distance from `DEAD_G` to `FULL_G` (0 at the edge of the dead zone, 1 at full tilt).", "Scale that fraction by `CMD_MAX` and keep it between 0 and `CMD_MAX`.", "Give it back the sign of the tilt."],
    "hints": ["`fabs(g)` is the size of the tilt without its sign.", "`(fabs(g) - DEAD_G) / (FULL_G - DEAD_G)` is 0 at the edge of the dead zone and 1 at full tilt.", "`return g > 0 ? c : -c;`"]},
   "toPwm": {"title": "toPwm()",
    "goal": "Turn a command from −100 to +100 into a PWM from −255 to +255 that skips the motor deadband: any non-zero command moves the wheel.",
    "guide": ["A command of 0 gives 0.", "Map the size of the command from 1..`CMD_MAX` to `MIN_PWM`..255.", "Give it the sign of the command."],
    "hints": ["`map(value, fromLow, fromHigh, toLow, toHigh)`", "Map `abs(cmd)`, not `cmd`, then put the sign back.", "Starting the map at `MIN_PWM` instead of 0 is what jumps over the deadband from Lab 7."]},
  },
  "checks": {
   "g1": {"mode": "match", "strict": True, "accept": ["1000"], "hint": "Slow is about one blink every two seconds: on for this long, then off for this long.", "show": "1000"},
   "g2": {"mode": "match", "strict": True, "accept": ["ledChar.written()"], "hint": "Every characteristic can tell you whether a central wrote to it since you last asked.", "show": "ledChar.written()"},
   "g3": {"mode": "match", "strict": True, "accept": ["HIGH", "1", "true"], "hint": "The other side of the `? :` turns it off.", "show": "HIGH"},
   "g4": {"mode": "match", "strict": True, "accept": ["!digitalRead(RIGHT_BUTTON)", "digitalRead(RIGHT_BUTTON) == LOW", "digitalRead(RIGHT_BUTTON) == 0", "!digitalRead(A0)", "digitalRead(A0) == LOW", "digitalRead(A0) == 0"], "hint": "Active LOW: the pin reads 0 while pressed, so flip it.", "show": "!digitalRead(RIGHT_BUTTON)"},
   "g5": {"mode": "match", "strict": True, "accept": ["pressed"], "hint": "The phone should see 01 for down and 00 for up: you already have that value in a variable.", "show": "pressed"},
   "g6": {"mode": "match", "strict": True, "accept": ["SEND_MS", "200"], "hint": "There is a `#define` for it at the top: 5 times a second.", "show": "SEND_MS"},
   "g7": {"mode": "match", "accept": ["POD_NAME"], "hint": "It lives in link.h, so both boards agree on it.", "show": "POD_NAME"},
   "g8": {"mode": "match", "strict": True, "accept": ["!digitalRead(RIGHT_BUTTON)", "digitalRead(RIGHT_BUTTON) == LOW", "digitalRead(RIGHT_BUTTON) == 0", "!digitalRead(A0)", "digitalRead(A0) == LOW", "digitalRead(A0) == 0"], "hint": "Same button, same polarity as Step 4.", "show": "!digitalRead(RIGHT_BUTTON)"},
   "g9": {"mode": "expr", "num": "int", "vars": {"throttle": [-100, -40, 0, 30, 100], "turn": [-100, -25, 0, 60]}, "ref": ["throttle - turn"], "hint": "Turning right should speed up the left wheel and slow down the right one.", "show": "throttle - turn"},
   "g10": {"mode": "match", "strict": True, "accept": ["FAILSAFE_MS", "500"], "hint": "There is a `#define` for it at the top of the rover sketch.", "show": "FAILSAFE_MS"},
  },
 },
}
