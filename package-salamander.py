#!/usr/bin/env python3
"""Build the Salamander Pocket release package (syltendo.salamander).

Usage:
    package-salamander.py <stage-dir> <platform-image.bin> <mra-dir> [out.zip]

<stage-dir> holds a working salam3-identity package tree
(Cores/syltendo.salam3, Assets/salam3, Presets/syltendo.salam3)
with the five .rom files in Assets/salam3/common. The output zip
is the same content under the salamander identity, without ROMs
(release) unless --with-roms is passed.

IMPORTANT: the bitstream is written as "bitstream.rbf_r".
Analogue's APF documentation caps cores[].filename in core.json
at 15 characters; "salamander.rbf_r" is 16 and PocketOS refuses
to launch the core ("can't find bitstream", confirmed on
hardware 2026-12-17). "bitstream.rbf_r" is exactly 15.
"""
import hashlib, json, shutil, sys, zipfile
from pathlib import Path

VERSIONS = ["Salamander (version D)", "Life Force (US)",
            "Life Force (Japan)"]
ALTERNATIVES = ["Salamander (version J)", "Salamander (Tecfri license)"]
BITSTREAM = "bitstream.rbf_r"  # 15 chars: APF maximum, see docstring
assert len(BITSTREAM) <= 15


def strip_button_layout(path):
    """Remove the Button Layout variable (id 20) if present.

    The layout bit dipsw[20] is fixed per version, not a user
    choice (Syl, 2026-12-20): 1 = 2-button (Salamander / Life
    Force US), 0 = 3-button (Life Force Japan: Power-up/Shot/
    Missile on IN1 bits 4/5/6). APF has no hidden interact
    element -- "enabled": false still shows, greyed, like the
    jtframe Default word -- so the entry is dropped entirely
    and the bit is delivered without a menu entry:
    - 2-button versions: no variable covers bit 20, and
      PocketOS composes the DIP word from all-ones, so the
      bit stays 1.
    - Life Force (Japan) presets: the Fast Mode variable's
      mask also covers bit 20 and both its option values
      leave it 0 (see add_fast), so the bit is driven low
      by a real persisted variable. Player 1 is, Turbo
      Shot+Missile and Service Mode also cover bit 20 with
      the per-version value (0 Japan, 1 elsewhere), so the
      layout is re-asserted by variables after Fast Mode in
      menu order even if one write is dropped (Syl hardware
      report 2026-12-21: Turbo On + X spent the power-up
      meter, the signature of the 2-button layout reaching
      Life Force (Japan), where Shot lands on the Power-up
      bit).
    This frees one Core Settings slot in every entry."""
    d = json.loads(path.read_text())
    vs = [v for v in d["interact"]["variables"] if v.get("id") != 20]
    d["interact"]["variables"] = vs
    path.write_text(json.dumps(d, indent="\t") + "\n")


def _add_list_var(path, var_id, name, mask, options, after_id, defaultval=0, persist=True):
    """Insert/replace a list variable driving dipsw bits
    at 0xFA000000, right after the variable with id `after_id`
    (before Default id 1015 when the anchor is missing).
    Formatting mirrors the anchor variable already in the file
    (core interact.json pads hex values and has no "value" field;
    presets use short hex and carry "value": 0). `options` is a
    list of (option name, dipsw word value) pairs."""
    d = json.loads(path.read_text())
    vs = [v for v in d["interact"]["variables"] if v.get("id") != var_id]
    anchor = next((v for v in vs if v.get("id") == after_id), None)
    sample = anchor or (vs[0] if vs else None)
    padded = bool(sample and sample.get("options")
                  and len(sample["options"][0]["value"]) > 8)
    var = {"name": name, "id": var_id, "type": "list", "enabled": True,
           "persist": persist,
           "address": sample["address"] if sample else "0xFA000000",
           "defaultval": defaultval, "mask": mask,
           "options": [{"name": opt_name,
                        "value": f"0x{value:08X}" if padded else f"0x{value:X}"}
                       for opt_name, value in options]}
    if sample is None or "value" in sample:
        var["value"] = 0
    if anchor is not None:
        idx = vs.index(anchor) + 1
    else:
        idx = next((i for i, v in enumerate(vs) if v.get("id") == 1015),
                   len(vs))
    vs.insert(idx, var)
    d["interact"]["variables"] = vs
    path.write_text(json.dumps(d, indent="\t") + "\n")


def add_fast(path, japan=False):
    """Fast Mode variable (id 21) drives dipsw[21], ACTIVE-HIGH:
    1 = On (main CPU at 1.75x, 16.128 MHz -- see jtsala_gx400_cen),
    0 = Off (stock 9.216 MHz). Active-high so every existing
    default word (0x1742ff etc.) already means Off. Persistent,
    default Off. It must be a real persisted variable, not just
    a preset Default word bit.

    In the Life Force (Japan) presets the mask also covers
    dipsw[20], the fixed 3-button layout bit: both option
    values leave it 0, so Fast Mode drives it low with no
    Button Layout menu entry (see strip_button_layout)."""
    mask = "0xFFCFFFFF" if japan else "0xFFDFFFFF"
    _add_list_var(path, 21, "Fast Mode", mask,
                  [("Off", 0), ("On", 0x200000)], after_id=20)


STAGE_NAMES = ["1 Bionic Germ", "2 Meteorite Space",
               "3 Burning Chaos", "4 Volcano Area",
               "5 Asteroid Hell", "6 Fortress Zone"]
# Life Force (Japan) renamed the stages after the body it is set
# inside; longest label is exactly APF's 23-char option limit.
STAGE_NAMES_JAPAN = ["1 Stomach Muscle Zone", "2 Kidney Zone",
                     "3 Stomach Inner Chamber", "4 Liver Zone",
                     "5 Lung Zone", "6 Brain Area"]
assert all(len(n) <= 23 for n in STAGE_NAMES + STAGE_NAMES_JAPAN)


def add_start_stage(path, japan=False):
    """Start Stage variable (id 22) drives dipsw[24:22],
    ACTIVE-HIGH: 0 = stage 1 .. 5 = stage 6 (see the
    substitution in jtsala_main). Active-high so every existing
    default word already means stage 1. Non-persistent
    (Syl, 2026-12-21): every launch starts back at stage 1.
    Placed right after Fast Mode (id 21) in the core
    interact.json and every preset, before Default (id 1015)."""
    names = STAGE_NAMES_JAPAN if japan else STAGE_NAMES
    _add_list_var(path, 22, "Start Stage", "0xFE3FFFFF",
                  [(name, stage << 22) for stage, name in enumerate(names)],
                  after_id=21, persist=False)


def add_loop(path):
    """Start Loop variable (id 23) drives dipsw[26:25],
    ACTIVE-HIGH: 0 = loop 1 .. 3 = loop 4 (see the substitution
    in jtsala_main). Active-high so every existing default word
    already means loop 1. Non-persistent (Syl, 2026-12-21):
    every launch starts back at loop 1. Placed right after
    Start Stage (id 22) in the core interact.json
    and every preset, before Default (id 1015)."""
    _add_list_var(path, 23, "Start Loop", "0xF9FFFFFF",
                  [(str(loop), (loop - 1) << 25) for loop in range(1, 5)],
                  after_id=22, persist=False)


def add_ship(path, japan=False):
    """Player 1 is variable (id 24) drives dipsw[27],
    ACTIVE-LOW: 1 = Vic Viper (stock, pad 1 is player 1),
    0 = Lord British (HDL swaps the pads whole -- joystick,
    coin, start -- so pad 1 coins/starts/drives player 2 and
    the game gives it the red ship, right-side HUD and, on
    Life Force (Japan), the Lord British power-up bar order).
    Active-low so an uncovered bit (PocketOS composes from
    all-ones) can never swap by accident. Persistent, default
    Vic Viper, placed right after Start Loop (id 23)."""
    layout = 0 if japan else 0x100000
    _add_list_var(path, 24, "Player 1 is", "0xF6EFFFFF",
                  [("Vic Viper", 0x8000000 | layout),
                   ("Lord British", layout)],
                  after_id=23)


def add_turbo(path, japan=False):
    """Turbo Shot+Missile variable (id 25) drives dipsw[28],
    ACTIVE-LOW: 1 = Off (stock steady fire), 0 = On (held
    Shot and/or Missile pulsed about 12 times a second;
    Power-up never pulsed). Active-low so an uncovered bit
    (PocketOS composes from all-ones) can never enable turbo
    by accident. Persistent, default Off, placed right after
    Player 1 is (id 24). Syl chose a menu Off/On over the
    dedicated R button on 2026-12-21."""
    layout = 0 if japan else 0x100000
    _add_list_var(path, 25, "Turbo Shot+Missile", "0xEFEFFFFF",
                  [("Off", 0x10000000 | layout), ("On", layout)],
                  after_id=24)


def add_service_layout(path, japan=False):
    """Make the last menu variable, Service Mode, also cover
    the fixed layout bit dipsw[20] with the per-version value
    (0 = 3-button Life Force (Japan), 1 = 2-button elsewhere).
    Fast Mode, Player 1 is and Turbo Shot+Missile already do;
    Service Mode is applied last in menu order, so the layout
    is re-asserted even if an earlier write is dropped."""
    layout = 0 if japan else 0x100000
    d = json.loads(path.read_text())
    for v in d["interact"]["variables"]:
        if v.get("name") == "Service Mode":
            v["mask"] = f"0x{int(v['mask'], 16) & ~0x100000:08X}"
            for o in v.get("options", []):
                o["value"] = f"0x{int(o['value'], 16) | layout:X}"
    path.write_text(json.dumps(d, indent="\t") + "\n")


def make_checkboxes(path):
    """Demo Sounds / Flip Screen / Service Mode as checkboxes,
    aligned on Gradius (Syl, 2026-12-21). The three DIP bits are
    active-low: list "On" wrote 0 for the bit, "Off" wrote the
    bit. A check variable writes `value` when checked and
    `value_off` when unchecked, so checked = On, unchecked = Off,
    with mask and both values carried over untouched -- Service
    Mode keeps the fixed layout bit dipsw[20] in its mask and
    values (see add_service_layout), per version. Defaults stay
    stock: Demo Sounds checked (On), Flip Screen and Service
    Mode unchecked (Off), all persistent. Saved settings migrate
    by flipping val (list index 0=On -> check 1, 1=Off -> 0)."""
    defaults = {"Demo Sounds": 1, "Flip Screen": 0, "Service Mode": 0}
    d = json.loads(path.read_text())
    for i, v in enumerate(d["interact"]["variables"]):
        if v["name"] not in defaults:
            continue
        assert v["type"] == "list", (path, v)
        opts = {o["name"]: int(o["value"], 16) for o in v["options"]}
        assert set(opts) == {"On", "Off"}, (path, v)
        assert v["defaultval"] == 1 - defaults[v["name"]], (path, v)
        d["interact"]["variables"][i] = {
            "name": v["name"], "id": v["id"], "type": "check",
            "enabled": v.get("enabled", True),
            "persist": v.get("persist", True),
            "address": v["address"],
            "defaultval": defaults[v["name"]],
            "value": opts["On"], "value_off": opts["Off"],
            "mask": v["mask"]}
    path.write_text(json.dumps(d, indent="\t") + "\n")


def normalize_input(path, japan=False):
    """Normalize an input.json to the stock buttons (no Turbo
    button: Turbo Shot+Missile is a Core Settings option).
    Shot/Missile/Shot+Missile everywhere, Power-up only on
    Life Force (Japan), then Coin (id 4) and Start (id 5)
    with their established ids and keys."""
    d = json.loads(path.read_text())
    mappings = [
        {"id": 0, "name": "Shot", "key": "pad_btn_b"},
        {"id": 1, "name": "Missile", "key": "pad_btn_a"},
        {"id": 2, "name": "Shot+Missile", "key": "pad_btn_x"},
    ]
    if japan:
        mappings.append({"id": 3, "name": "Power-up", "key": "pad_btn_y"})
    mappings += [
        {"id": 4, "name": "Coin", "key": "pad_btn_select"},
        {"id": 5, "name": "Start", "key": "pad_btn_start"},
    ]
    d["input"]["controllers"][0]["mappings"] = mappings
    path.write_text(dump(d))


def set_button_map(path):
    """Write the four-button Pocket selector map into an instance.

    The instance memory write at 0xfc000000 carries six nibbles,
    one per core button; selectors 0-5 are physical A/B/X/Y/L/R
    and F disables a button. Shot/Missile/Shot+Missile/Power-up
    keep B/A/X/Y (1/0/2/3); the fifth/sixth nibbles stay F
    (Turbo Shot+Missile is a menu option, not a button):
    0xFF3201."""
    d = json.loads(path.read_text())
    writes = d["instance"]["memory_writes"]
    for w in writes:
        if int(w["address"], 16) == 0xFC000000:
            assert int(w["data"], 16) in (0xFF3201, 0xF53201), (path, w)
            w["data"] = "0xFF3201"
            break
    else:
        writes.append({"address": "0xfc000000", "data": "0xFF3201"})
    path.write_text(dump(d))


MENU_ORDER = ["Coinage", "Coin A", "Coin B",
              "Coin Slot(s)", "Difficulty", "Fast Mode", "Start Stage", "Start Loop",
              "Player 1 is", "Turbo Shot+Missile",
              "Lives", "Max Credit(s)", "Bonus Life", "Demo Sounds",
              "Cabinet", "Flip Screen",
              "Service Mode"]

def order_menu(path):
    """Syl's Core Settings order (2026-12-20), after the system
    Controls and Load Game entries PocketOS puts first. Also drop
    the grey jtframe Default word (id 1015): every useful bit is
    covered by a real variable, and the uncovered bits (unused
    IN0[6] and bits 29-31, which the HDL ignores) must stay 1,
    which is exactly what PocketOS composes for an uncovered bit.
    Life Force (Japan) substitutes Coin A / Coin B / Bonus Life
    for Coinage / Max Credit(s) in the same slots."""
    d = json.loads(path.read_text())
    vs = [v for v in d["interact"]["variables"]
          if v.get("id") not in (1015, 20)]
    vs.sort(key=lambda v: MENU_ORDER.index(v["name"])
            if v["name"] in MENU_ORDER else len(MENU_ORDER))
    d["interact"]["variables"] = vs
    path.write_text(json.dumps(d, indent="\t") + "\n")

def dump(o):
    return json.dumps(o, indent="\t") + "\n"

def main(argv):
    with_roms = "--with-roms" in argv
    args = [a for a in argv[1:] if not a.startswith("--")]
    if len(args) < 3:
        print(__doc__)
        return 2
    src, img, mra_dir = Path(args[0]), Path(args[1]), Path(args[2])
    out = Path(args[3]) if len(args) > 3 else Path("salamander-pocket-v0.1.3-candidate.zip")
    stage = out.parent / (out.stem + "-stage")
    if stage.exists():
        shutil.rmtree(stage)

    # Core
    core = stage / "Cores/syltendo.salamander"
    core.mkdir(parents=True)
    for p in (src / "Cores/syltendo.salam3").iterdir():
        if p.suffix == ".rbf_r" or p.name.endswith(".rbf_r"):
            shutil.copyfile(p, core / BITSTREAM)
        elif p.name != "core.json":
            shutil.copyfile(p, core / p.name)
    # Author icon: syltendo signature (36x36, column-major,
    # inverted-luminance uint16), same icon.bin as Gradius/Quarth.
    # The salam3 stage tree carries the inherited Jotego icon --
    # never ship that one.
    shutil.copyfile(Path(__file__).parent / "icon.bin", core / "icon.bin")
    # PocketOS menu reads "Load <slot name>": Game, not Arcade Game
    _dj = core / "data.json"
    _d = json.loads(_dj.read_text())
    for _slot in _d["data"]["data_slots"]:
        if _slot["name"] == "Arcade Game":
            _slot["name"] = "Game"
    _dj.write_text(dump(_d))
    # Core input: stock buttons only (Turbo Shot+Missile is a
    # menu option). The core-level file lists Power-up too, as
    # before; presets below omit it except on Life Force (Japan).
    normalize_input(core / "input.json", japan=True)
    # Core Settings: Fast Mode (id 21), Start Stage (id 22),
    # Start Loop (id 23), reordered by order_menu below. No
    # Button Layout entry anywhere (fixed per version, see
    # strip_button_layout); order_menu strips id 20 if the
    # stage tree still carries it.
    core_interact = core / "interact.json"
    add_fast(core_interact)
    add_start_stage(core_interact)
    add_loop(core_interact)
    add_ship(core_interact)
    add_turbo(core_interact)
    add_service_layout(core_interact)
    make_checkboxes(core_interact)
    core_json = {"core": {
        "magic": "APF_VER_1",
        "metadata": {
            "platform_ids": ["salamander"],
            "shortname": "salamander",
            "description": "Salamander and Life Force for the Analogue Pocket — Konami GX587 arcade hardware (1986), a new jtframe core based on the GX400-Friends work. Beta.",
            "author": "syltendo",
            "url": "https://github.com/syltendo/openfpga-salamander",
            "version": "0.1.3",
            "date_release": "2026-12-21",
        },
        "framework": {
            "target_product": "Analogue Pocket",
            "version_required": "1.1",
            "sleep_supported": False,
            "dock": {"supported": True, "analog_output": False},
            "hardware": {"link_port": False, "cartridge_adapter": 0},
        },
        "cores": [{"name": "salamander", "id": 0, "filename": BITSTREAM}],
    }}
    (core / "core.json").write_text(dump(core_json))
    (core / "info.txt").write_text(
        "Salamander for Analogue Pocket\n\n"
        "Konami's Salamander (1986), known as Life Force in some regions,\n"
        "running on the original GX587 hardware. Two players at once.\n\n"
        "A new jtframe core based on the GX400-Friends team's work, built\n"
        "on Jotego's jtframe framework. Ported to the Pocket by syltendo.\n\n"
        "* Five versions: Salamander (version D), Life Force (US) and\n"
        "  Life Force (Japan) in the main menu; Salamander (version J) and\n"
        "  Salamander (Tecfri license) under Alternatives\n"
        "* Build the .rom files from your own MAME sets using the MRA files\n"
        "  in Assets/salamander/syltendo.salamander, then place the .rom files in Assets/salamander/common\n"
        "* Shot on B, Missile on A, Shot+Missile on X, Coin on Select,\n"
        "  Start on Start; Life Force (Japan) also has Power-up on Y\n"
        "* Turbo Shot+Missile in Core Settings (Off by default): On pulses\n"
        "  held Shot and Missile about 12 times a second. Power-up is\n"
        "  never pulsed, and firing with X never activates it, but\n"
        "  pressing Y while holding X still does\n"
        "* DIP switches in Core Settings (the game has no Free Play)\n"
        "* Fast Mode in Core Settings (Off by default): On runs the main CPU\n"
        "  at 1.75x to reduce slowdown; game speed and music stay stock\n"
        "* Start Stage (stages shown by name) and Start Loop (1-4)\n"
        "  in Core Settings: a new game starts at the selected stage\n"
        "  and loop. Life Force (Japan) shows its own stage names.\n"
        "  Start Stage\n"
        "  and Start Loop are not saved: both reset to 1 every time you\n"
        "  launch the core\n"
        "* Player 1 is (Vic Viper / Lord British) in Core Settings:\n"
        "  Lord British starts you on the player 2 side\n\n"
        "Version 0.1.3 (beta)\n")

    # Platform
    plat = stage / "Platforms"
    (plat / "_images").mkdir(parents=True)
    (plat / "salamander.json").write_text(dump({"platform": {
        "category": "Arcade", "name": "Salamander", "year": 1986,
        "manufacturer": "Konami"}}))
    shutil.copyfile(img, plat / "_images/salamander.bin")

    # Assets + presets
    common = stage / "Assets/salamander/common"
    common.mkdir(parents=True)
    inst = stage / "Assets/salamander/syltendo.salamander"
    inst.mkdir(parents=True)
    pin = stage / "Presets/syltendo.salamander/Input/salamander/syltendo.salamander"
    pia = stage / "Presets/syltendo.salamander/Interact/salamander/syltendo.salamander"
    pin.mkdir(parents=True)
    pia.mkdir(parents=True)
    (inst / "_alternatives").mkdir()
    (pin / "_alternatives").mkdir()
    (pia / "_alternatives").mkdir()
    if with_roms:
        for p in (src / "Assets/salam3/common").iterdir():
            if p.suffix == ".rom":
                shutil.copyfile(p, common / p.name)
    for name in VERSIONS + ALTERNATIVES:
        sub = "_alternatives/" if name in ALTERNATIVES else ""
        src_name = name.replace("Life Force", "Lifeforce")  # salam3 source names
        shutil.copyfile(src / f"Assets/salam3/syltendo.salam3/{src_name}.json",
                        inst / f"{sub}{name}.json")
        shutil.copyfile(src / f"Presets/syltendo.salam3/Input/salam3/syltendo.salam3/{src_name}.json",
                        pin / f"{sub}{name}.json")
        shutil.copyfile(src / f"Presets/syltendo.salam3/Interact/salam3/syltendo.salam3/{src_name}.json",
                        pia / f"{sub}{name}.json")
        normalize_input(pin / f"{sub}{name}.json",
                             japan="Japan" in name)
        set_button_map(inst / f"{sub}{name}.json")
        add_fast(pia / f"{sub}{name}.json", japan="Japan" in name)
        add_start_stage(pia / f"{sub}{name}.json", japan="Japan" in name)
        add_loop(pia / f"{sub}{name}.json")
        add_ship(pia / f"{sub}{name}.json", japan="Japan" in name)
        add_turbo(pia / f"{sub}{name}.json", japan="Japan" in name)
        add_service_layout(pia / f"{sub}{name}.json",
                           japan="Japan" in name)
        make_checkboxes(pia / f"{sub}{name}.json")
        mra = mra_dir / f"{src_name}.mra"
        if not mra.exists():
            mra = mra_dir / "_alternatives/_Salamander" / f"{src_name}.mra"
        # MRAs go beside the instance JSONs (mirroring
        # _alternatives/), NEVER in Assets/salamander/common --
        # updaters use common/ for auto ROM building, and the
        # assembled .rom files belong there instead. Release zips
        # ship no ROMs (Syl's ruling; MRAs suffice).
        # Turbo Shot+Missile is a menu option, not a button:
        # strip it from the MRA button list if the source MRA
        # still carries the retired R button.
        (inst / f"{sub}{name}.mra").write_text(
            mra.read_text().replace("Lifeforce", "Life Force")
            .replace(",Turbo Shot+Missile", "")
            .replace(",R,Start,Select", ",Start,Select")
            .replace('count="5"', 'count="4"'))

    # Menu order + no grey Default entry, core and every preset.
    for _p in [core_interact] + sorted(pia.rglob("*.json")):
        order_menu(_p)

    # Minify interact JSONs: PocketOS rejected/ignored the
    # tab-indented Life Force (Japan) preset (7766 bytes, generic
    # menu fallback, 2026-12-21); minified it is 4877 bytes.
    for _p in [core_interact] + sorted(pia.rglob("*.json")):
        _d = json.loads(_p.read_text())
        _p.write_text(json.dumps(_d, separators=(",", ":")) + "\n")

    # Package assertions (release rules, Syl 2026-12-18): five MRAs
    # beside their instance JSONs, none in common/, zero .rom in a
    # release zip, syltendo signature icon, Fast Mode/Start
    # Stage/Start Loop/Player 1 is/Turbo Shot+Missile (ids 21-25) in Syl menu order, no Default
    # and no Button Layout entry (id 20, fixed per version)
    # in core + all five presets, with stock defaults (Fast Mode Off,
    # stage 1, loop 1, Vic Viper, Turbo Off) and preset Default words keeping
    # bits 22-26 clear so they still mean stage 1 / loop 1.
    for name in VERSIONS + ALTERNATIVES:
        sub = "_alternatives/" if name in ALTERNATIVES else ""
        assert (inst / f"{sub}{name}.mra").exists(), f"MRA missing: {name}"
        assert (inst / f"{sub}{name}.json").exists(), f"instance missing: {name}"
        assert not (common / f"{name}.mra").exists(), f"MRA in common: {name}"
        inst_d = json.loads((inst / f"{sub}{name}.json").read_text())
        maps = [w["data"] for w in inst_d["instance"]["memory_writes"]
                if int(w["address"], 16) == 0xFC000000]
        assert maps == ["0xFF3201"], (name, maps)
    if not with_roms:
        roms = [p for p in stage.rglob("*.rom")]
        assert not roms, f"release zip must ship no ROMs: {roms}"
    icon_md5 = hashlib.md5((core / "icon.bin").read_bytes()).hexdigest()
    assert icon_md5 == "eefa2ff7b4da47e7f94daf68db2f2d26", icon_md5
    for pia_path in [core_interact] + [
            pia / f"{'_alternatives/' if n in ALTERNATIVES else ''}{n}.json"
            for n in VERSIONS + ALTERNATIVES]:
        vs = json.loads(pia_path.read_text())["interact"]["variables"]
        ids = [v.get("id") for v in vs]
        assert 1015 not in ids, pia_path  # no grey Default entry
        assert 20 not in ids, pia_path  # no Button Layout entry
        names = [v["name"] for v in vs]
        assert names == sorted(names, key=MENU_ORDER.index), pia_path
        # Fixed layout bit 20: Japan options never set it;
        # elsewhere only Player 1 is / Turbo / Service Mode
        # options set it (2-button re-assertion, see
        # add_service_layout).
        japan_entry = "Japan" in pia_path.name
        for v in vs:
            values = [int(o["value"], 16) for o in v.get("options", [])]
            if v["type"] == "check":
                values = [v["value"], v["value_off"]]
            for value in values:
                if japan_entry:
                    assert not value & 0x100000, pia_path
                elif v["name"] in ("Player 1 is", "Turbo Shot+Missile",
                                   "Service Mode"):
                    assert value & 0x100000, pia_path
                    assert not int(v["mask"], 16) & 0x100000, pia_path
        # Demo Sounds / Flip Screen / Service Mode are checkboxes
        # (aligned on Gradius), persistent, stock defaults:
        # Demo Sounds checked (On), Flip/Service unchecked (Off).
        for var_name, checked, bit in [("Demo Sounds", 1, 0x8000),
                                       ("Flip Screen", 0, 0x10000),
                                       ("Service Mode", 0, 0x40000)]:
            var = next(v for v in vs if v["name"] == var_name)
            layout = 0x100000 if var_name == "Service Mode" else 0
            if japan_entry:
                layout = 0
            assert var["type"] == "check" and var["persist"] is True
            assert var["defaultval"] == checked, (pia_path, var)
            assert var["value"] == layout, (pia_path, var)
            assert var["value_off"] == bit | layout, (pia_path, var)
            # Service Mode mask also clears layout bit20 on Japan
            # (value 0 drives 3-button); elsewhere layout=bit20.
            mask_bits = bit | (0x100000 if var_name == "Service Mode" else 0)
            assert int(var["mask"], 16) == \
                0xFFFFFFFF & ~mask_bits, (pia_path, var)
        japan = "Japan" in pia_path.name
        for var_id, var_name, mask, opt_names, opt_values, persist in [
                (21, "Fast Mode",
                 "0xFFCFFFFF" if japan else "0xFFDFFFFF",
                 ["Off", "On"], [0, 0x200000], True),
                (22, "Start Stage", "0xFE3FFFFF",
                 STAGE_NAMES_JAPAN if japan else STAGE_NAMES,
                 [0, 0x400000, 0x800000, 0xC00000, 0x1000000, 0x1400000], False),
                (23, "Start Loop", "0xF9FFFFFF",
                 ["1", "2", "3", "4"],
                 [0, 0x2000000, 0x4000000, 0x6000000], False),
                (24, "Player 1 is", "0xF6EFFFFF",
                 ["Vic Viper", "Lord British"],
                 [0x8000000 | (0 if japan else 0x100000),
                  0 if japan else 0x100000], True),
                (25, "Turbo Shot+Missile", "0xEFEFFFFF",
                 ["Off", "On"],
                 [0x10000000 | (0 if japan else 0x100000),
                  0 if japan else 0x100000], True)]:
            var = next(v for v in vs if v.get("id") == var_id)
            assert var["name"] == var_name and var["persist"] is persist
            assert var["defaultval"] == 0  # stock: Off / stage 1 / loop 1
            assert var["mask"] == mask
            assert int(var["address"], 16) == 0xFA000000
            assert [o["name"] for o in var["options"]] == opt_names
            assert [int(o["value"], 16) for o in var["options"]] == opt_values

    for input_path, japan in [(core / "input.json", True)] + [
            (pin / f"{'_alternatives/' if n in ALTERNATIVES else ''}{n}.json",
             "Japan" in n) for n in VERSIONS + ALTERNATIVES]:
        mappings = json.loads(input_path.read_text())[
            "input"]["controllers"][0]["mappings"]
        by_name = {m["name"]: m for m in mappings}
        assert "Turbo Shot+Missile" not in by_name, input_path
        assert by_name["Coin"]["id"] == 4 and by_name["Start"]["id"] == 5
        assert ("Power-up" in by_name) is japan, input_path
        assert len(mappings) == (6 if japan else 5), input_path

    rbf = core / BITSTREAM
    print(f"bitstream {rbf.stat().st_size} B md5 {hashlib.md5(rbf.read_bytes()).hexdigest()}")
    if out.exists():
        out.unlink()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(stage.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(stage))
    print(f"zip {out} {out.stat().st_size} B")
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv))
