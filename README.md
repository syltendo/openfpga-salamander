# Salamander Pocket

Konami's Salamander (GX587, 1986) for the Analogue Pocket. Two players at once, like the original board.

A quick word on the names, because it's confusing: Salamander was exported and reworked for the West under the title Life Force. Konami then developed its own Japanese Life Force, reworking the levels and bringing in the Gradius power-up system. That's why you'll find both Life Force versions here, and why the Japanese one plays like a distinct game.

This is a new jtframe core based on the GX400-Friends team's work, built on Jotego's jtframe framework, with Andrea Bogazzi's Nemesis core as the starting plumbing.

**Status: beta.** It runs and plays on my Pocket. It has not been tested over a full playthrough, so I can't guarantee everything works perfectly. Feedback is welcome.

## What I added

Beyond the original board, I added a few comfort options I personally missed:

- **Shot+Missile combo** on X, so one button fires both. B is Shot, A is Missile, and Y is Power-up on Life Force (Japan).
- **Start Stage** (1 to 6) and **Start Loop** (1 to 4) for practice. They are not saved: both reset to 1 every time you launch the core.
- **Fast Mode** — Off by default. On reduces the slowdowns; it does not remove them completely, and the original timing stays the default.
- **Player 1 is** — play solo as Vic Viper or Lord British.
- **Turbo Shot+Missile** — optional autofire (about 12 shots a second) for Shot, Missile and the X combo. New in v0.1.3.
- **Pause** on R, in every version: the image freezes, the sound stops, R again resumes.
- **Konami Code** on Life Force (Japan) only: Up Up Down Down Left Right Left Right Shot Missile, once per life, for Missile + 2 Options + Force Field. It can be entered while paused; the equipment is granted on resume. There is a Konami Code setting to turn it off.

## Download

Grab the latest zip from the [Releases](https://github.com/syltendo/openfpga-salamander/releases) page.

## Install

1. Unzip at the root of your Pocket SD card.
2. Build your ROMs from your own MAME sets with the mra tool (the .mra files are in `Assets/salamander/syltendo.salamander`, next to the game entries).
3. Place the .rom files in `Assets/salamander/common`.

No ROMs are included in this repo or in the release zip.

## Versions

In the main menu:

- **Salamander (version D)**
- **Life Force (US)**
- **Life Force (Japan)** — a distinct game, with its own Power-up button

Under Alternatives:

- **Salamander (version J)**
- **Salamander (Tecfri license)**

## Controls

| Pocket button | Game |
|---|---|
| B | Shot |
| A | Missile |
| X | Shot + Missile |
| Y | Power-up (Life Force Japan only) |
| R | Pause |
| Select | Coin |
| Start | Start |


## Core settings

- Coinage, Coin Slot(s), Difficulty, Lives, Max Credit(s), Demo Sounds, Cabinet, Flip Screen and Service Mode — the arcade DIP switches. Life Force (Japan) has Coin A, Coin B and Bonus Life instead of Coinage and Max Credit(s).
- The button layout is fixed per version, with no setting to change: 2 Buttons for Salamander (both versions), Life Force (US) and the Tecfri license version, and 3 Buttons for Life Force (Japan)'s Power-up.
- **Fast Mode** — Off by default. On runs the main CPU at 1.75x to reduce slowdown; game speed and music stay stock.
- **Start Stage** — stages shown by name, 1 Bionic Germ to 6 Fortress Zone (default stage 1); Life Force (Japan) shows its own names, 1 Stomach Muscle Zone to 6 Brain Area. A new game starts at the selected stage.
- **Start Loop** — 1 to 4 (default 1). A new game starts on the selected loop, with its higher difficulty.

Start Stage and Start Loop are not saved: both reset to 1 every time you launch the core.
- **Player 1 is** — Vic Viper (default) or Lord British. Lord British starts you on the player 2 side: red ship, right-side score and credits, and on Life Force (Japan) its own power-up bar order. In two-player docked play the two pads simply exchange ships.
- **Turbo Shot+Missile** — Off by default. On pulses held Shot and Missile about 12 times a second; Power-up is never pulsed, and firing with X never activates it — but pressing Y while holding X still does.

Settings are per version, not global: if you want Fast Mode on Salamander and on Life Force, turn it on in each one. One thing to know: the original game has no Free Play setting, so coins it is. Changing a setting restarts the game, like flipping a DIP switch on the real board — Start Stage and Start Loop then apply at the next coin/start.

## Credits

The core itself is NOT mine:
- GX400-Friends (LMN-san, OScherler, Raki) — the original GX400-family core work this is based on.
- Jotego — the jtframe framework.
- Andrea Bogazzi — the Nemesis core used as the starting plumbing.

The platform image is from my [pocket-platform-images](https://github.com/syltendo/pocket-platform-images) pack.

## About

I'm not a developer. AI tools took charge of the technical side, and I did the hardware testing. More detail in [SALAMANDER_BUILD_NOTES.md](SALAMANDER_BUILD_NOTES.md).
