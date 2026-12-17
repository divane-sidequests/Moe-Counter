# Regenerates src/digits.js from the PNGs in ../assets/theme/divane
# Run from this folder: python3 build-digits.py
import base64, struct
lines = ["// Auto-generated from ../assets/theme/divane by build-digits.py. Do not edit by hand.", "export const DIGITS = {"]
for i in range(10):
    p = f"../assets/theme/divane/{i}.png"
    raw = open(p, "rb").read()
    w, h = struct.unpack(">II", raw[16:24])
    lines.append(f'  "{i}": {{ w: {w}, h: {h}, data: "data:image/png;base64,{base64.b64encode(raw).decode()}" }},')
lines.append("};")
open("src/digits.js", "w").write("\n".join(lines) + "\n")
