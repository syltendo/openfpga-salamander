# Salamander Pocket — build notes

This repository holds the work on **`cores/salamand`**: Konami's
**Salamander** (GX587 hardware, 1986) — and its Life Force versions —
brought to the **Analogue Pocket** as a new jtframe core.

The core is a separate core, not a variant of the Nemesis/Gradius core
(`cores/nemsis`): Salamander runs on a different daughter board (GX587)
with a different memory map, different sound hardware (Z80 + YM2151 +
K007232 sample chip + VLM5030 speech, instead of the K005289/K005290 pair),
and 2-player simultaneous play.

## Status (2026-12-20)

- Playable on hardware: attract with demo sound, coin/start, two
  players, service mode, flip screen. Five versions packaged:
  Salamander (version D), Life Force (US) and Life Force (Japan)
  in the main menu; Salamander (version J) and Salamander
  (Tecfri license) under Alternatives.
- Controls: Shot on B, Missile on A, Shot+Missile on X, Coin on
  Select, Start on Start; Life Force (Japan) also has Power-up on Y.
  DIP switches are in Core Settings; the game has no Free Play.
- v0.1.0 was published on 2026-12-17. v0.1.1 adds Fast Mode
  (main CPU at 1.75x, off by default), Start Stage, Start Loop
  and the Player 1 is ship choice, with the button layout fixed
  per version and a plain black Home screen.
- No beta lock: this core never requires a `beta.bin`.
- Packaging: the bitstream file must be named `bitstream.rbf_r`.
  Analogue's APF documentation caps `cores[].filename` in
  `core.json` at 15 characters; `salamander.rbf_r` is 16, and
  PocketOS then fails to launch the core with "can't find
  bitstream" (confirmed on hardware 2026-12-17 — the same
  bitstream launches fine as `bitstream.rbf_r`, exactly 15).
  `package-salamander.py` at the repository root builds the
  release package with the correct name.

## Disclosure — built with AI tools

This project was carried out with AI doing the technical work.

The owner of this repository, Syl, is **not a developer**. He does not know
jtframe and did not write or modify any core code. He simply wanted to be
able to play Salamander on his Analogue Pocket, asked the AI to take charge
of the project, supplies his own MAME ROM sets for the game ROM builds, and
performs the hardware testing on his own Pocket. Every other step — the core
adaptation below, the build setup and the packaging — is done by the AI
under his direction.

## Credit

- The GX400-Friends team (LMN-san, OScherler, Raki) for the original GX400
  work and the MiSTer Salamander core, from which the CPU-board and
  sound-board behaviour of this port is adapted.
- Andrea Bogazzi for integrating the GX400 core into jtcores as `nemsis`,
  whose jtframe plumbing this core is cloned from.
- Jotego for the jtframe framework.

No ROMs are included in this repository.

## What was done

- New core folder `cores/salamand`, cloned from the `nemsis` plumbing
  (memory interface, video, shell) with its own identity
  (CORENAME `JTSALAMAND`).
- CPU board rewritten for the GX587 map: 512 KB program/data ROM window,
  32 KB work RAM, palette RAM, system/input latches, and the video windows,
  following the MiSTer core's `Salamander_cpu.v` and the MAME driver.
- Sound board rewritten following the MiSTer core's `Salamander_sound.v`:
  Z80, YM2151 (jt51), K007232 and VLM5030, with mixer levels and RC filter
  values taken from MAME's routes and the GX587 schematic.
- Buttons: Salamander uses 2 (Shot, Missile). Life Force (Japan) uses a
  3rd button (Power-up), so the core declares 3 buttons and keeps the
  MiSTer layout switch (DIPSW3 bit 4): 2-button layout by default,
  3-button layout for Life Force (Japan).

## Known issue (inherited from the MiSTer core)

The Vic Viper can briefly disappear in the intruder stage when firing
laser and missiles simultaneously with quadrupled firepower. The MiSTer
core documents the same glitch and attributes it to K005295 behaviour
pending decap; if it shows on the Pocket too, it comes from there.
