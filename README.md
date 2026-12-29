# Salamander Pocket

Konami's Salamander (GX587, 1986) for the Analogue Pocket. Two players at once, like the original board.

A quick word on the names, because it's confusing: Salamander was exported and reworked for the West under the title Life Force. Konami then developed its own Japanese Life Force, reworking the levels and bringing in the Gradius power-up system. That's why you'll find both Life Force versions here, and why the Japanese one plays like a distinct game.

This Pocket version focuses on quality-of-life options inspired by the modern re-releases — pause, autofire, a smaller hitbox, stage and loop practice, Player 1 is, and the Konami Code on Life Force (JP, power meter) — with the original game intact underneath. It is based on the GX400-Friends core work, with Andrea Bogazzi's Nemesis core as the starting plumbing.

**Status: beta.** It runs and plays on my Pocket, including two-player docked. It has not been tested over a full playthrough, so I can't guarantee everything works perfectly. Feedback is welcome.

## What I added

Beyond the original board, I added a few comfort options I personally missed:

- **Shot+Missile combo** on X, so one button fires both. B is Shot, A is Missile, and Y is Power-up on Life Force (JP, power meter).
- **Start Stage** (1 to 6) and **Start Loop** (1 to 4) for practice. They are not saved: both reset to 1 every time you launch the core.
- **Fast Mode** — Off by default. On reduces the slowdowns; it does not remove them completely, and the original timing stays the default.
- **Player 1 is** — play solo as Vic Viper or Lord British.
- **Weapon Assist** — optional autofire (about 12 shots a second): Turbo Shot, Turbo Missile or Both. The weapon not in turbo stays steady, including through the X combo, and turbo only runs during gameplay, so entering your name at Game Over works with normal button presses.
- **Pause** on R, in every version: the game freezes with the sound muted, R again resumes.
- **Hitbox** — Normal (default), Small or Invincible. Small shrinks the ship hitbox to 2×1 px, like the modern re-releases.
- **Konami Code** on Life Force (JP, power meter) only: Up, Up, Down, Down, Left, Right, Left, Right, Shot, Missile gives Missile and Force Field and adds 2 additional Options, once per life. It can be entered while paused, and there is a Konami Code setting to turn it off (On by default).

## Download

Grab the latest zip from the [Releases](https://github.com/syltendo/openfpga-salamander/releases) page.

## Install

1. Unzip at the root of your Pocket SD card.
2. Build your ROMs from your own MAME sets with the mra tool (the .mra files are in `Assets/salamander/syltendo.salamander`, next to the game entries, and the Alternatives have theirs in its `_alternatives` folder).
3. Place the .rom files in `Assets/salamander/common`.

No ROMs are included in this repo or in the release zip.

## Versions

In the main menu:

- **Life Force (JP, power meter)** — the main entry, and a distinct game, with its own Power-up button. The Japanese version of Life Force uses the classic Gradius power meter, unlike Salamander and the US version, where weapons are granted instantly on pickup.
- **Salamander (EU)**
- **Life Force (US)**

Under Alternatives:

- **Salamander (JP)**
- **Salamander (Tecfri license)**

## Controls

| Pocket button (SNES layout) | Game |
| --- | --- |
| B | Shot |
| A | Missile |
| X | Shot + Missile |
| Y | Power-up (Life Force JP only) |
| R | Pause |
| Select | Coin |
| Start | Start |

## Core settings

- **Coinage** — one merged setting sets the price for both coin slots at once. Each player has their own credit counter, like the original two-slot cabinet. The original game has no Free Play setting, so coins it is.
- **Difficulty** — Easy, Normal (default), Hard, Very Hard.
- **Start Stage** — stages shown by name, 1 Bionic Germ to 6 Fortress Zone (default stage 1); Life Force (JP, power meter) shows its own names, 1 Stomach Muscle Zone to 6 Brain Area. A new game starts at the selected stage.
- **Start Loop** — 1 to 4 (default 1). A new game starts on the selected loop, with its higher difficulty.

Start Stage and Start Loop are not saved: both reset to 1 every time you launch the core.

- **Player 1 is** — Vic Viper (default) or Lord British. Lord British starts you on the player 2 side: red ship, right-side score and credits, and on Life Force (JP, power meter) its own power-up bar order. In two-player docked play the two pads simply exchange ships.
- **Weapon Assist** — Off (default), Turbo Shot, Turbo Missile or Both. Turbo pulses the held weapon about 12 times a second while the other stays steady; Power-up is never pulsed, and firing with X never activates it — but pressing Y while holding X still does.
- **Hitbox** — Normal (default), Small or Invincible.
- **Fast Mode** — just above Konami Code on Life Force (JP, power meter). Off by default. On runs the main CPU at 1.75x to reduce slowdown; game speed and music stay stock.
- **Konami Code** — Life Force (JP, power meter) only, On by default; Off removes the cheat entirely.
- Lives, Bonus Life (Life Force JP only, choices in ascending order) or Max Credits (the other versions), Demo Sounds and Service Mode — the arcade DIP switches. The cabinet is fixed to Upright, the screen orientation is fixed to normal and each player keeps their own credit counter, so there is no Cabinet, Flip Screen or Coin Slot(s) setting.
- The button layout is fixed per version, with no setting to change: 2 Buttons for Salamander (both versions), Life Force (US) and the Tecfri license version, and 3 Buttons for Life Force (JP, power meter)'s Power-up.

Settings are per version, not global: if you want Fast Mode on Salamander and on Life Force, turn it on in each one. Weapon Assist, Hitbox, Fast Mode and Konami Code apply right away, in the middle of a game. Start Stage, Start Loop and Player 1 is restart the game to the original title and attract mode, and apply at the next coin and Start. The other settings restart the game, like flipping a DIP switch on the real board.

## Credits

The core itself is NOT mine:

- GX400-Friends (LMN-san, OScherler, Raki) — the original GX400-family core work this is based on.
- Jotego — the jtframe framework.
- Andrea Bogazzi — the Nemesis core used as the starting plumbing.

The platform image is from my [pocket-platform-images](https://github.com/syltendo/pocket-platform-images) pack.

## About

I'm not a developer. The technical work (fork changes, builds, packaging) was done by AI assistants under my direction, and I did the hardware testing. More detail in [SALAMANDER\_BUILD\_NOTES.md](SALAMANDER_BUILD_NOTES.md).