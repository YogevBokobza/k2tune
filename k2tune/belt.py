"""Manual belt tensioner screen: `k2tune belt`.

The only place k2tune sends G-code (exception to decisions Q2/Q4, see docs/decisions.md), and only these three:
BELT_MDL_INFO (reads the load cell, no motion), BELT_MDL_MOVE (moves a tensioner slider) and
BELT_MDL_CALI DIR=0 (sets the slider's position counter to 0; never DIR=1/2, which overwrite the load cell calibration).
Creality's BELT_TENSION only ever tightens (the loosening move is commented out in belt_mdl.py), so a belt
that is too tight can only be released from here.
"""
import json
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

from . import userdata
from .moonraker import Moonraker

MODULES = ("mdlx", "mdly")
MAX_STEP = 20  # slider units per click
# Highest position this screen tightens to. The unit size and the real mechanical end are unknown: ch_max_dis
# (5 mm) at 0.01 mm per unit would give 500, but the stock auto-tension drove X to 883 on 2026-10-04 without
# an error. Raise only on evidence.
MAX_PLACE = 1000
# A negative position left by an interrupted "lower zero" reads back as 0xFFFFFFxx.
INVALID = 0x80000000
FIELDS = {"current_place": "place", "adc_num": "adc", "pull_num": "tension"}
# Units each zero was lowered by "lower zero" since the counter was added (2026-10-04): re-zeroing erases the
# old position in the module, so this file (experiments/belt_zero.json in the user data folder) is the only way
# back towards the factory zero.


def parse_info(store, mdl):
    """place, adc and tension (N) of the last BELT_MDL_INFO for mdl, from Moonraker's gcode_store entries."""
    cmd = f"BELT_MDL_INFO MDL_NAME={mdl}"
    start = max((i for i, g in enumerate(store) if g["type"] == "command" and g["message"] == cmd), default=None)
    if start is None:
        raise ValueError(f"no {cmd} in the G-code store")
    out = {}
    for g in store[start + 1:]:
        if g["type"] == "command":
            break
        key, sep, value = g["message"].removeprefix("// ").partition(":")
        if sep and key in FIELDS:
            out[FIELDS[key]] = float(value)
    if set(out) != set(FIELDS.values()):
        raise ValueError(f"incomplete BELT_MDL_INFO response for {mdl}: {out}")
    out["place"] = int(out["place"])
    return out


def target(place, delta, max_place):
    """New slider position, kept inside 0..max_place. The firmware itself checks no limits, and a negative
    position would be stored as 0xFFFFFFxx, which it reads as 'not calibrated'. A slider the firmware already
    drove above max_place stays where it is on a tighten and can still be loosened."""
    if not isinstance(delta, int) or not 0 < abs(delta) <= MAX_STEP:
        raise ValueError(f"step must be a whole number within ±{MAX_STEP}")
    return min(max(place + delta, 0), max(place, max_place))


def zero_script(mdl, n):
    """One atomic script: step n units below position 0, then make that spot the new 0 (manual homing).

    Order matters. INFO first: CALI writes the load cell calibration back from memory, and after a Klipper
    restart memory holds 0xFFFFFFFF until INFO loads it, so CALI alone would erase the factory calibration.
    No INFO between MOVE and CALI: the negative position is stored as 0xFFFFFFxx, and a MOVE after re-reading
    that makes the firmware compute a huge move and crash on an undefined variable.
    """
    if not isinstance(n, int) or not 0 <= n <= MAX_STEP:
        raise ValueError(f"step must be a whole number within 0..{MAX_STEP}")
    move = [f"BELT_MDL_MOVE MDL_NAME={mdl} POS={-n}"] if n else []
    return "\n".join([f"BELT_MDL_INFO MDL_NAME={mdl}", *move, f"BELT_MDL_CALI MDL_NAME={mdl} DIR=0"])


class Belts:
    def __init__(self, url):
        self.m = Moonraker(url)
        self._state, self._read_at = None, 0
        self.lowered = dict.fromkeys(MODULES, 0)
        if (lowered := userdata.belt_zero_path()).exists():
            self.lowered.update(json.loads(lowered.read_text(encoding="utf-8")))

    def _gcode(self, script):
        if self.m.query("print_stats")["print_stats"]["state"] in ("printing", "paused"):
            raise ValueError("printer is printing")
        req = urllib.request.Request(self.m.url + "/printer/gcode/script?script=" + urllib.parse.quote(script),
                                     method="POST")
        try:
            urllib.request.urlopen(req, timeout=60).close()
        except urllib.error.HTTPError as e:  # Klipper command errors (key712..721) come back as HTTP 400
            raise ValueError(e.read().decode("utf-8", errors="replace")) from e

    def read(self, mdl):
        self._gcode(f"BELT_MDL_INFO MDL_NAME={mdl}")
        return parse_info(self.m._get("/server/gcode_store?count=60")["gcode_store"], mdl)

    def state(self):
        # One printer read per second, however many tabs poll: a read takes ~1 s and requests queue up behind it.
        if time.monotonic() - self._read_at > 1:
            self._state = {mdl: {**self.read(mdl), "max_place": MAX_PLACE, "lowered": self.lowered[mdl]}
                           for mdl in MODULES}
            for b in self._state.values():
                b["invalid"] = b["place"] >= INVALID
            self._read_at = time.monotonic()
        return self._state

    def move(self, mdl, delta):
        if mdl not in MODULES:
            raise ValueError(f"unknown module {mdl!r}")
        place = self.read(mdl)["place"]
        if place >= INVALID:
            raise ValueError(f"{mdl} position {place} is invalid (an interrupted zero move); use 'zero here' first")
        self._gcode(f"BELT_MDL_MOVE MDL_NAME={mdl} POS={target(place, delta, MAX_PLACE)}")
        self._read_at = 0
        return self.state()

    def lower_zero(self, mdl, n):
        """Step n units below 0 and re-zero there; n = 0 only re-zeroes (recovery from an invalid position)."""
        if mdl not in MODULES:
            raise ValueError(f"unknown module {mdl!r}")
        place = self.read(mdl)["place"]
        if n and place != 0:
            raise ValueError(f"{mdl} is at {place}; move it to 0 first")
        if not n and place < INVALID:
            raise ValueError(f"{mdl} position {place} is valid; nothing to recover")
        self._gcode(zero_script(mdl, n))
        self.lowered[mdl] += n
        userdata.belt_zero_path().parent.mkdir(parents=True, exist_ok=True)
        userdata.belt_zero_path().write_text(json.dumps(self.lowered), encoding="utf-8")
        self._read_at = 0
        return self.state()


PAGE = """<!doctype html><html lang="he" dir="rtl"><meta charset="utf-8"><title>k2tune – מתיחת רצועות</title>
<style>
body{font-family:system-ui;max-width:46em;margin:2em auto;padding:0 1em}
section{border:1px solid #8888;border-radius:8px;padding:1em;margin:1em 0}
.n{font-size:3em;font-variant-numeric:tabular-nums}
button{font-size:1.1em;min-width:3.5em;padding:.4em;margin:.15em}
button.z{border:2px solid #c60}
#err{color:#c00;white-space:pre-wrap} small{opacity:.7}
</style>
<h1>מתיחת רצועות</h1>
<p>שחרר מנועים (M84) והזז את ראש ההדפסה הלוך וחזור אחרי כל שינוי, אחרת הקריאה לא מאוזנת.
מינוס משחרר, פלוס מותח. צעד = יחידת מיקום של המותחן (כנראה 0.01 מ"מ).</p>
<p>"הורד אפס" מופיע במיקום 0: יורד עוד צעד ומגדיר את המקום החדש כ-0. הסתכל על המחליק;
עצור כשהסכום מפסיק לרדת או כשהמנוע מדלג.</p>
<div id="belts"></div><small id="stat">קורא…</small><div id="err"></div>
<script>
const names = {mdlx: "X (ימין)", mdly: "Y (שמאל)"}, steps = [-20, -5, -1, 1, 5, 20];
const err = document.getElementById("err"), stat = document.getElementById("stat");
async function call(path, body) {
  const r = await fetch(path, body && {method: "POST", headers: {"X-K2tune": "1"}, body: JSON.stringify(body)});
  const j = await r.json();
  if (!r.ok) throw new Error(j.error);
  return j;
}
// Below position 0 only "lower zero" moves: it steps down and makes the new spot 0, in one printer script.
function zeroButtons(m, b) {
  if (b.invalid) return `<button class="z" onclick="act('/zero','${m}',0)">אפס כאן (שחזור)</button>`;
  if (b.place !== 0) return "";
  return [5, 10, 20].map(n => `<button class="z" onclick="act('/zero','${m}',${n})">הורד אפס ${n}</button>`).join("");
}
function draw(s) {
  const sum = Object.values(s).reduce((t, b) => t + b.tension, 0);
  document.getElementById("belts").innerHTML = Object.entries(s).map(([m, b]) => `<section><h2>${names[m]}</h2>
    <div class="n">${b.tension.toFixed(1)} N</div>
    <small>ADC ${b.adc} · מיקום ${b.place} / ${b.max_place} · האפס הורד ${b.lowered} יחידות מאז הפעלת המונה</small><br>
    ${steps.map(d => `<button onclick="act('/move','${m}',${d})">${d > 0 ? "+" : ""}${d}</button>`).join("")}
    ${zeroButtons(m, b)}</section>`).join("") + `<p>סכום שתי הרצועות: <b>${sum.toFixed(1)} N</b></p>`;
}
let moving = false;
function show(s) { draw(s); err.textContent = ""; stat.textContent = "עודכן " + new Date().toLocaleTimeString(); }
async function act(path, mdl, n) {
  moving = true;
  document.querySelectorAll("button").forEach(b => b.disabled = true);
  stat.textContent = `מזיז ${names[mdl]}…`;
  try { show(await call(path, {mdl, n})); } catch (e) { err.textContent = e.message; }
  moving = false;
}
async function poll() {
  try { const s = await call("/state"); if (!moving) show(s); } catch (e) { err.textContent = e.message; }
  setTimeout(poll, 1000);
}
poll();
</script></html>"""


def serve(url):
    belts = Belts(url)

    class Handler(BaseHTTPRequestHandler):
        def _send(self, code, body, ctype="application/json"):
            data = body.encode() if isinstance(body, str) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _run(self, fn):
            try:
                self._send(200, fn())
            except (ValueError, KeyError, OSError) as e:
                self._send(400, {"error": str(e)})

        def do_GET(self):
            if self.path == "/":
                self._send(200, PAGE, "text/html")
            elif self.path == "/state":
                self._run(belts.state)
            else:
                self._send(404, {"error": "not found"})

        def do_POST(self):
            # The custom header forces a CORS preflight, which we never answer: other sites cannot move the belts.
            action = {"/move": belts.move, "/zero": belts.lower_zero}.get(self.path)
            if not action or self.headers.get("X-K2tune") != "1":
                return self._send(404, {"error": "not found"})
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            self._run(lambda: action(body["mdl"], body["n"]))

        def log_message(self, *args):  # one request per second would flood the terminal
            pass

    # Single-threaded on purpose: requests run one at a time, so a read never interleaves with a move.
    server = HTTPServer(("127.0.0.1", 0), Handler)  # port 0: the OS picks a free one
    address = f"http://127.0.0.1:{server.server_port}"
    print(f"belt screen: {address}  (Ctrl+C to stop)", flush=True)
    webbrowser.open(address)
    server.serve_forever()
