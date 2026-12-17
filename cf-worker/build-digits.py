# Regenerates src/digits.js from the images in ../assets/theme/divane
# (0-9 plus optional _start / _end bookends). Run from this folder: python3 build-digits.py
import base64, os, struct
src = "../assets/theme/divane"
lines = ["// Auto-generated from ../assets/theme/divane by build-digits.py. Do not edit by hand.", "export const DIGITS = {"]
for name in [str(i) for i in range(10)] + ["_start", "_end"]:
    for ext, mime in (("png", "image/png"), ("gif", "image/gif")):
        p = f"{src}/{name}.{ext}"
        if os.path.exists(p):
            raw = open(p, "rb").read()
            w, h = struct.unpack(">II", raw[16:24]) if ext == "png" else struct.unpack("<HH", raw[6:10])
            lines.append(f'  "{name}": {{ w: {w}, h: {h}, data: "data:{mime};base64,{base64.b64encode(raw).decode()}" }},')
            break
lines.append("};")
open("src/digits.js", "w").write("\n".join(lines) + "\n")
