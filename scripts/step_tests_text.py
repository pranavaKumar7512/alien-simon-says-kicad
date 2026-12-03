"""Shared wording about the per-step tests, used by gen_docs.py and gen_readme.py.

Source of the facts: step-tests/STATUS.md and each step's README. Keep them in line.
Nothing here is power-up approval.
"""

# "usb" = bench with only steps 1-5 built: USB only, supply unplugged.
# "supply" = steps 6-8 (strips, servo, motor on row A): never from USB.
POWER = {"power": "usb", "sound": "usb", "buttons": "usb", "start": "usb", "lcd": "usb",
         "strips": "supply", "servo": "supply", "motor": "supply"}

# What to expect on the bench (from each step's README).
EXPECT = {
    "power": "D13 (the Uno's on-board LED) blinks 1 s on, 1 s off. Meter row A against the Uno GND "
             "pin: about 4.7 to 5.1 V.",
    "sound": "Track 1 plays once, quietly. D13: slow blink = waiting, fast blink = PASS, three "
             "flashes then a pause = FAIL.",
    "buttons": "D13 lights while a button is held and blinks fast after all four buttons were "
               "pressed.",
    "start": "D13 blinks slowly until Start is pressed. The ring light shows for about half a "
             "second per press, then D13 blinks fast (PASS). Three flashes = FAIL.",
    "lcd": "The LCD shows `STEP 05 LCD TEST`, counts up, then `PASS COUNT 0020`. D13 blinks fast.",
    "strips": "Each strip lights in turn at low brightness: red, green, blue, then yellow "
              "(amber). Then all are dark and D13 blinks fast. The colours are judged by eye.",
    "servo": "D13 blinks fast for 10 s (keep clear of the arm), then the arm makes one slow "
             "out-and-back move and D13 blinks fast again.",
    "motor": "Six stages, each waiting for the red play button. Meter checks first, then short "
             "low-power bursts with the motor disconnected. The motor turns only in stages 5 and "
             "6. D13 blinks fast at the end.",
}

# What the simulation did (2026-12-01). True for the build repo's current state.
SIM = {
    "power": "simulated, passes", "sound": "simulated, passes", "buttons": "simulated, passes",
    "start": "simulated, passes", "lcd": "simulated, passes",
    "strips": "compiles; NOT simulated (Wokwi quota used up)",
    "servo": "compiles; NOT simulated (Wokwi quota used up)",
    "motor": "compiles; NOT simulated (Wokwi quota used up)",
}

SINGLE_COMMAND = "python sim/run_all_step_tests.py"
QUOTA_NOTE = ("The Wokwi simulation needs a Wokwi CI token and CI minutes. The free plan's monthly "
              "minutes ran out on 2026-12-01, so steps 6, 7 and 8 were never simulated: the "
              "command prints `SKIPPED: Wokwi quota` for a step it cannot run and never counts "
              "it as a pass. Their wiring is still checked offline (`--wiring-only`).")


def folder(i, key):
    return "%02d-%s" % (i, key)


def sketch_name(i, key):
    return "step_%02d_%s" % (i, key)


def sketch_path(i, key):
    return "step-tests/%s/%s/%s.ino" % (folder(i, key), sketch_name(i, key), sketch_name(i, key))


def run_safely(key):
    """Lines (list of str) on how to run this step's test safely."""
    rules = ["USB and the 5 V supply are never connected together."]
    if POWER[key] == "usb":
        rules += ["Upload over USB with the 5 V supply unplugged (and the barrel-jack wire "
                  "unplugged from the supply). This is the only power for the test.",
                  "On a bench already built past step 5, the Uno 5V wire at `A2` puts USB on the "
                  "strip row: use the procedure below instead."]
        return rules
    rules += ["Strips, servo and motor never run from USB. The Uno 5V wire at hole `A2` and the "
              "loads share row A, so: unplug the supply; pull the Uno 5V wire from `A2`; upload "
              "over USB; unplug USB; reseat the `A2` wire; meter +5 V against both grounds; "
              "then connect the supply.",
              "The Serial Monitor cannot be used while the supply is connected: read D13 (and "
              "the LCD, if fitted)."]
    return rules


def step_block(i, key):
    """Markdown bullet lines for one step, shared by the guide."""
    return [
        "- Sketch to upload: `%s`" % sketch_path(i, key),
        "- Details and bench procedure: `step-tests/%s/README.md`" % folder(i, key),
        "- How to run it safely: " + " ".join(run_safely(key)),
        "- What to expect: " + EXPECT[key],
        "- Simulation status: " + SIM[key] + ".",
        "- Passing this test is **not** approval to power up.",
    ]
