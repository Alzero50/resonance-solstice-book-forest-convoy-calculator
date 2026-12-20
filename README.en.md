# Resonance Solstice Book Forest Convoy Calculator

[简体中文](README.md) | **English** | [日本語](README.ja.md)

A convoy meeting position calculator for the Book Forest Labyrinth (书林迷津) event in the game 雷索纳斯 (Resonance Solstice): it calculates possible meeting positions between the convoy and the character on a loop route, and includes a command-line version and a tkinter GUI version.

## Features

- Calculates all possible meeting positions and mandatory points from the character's start position, the convoy head position, and the convoy direction.
- The GUI displays the route, the full convoy, building landmarks, and optional routes on a grid map.
- Multi-select buildings on the right to choose waypoints, and show the full range of possible routes on the map.
- Dark theme by default; the window is hidden at startup and shown after the UI is built, avoiding a white flash.

## Requirements

- Python 3.8+ (tested with Python 3.13)
- tkinter (Python standard library; no third-party dependencies)

## Quick Start

Run from the project directory:

```powershell
# GUI (recommended)
python meet_convoy_gui.py

# Command line
python meet_convoy.py
```

## Download (Windows)

No Python installation is required. Download the archive, extract it, and run the exe inside:

- [Download ResonanceSolsticeConvoyCalculator-win64.zip (latest)](https://github.com/Alzero50/resonance-solstice-book-forest-convoy-calculator/releases/latest/download/ResonanceSolsticeConvoyCalculator-win64.zip)
- [View all releases and release notes](https://github.com/Alzero50/resonance-solstice-book-forest-convoy-calculator/releases)

After extracting, double-click `ResonanceSolsticeConvoyCalculator.exe` to run; no extraction to a temporary directory is needed at startup. If Windows shows an unknown publisher warning, choose "More info" → "Run anyway". The command-line version still requires Python.

## GUI Controls

| Action | Description |
| --- | --- |
| Left-click a cell | Set the character's start position (default) |
| Right-click a route cell | Set the convoy head (default); clicking a non-route cell shows a hint |
| Swap left/right buttons | Swap the functions of the left and right mouse buttons |
| Clockwise / Counterclockwise | Change the convoy direction; the head triangle points in the new direction |
| Building checkboxes | Select buildings you want to pass (multi-select) |
| Route list | Click a route to highlight it in white on the map |
| Reset Defaults | Restore the default start, head, direction, mouse bindings, and building selections |

### Map and Buildings

- Map bounds: horizontal `-6..6`, vertical `-5..10`.
- Building landmarks (yellow border):
  - Canteen `(-3, 6)`
  - Treehouse `(3, 6)`
  - Fountain `(0, 0)`
  - Philosopher's Cauldron `(0, 9)`
- Yellow-framed marker cells: `(-3, -3)`, `(3, -3)`.
- Building options on the right:
  - **Canteen/Treehouse** `(-3,6)/(3,6)`: merged into one option — only one can be visited, and the program automatically picks a feasible one; checked by default.
  - **Fountain** `(0, 0)`
  - **Philosopher's Cauldron** `(0, 9)`
- With no building checked, routes are direct and no building is prioritized; unchecking "Canteen/Treehouse" removes routes through it.

### Legend and Colors

| Color / shape | Meaning |
| --- | --- |
| Light blue cell | Convoy route |
| Green cell + "遇" | Possible meeting position |
| Orange cell + "必" | Mandatory point |
| Gold cell + name | Building landmark |
| Purple circle + "角" | Character start |
| Blue triangle | Convoy head; the tip points in the convoy's moving direction |
| Blue-framed "车" | Carriage (two) |
| Gold thick / thin line | Representative path / full possible range of a recommended route (via Canteen or Treehouse) |
| Gray thick / thin line | Representative path / full possible range of other routes |
| White thick / thin line | Representative path / full possible range of the selected route |

Thin lines connect adjacent cells reachable in one step within the route range, so they represent **all cells the route can possibly pass through**, not just one specific path.

### Route Rules

- Each step the character moves up 1 cell (`y + 1`), and horizontally `-1`, `0`, or `1` cell.
- When buildings are checked, the route visits the selected buildings in increasing `y` order and then reaches the meeting position.
- "Canteen" and "Treehouse" are on the same row `y=6`; since `y` strictly increases each step, only one of them can be visited in a single route.
- "Philosopher's Cauldron" is at `(0,9)`, above the convoy's highest position `y=7`, so it cannot be visited before the meeting; checking it shows a hint and produces no routes.
- Each possible meeting position keeps one route satisfying the selected buildings; if none can satisfy them, it does not appear in the route list.

## Command-Line Usage

`meet_convoy.py` loops over input after startup, one query per line:

```text
char_x char_y convoy_x convoy_y direction
```

The character's `y` may be omitted (default `-3`), giving 4 arguments:

```text
char_x convoy_x convoy_y direction
```

Direction: `1` is clockwise, `-1` (or `0`) is counterclockwise. Enter `q` in interactive mode to quit; piped input is processed line by line until EOF.

Example:

```text
-3 -3 2 -2 1
```

## Project Structure

```text
meet-convoy/
├─ meet_convoy.py      # Core algorithm and CLI version
├─ meet_convoy_gui.py  # tkinter GUI version
├─ README.md           # Chinese documentation
├─ README.en.md        # English documentation
├─ README.ja.md        # Japanese documentation
└─ .gitignore
```
