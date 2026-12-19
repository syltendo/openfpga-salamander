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
# Dedicated Sound Test menu entries: (entry name, base version whose
# instance/presets/MRA they mirror, in _alternatives/). The Salamander
# entry sits in the main menu; Life Force (Japan) has its own stage
# themes, so it gets an entry under Alternatives. Their presets set
# dipsw[31] (Sound Test Mode, id 25) and default the Sound Test track
# to Power of Anger: D-pad changes track instantly, B plays/stops.
SOUND_TEST_ENTRIES = [("Salamander Sound Test", "Salamander (version D)", False),
                      ("Life Force (Japan) Sound Test", "Life Force (Japan)", True)]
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
      by a real persisted variable -- the same mechanism
      that drives Sound Test Mode bit 31 low in the
      dedicated entries. No other variable's options set
      bit 20, so nothing can raise it back.
    This frees one Core Settings slot in every entry."""
    d = json.loads(path.read_text())
    vs = [v for v in d["interact"]["variables"] if v.get("id") != 20]
    d["interact"]["variables"] = vs
    path.write_text(json.dumps(d, indent="\t") + "\n")


def _add_list_var(path, var_id, name, mask, options, after_id, defaultval=0):
    """Insert/replace a persisted list variable driving dipsw bits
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
           "persist": True,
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
    1 = On (main CPU at 1.5x, 13.824 MHz -- see jtsala_gx400_cen),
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


def add_start_stage(path):
    """Start Stage variable (id 22) drives dipsw[24:22],
    ACTIVE-HIGH: 0 = stage 1 .. 5 = stage 6 (see the
    substitution in jtsala_main). Active-high so every existing
    default word already means stage 1. Persistent, default
    stage 1, placed right after Fast Mode (id 21) in the core
    interact.json and every preset, before Default (id 1015)."""
    _add_list_var(path, 22, "Start Stage", "0xFE3FFFFF",
                  [(str(stage), (stage - 1) << 22) for stage in range(1, 7)],
                  after_id=21)


def add_loop(path):
    """Start Loop variable (id 23) drives dipsw[26:25],
    ACTIVE-HIGH: 0 = loop 1 .. 3 = loop 4 (see the substitution
    in jtsala_main). Active-high so every existing default word
    already means loop 1. Persistent, default loop 1, placed
    right after Start Stage (id 22) in the core interact.json
    and every preset, before Default (id 1015)."""
    _add_list_var(path, 23, "Start Loop", "0xF9FFFFFF",
                  [(str(loop), (loop - 1) << 25) for loop in range(1, 5)],
                  after_id=22)


SOUND_TEST_SALAMANDER = ["Off", "Power of Anger", "Fly High",
    "Planet Ratis", "Starfield", "Burn the Wind", "Destroy Them All",
    "Poison of Snake", "Peace Again", "Crystal Forever"]
SOUND_TEST_LFJ = ["Off", "Power of Anger", "Thunderbolt",
    "Planet Ratis", "Slash Fighter", "Combat", "Destroy Them All",
    "Poison of Snake", "Crystal Forever"]  # values 0-7 then 9

def add_sound_test(path, japan=False, default=0):
    """Sound Test starting-track variable (id 24) drives
    dipsw[30:27]: 1-9 = first track of a dedicated Sound Test
    entry (codes mapped in simulation). ONLY the two Sound
    Test entry presets carry it -- normal entries and the core
    interact.json must not, so there is no Sound Test setting
    in normal play (Syl, 2026-12-19). Life Force (Japan) has
    its own stage 2/4/5 themes and no mapped Peace Again, so
    its preset lists Thunderbolt / Slash Fighter / Combat and
    skips value 8."""
    if japan:
        options = [(name, (i if i < 8 else 9) << 27)
                   for i, name in enumerate(SOUND_TEST_LFJ)]
    else:
        options = [(name, i << 27)
                   for i, name in enumerate(SOUND_TEST_SALAMANDER)]
    _add_list_var(path, 24, "Sound Test", "0x87FFFFFF",
                  options, after_id=23, defaultval=default)


def add_sound_test_mode(path):
    """Sound Test Mode variable (id 25) drives dipsw[31],
    ACTIVE-LOW: 0 = dedicated Sound Test entry (black track
    list, D-pad select, B play/stop, coin/start blocked --
    see jtsala_soundtest), 1 = normal play. Only the two
    Sound Test entry presets carry it, default On. The
    polarity is load-bearing: PocketOS composes the DIP word
    from the interact variables starting from all-ones, so a
    bit no variable covers stays 1. Normal entries carry no
    id 25, so bit 31 stays 1 there = normal play. With
    active-high polarity the uncovered bit read as Sound
    Test mode in every entry and coin/start were blocked in
    normal play (hardware 2026-12-19)."""
    _add_list_var(path, 25, "Sound Test Mode", "0x7FFFFFFF",
                  [("Off", 0x80000000), ("On", 0)], after_id=24,
                  defaultval=1)


MENU_ORDER = ["Fast Mode", "Coinage", "Coin A", "Coin B",
              "Coin Slot(s)", "Difficulty", "Start Stage", "Start Loop",
              "Lives", "Max Credit(s)", "Bonus Life", "Demo Sounds",
              "Cabinet", "Flip Screen", "Sound Test",
              "Sound Test Mode", "Service Mode"]

def order_menu(path):
    """Syl's Core Settings order (2026-12-20), after the system
    Controls and Load Game entries PocketOS puts first. Also drop
    the grey jtframe Default word (id 1015): every useful bit is
    covered by a real variable, and the uncovered bits (unused
    IN0[6], Sound Test track/mode in normal entries) must stay 1,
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
    out = Path(args[3]) if len(args) > 3 else Path("salamander-pocket-v0.1.1-release.zip")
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
    # Core Settings: Fast Mode (id 21), Start Stage (id 22),
    # Start Loop (id 23), reordered by order_menu below. No
    # Button Layout entry anywhere (fixed per version, see
    # strip_button_layout); order_menu strips id 20 if the
    # stage tree still carries it.
    core_interact = core / "interact.json"
    add_fast(core_interact)
    add_start_stage(core_interact)
    add_loop(core_interact)
    core_json = {"core": {
        "magic": "APF_VER_1",
        "metadata": {
            "platform_ids": ["salamander"],
            "shortname": "salamander",
            "description": "Salamander and Life Force for the Analogue Pocket — Konami GX587 arcade hardware (1986), a new jtframe core based on the GX400-Friends work. Beta.",
            "author": "syltendo",
            "url": "https://github.com/syltendo/openfpga-salamander",
            "version": "0.1.1",
            "date_release": "2026-12-19",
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
        "* DIP switches in Core Settings (the game has no Free Play)\n"
        "* Fast Mode in Core Settings (Off by default): On runs the main CPU\n"
        "  at 1.5x to reduce slowdown; game speed and music stay stock\n"
        "* Start Stage (1-6) and Start Loop (1-4) in Core Settings:\n"
        "  a new game starts at the selected stage and loop\n"
        "* Salamander Sound Test entry (Life Force (Japan) Sound Test\n"
        "  under Alternatives): black music-selection screen,\n"
        "  D-pad chooses a track, B plays/stops\n\n"
        "Version 0.1.1 (beta)\n")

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
        add_fast(pia / f"{sub}{name}.json", japan="Japan" in name)
        add_start_stage(pia / f"{sub}{name}.json")
        add_loop(pia / f"{sub}{name}.json")
        mra = mra_dir / f"{src_name}.mra"
        if not mra.exists():
            mra = mra_dir / "_alternatives/_Salamander" / f"{src_name}.mra"
        # MRAs go beside the instance JSONs (mirroring
        # _alternatives/), NEVER in Assets/salamander/common --
        # updaters use common/ for auto ROM building, and the
        # assembled .rom files belong there instead. Release zips
        # ship no ROMs (Syl's ruling; MRAs suffice).
        (inst / f"{sub}{name}.mra").write_text(
            mra.read_text().replace("Lifeforce", "Life Force"))

    for name, base, in_alt in SOUND_TEST_ENTRIES:
        sub = "_alternatives/" if in_alt else ""
        src_name = base.replace("Life Force", "Lifeforce")
        base_sub = "_alternatives/" if base in ALTERNATIVES else ""
        # Instance/input/interact mirror the base version; the
        # source tree may file Life Force under _alternatives/.
        for kind, dst_dir in [("Assets", inst), ("Input", pin),
                              ("Interact", pia)]:
            if kind == "Assets":
                src_file = src / f"Assets/salam3/syltendo.salam3/{src_name}.json"
                if not src_file.exists():
                    src_file = src / f"Assets/salam3/syltendo.salam3/_alternatives/{src_name}.json"
            else:
                src_file = src / f"Presets/syltendo.salam3/{kind}/salam3/syltendo.salam3/{src_name}.json"
                if not src_file.exists():
                    src_file = src / f"Presets/syltendo.salam3/{kind}/salam3/syltendo.salam3/_alternatives/{src_name}.json"
            shutil.copyfile(src_file, dst_dir / f"{sub}{name}.json")
        add_fast(pia / f"{sub}{name}.json", japan="Japan" in name)
        add_start_stage(pia / f"{sub}{name}.json")
        add_loop(pia / f"{sub}{name}.json")
        add_sound_test(pia / f"{sub}{name}.json",
                       japan="Japan" in name, default=1)
        add_sound_test_mode(pia / f"{sub}{name}.json")
        mra = mra_dir / f"{src_name}.mra"
        if not mra.exists():
            mra = mra_dir / "_alternatives/_Salamander" / f"{src_name}.mra"
        (inst / f"{sub}{name}.mra").write_text(
            mra.read_text().replace("Lifeforce", "Life Force")
            .replace(f"<name>{base}</name>", f"<name>{name}</name>"))

    # Menu order + no grey Default entry, core and every preset.
    for _p in [core_interact] + sorted(pia.rglob("*.json")):
        order_menu(_p)

    # Package assertions (release rules, Syl 2026-12-18): five MRAs
    # beside their instance JSONs, none in common/, zero .rom in a
    # release zip, syltendo signature icon, Fast Mode/Start
    # Stage/Start Loop (ids 21-23) in Syl menu order, no Default
    # and no Button Layout entry (id 20, fixed per version)
    # in core + all five presets, with stock defaults (Fast Mode Off,
    # stage 1, loop 1) and preset Default words keeping bits
    # 22-26 clear so they still mean stage 1 / loop 1.
    for name in VERSIONS + ALTERNATIVES:
        sub = "_alternatives/" if name in ALTERNATIVES else ""
        assert (inst / f"{sub}{name}.mra").exists(), f"MRA missing: {name}"
        assert (inst / f"{sub}{name}.json").exists(), f"instance missing: {name}"
        assert not (common / f"{name}.mra").exists(), f"MRA in common: {name}"
    for name, base, in_alt in SOUND_TEST_ENTRIES:
        sub = "_alternatives/" if in_alt else ""
        assert (inst / f"{sub}{name}.mra").exists(), f"MRA missing: {name}"
        assert (inst / f"{sub}{name}.json").exists(), f"instance missing: {name}"
        assert f"<name>{name}</name>" in (inst / f"{sub}{name}.mra").read_text()
    if not with_roms:
        roms = [p for p in stage.rglob("*.rom")]
        assert not roms, f"release zip must ship no ROMs: {roms}"
    icon_md5 = hashlib.md5((core / "icon.bin").read_bytes()).hexdigest()
    assert icon_md5 == "eefa2ff7b4da47e7f94daf68db2f2d26", icon_md5
    st_preset_paths = [pia / f"{'_alternatives/' if in_alt else ''}{name}.json"
                       for name, base, in_alt in SOUND_TEST_ENTRIES]
    for pia_path in [core_interact] + [
            pia / f"{'_alternatives/' if n in ALTERNATIVES else ''}{n}.json"
            for n in VERSIONS + ALTERNATIVES] + st_preset_paths:
        vs = json.loads(pia_path.read_text())["interact"]["variables"]
        ids = [v.get("id") for v in vs]
        assert 1015 not in ids, pia_path  # no grey Default entry
        assert 20 not in ids, pia_path  # no Button Layout entry
        names = [v["name"] for v in vs]
        assert names == sorted(names, key=MENU_ORDER.index), pia_path
        # Fixed layout bit 20: no option anywhere may set it;
        # Japan presets drive it low via the Fast Mode mask,
        # other entries leave it uncovered (= 1, 2-button).
        for v in vs:
            for o in v.get("options", []):
                assert not int(o["value"], 16) & 0x100000, pia_path
        japan = "Japan" in pia_path.name
        for var_id, var_name, mask, opt_names, opt_values in [
                (21, "Fast Mode",
                 "0xFFCFFFFF" if japan else "0xFFDFFFFF",
                 ["Off", "On"], [0, 0x200000]),
                (22, "Start Stage", "0xFE3FFFFF",
                 ["1", "2", "3", "4", "5", "6"],
                 [0, 0x400000, 0x800000, 0xC00000, 0x1000000, 0x1400000]),
                (23, "Start Loop", "0xF9FFFFFF",
                 ["1", "2", "3", "4"],
                 [0, 0x2000000, 0x4000000, 0x6000000])]:
            var = next(v for v in vs if v.get("id") == var_id)
            assert var["name"] == var_name and var["persist"] is True
            assert var["defaultval"] == 0  # stock: Off / stage 1 / loop 1
            assert var["mask"] == mask
            assert int(var["address"], 16) == 0xFA000000
            assert [o["name"] for o in var["options"]] == opt_names
            assert [int(o["value"], 16) for o in var["options"]] == opt_values
        if pia_path in st_preset_paths:
            # Dedicated entries: starting track + active-low mode On.
            st = next(v for v in vs if v.get("id") == 24)
            assert st["name"] == "Sound Test" and st["persist"] is True
            assert st["mask"] == "0x87FFFFFF" and st["defaultval"] == 1
            mode = next(v for v in vs if v.get("id") == 25)
            assert mode["name"] == "Sound Test Mode"
            assert mode["persist"] is True and mode["defaultval"] == 1
            assert mode["mask"] == "0x7FFFFFFF"
            assert [o["name"] for o in mode["options"]] == ["Off", "On"]
            # Active-low: On drives bit 31 to 0, Off leaves it 1.
            assert int(mode["options"][0]["value"], 16) == 0x80000000
            assert int(mode["options"][1]["value"], 16) == 0
        else:
            # Normal entries + core: no Sound Test setting at all,
            # and no mode variable (bit 31 stays 1 = normal play).
            assert 24 not in ids and 25 not in ids, pia_path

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
