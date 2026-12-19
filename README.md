# Salamander Pocket

Konami's Salamander (GX587, 1986) for the Analogue Pocket. Two players at once, like the original board.

A quick word on the names, because it's confusing: Salamander was exported and reworked for the West under the title Life Force. Konami then developed its own Japanese Life Force, reworking the levels and bringing in the Gradius power-up system. That's why you'll find both Life Force versions here, and why the Japanese one plays like a distinct game.

This is a new jtframe core based on the GX400-Friends team's work, built on Jotego's jtframe framework, with Andrea Bogazzi's Nemesis core as the starting plumbing.

**Status: beta.** It runs and plays on my Pocket. It has not been tested over a full playthrough, so I can't guarantee everything works perfectly. Feedback is welcome.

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
| Select | Coin |
| Start | Start |

## Core settings

- Coinage, Lives, Coin Slot(s), Max Credit(s), Difficulty, Demo Sounds, Flip Screen, Service Mode, Cabinet — the arcade DIP switches.
- **Controls** — 2 Buttons, or 3 Buttons for Life Force (Japan)'s Power-up. Set correctly by default for each version.
- **Fast** — Off by default. On runs the main CPU at 1.5x to reduce slowdown; game speed and music stay stock.
- **Start Stage** — 1 to 6 (default 1). A new game starts at the selected stage.
- **Start Loop** — 1 to 4 (default 1). A new game starts on the selected loop, with its higher difficulty.
- **Sound Test** — Off by default. Pick a track (Power of Anger, Fly High, Planet Ratis, Starfield, Burn the Wind, Destroy Them All, Poison of Snake, Peace Again, Crystal Forever; Life Force Japan swaps in Thunderbolt, Slash Fighter and Combat) and it plays in attract mode. Starting a game takes the music back.

There are also dedicated **Salamander Sound Test** and **Life Force (Japan) Sound Test** entries in the menu (the second one under Alternatives). They boot straight into a listening screen: Left/Right changes track instantly, B plays/stops, and the track title is shown at the bottom. No waiting through the attract mode, and no coins needed.

One thing to know: the original game has no Free Play setting, so coins it is. Changing a setting restarts the game, like flipping a DIP switch on the real board — Start Stage and Start Loop then apply at the next coin/start.

## Credits

The core itself is NOT mine:
- GX400-Friends (LMN-san, OScherler, Raki) — the original GX400-family core work this is based on.
- Jotego — the jtframe framework.
- Andrea Bogazzi — the Nemesis core used as the starting plumbing.

The platform image is from my [pocket-platform-images](https://github.com/syltendo/pocket-platform-images) pack.

## About

I'm not a developer. AI tools took charge of the technical side, and I did the hardware testing. More detail in [SALAMANDER_BUILD_NOTES.md](SALAMANDER_BUILD_NOTES.md).
