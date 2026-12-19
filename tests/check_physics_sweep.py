#!/usr/bin/env python3
"""Check physics.eigs' damped-oscillator zeta-sweep row by row.

Check the reading and the flags that select it for each damping ratio.
A substring count would also count "energy settles" on the undamped row.
"""
import re
import sys

# EigenScript #3176 / SPEC: sampled damped sinusoids (0.1 and 0.4) decay
# toward a limit, so only the undamped cycle keeps x:osc among zeta >= 0.
# "settles" is the lab's fallback, independent of the convergence flags.
EXPECTED = (
    ("-0.05", "DIVERGES (energy grew)"),
    ("0", "x OSCILLATES, energy settles"),
    ("0.1", "settles"),
    ("0.4", "settles"),
    ("1", "settles"),
    ("2", "settles"),
)
FLAG = r"([Y-])"
ROW = re.compile(
    r"^  (\S+)\t\| E:" + r" ".join([FLAG] * 4)
    + r"\s+\| x:" + r" ".join([FLAG] * 3)
    + r"\s+\| (.+?)\s*$"
)


def fail(message):
    sys.exit(f"FAIL: physics sweep: {message}")


lines = sys.stdin.read().splitlines()
try:
    header = lines.index("  zeta     | E:osc conv div grew | x:osc conv div | reading")
except ValueError:
    fail("sweep table header not found")

rows = []
for line in lines[header + 1:]:
    match = ROW.match(line)
    if not match:
        break
    rows.append(match.groups())

if [row[0] for row in rows] != [zeta for zeta, _ in EXPECTED]:
    fail(f"expected zeta rows {[z for z, _ in EXPECTED]}, got {[r[0] for r in rows]}")

for (zeta, want), row in zip(EXPECTED, rows):
    e_osc, e_conv, e_div, grew, x_osc, x_conv, x_div, reading = row[1:]
    if reading != want:
        fail(f"zeta={zeta} reads {reading!r}, expected {want!r}")
    # The reading is derived from the flags (energy grew wins, then x:osc); a
    # row whose flags contradict its reading prints a verdict nobody observed.
    if (grew == "Y") != reading.startswith("DIVERGES"):
        fail(f"zeta={zeta} energy-grew flag {grew!r} contradicts reading {reading!r}")
    if grew == "-" and (x_osc == "Y") != reading.startswith("x OSCILLATES"):
        fail(f"zeta={zeta} x:osc flag {x_osc!r} contradicts reading {reading!r}")
    print(f"PASS: zeta={zeta} reads {reading!r} (grew={grew}, x:osc={x_osc})")

# The lab's headline claim: at zeta=0 energy is conserved, so the energy
# observer never reports convergence while x oscillates.
if rows[1][2] != "-":
    fail("zeta=0 energy reported converged; the undamped row must conserve energy")
print("PASS: zeta=0 energy never converges while x oscillates")
