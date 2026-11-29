# Pokemon Pi

A two-player Pokémon battle game for the Raspberry Pi, written in Python with pygame.
Each player spins for a type, gets a random Gen 1 Pokémon of that type, and then the
two battle it out using the Red/Blue moves it would know at its level.

This is my first Raspberry Pi project and my first Python project.

<!-- TODO: add a photo of the Pi screen here -->

## How to play

1. Tap **Tap to battle** on the title screen.
2. **Player 1** taps to roll. Type badges spin like a slot machine. Tap again to stop on a type.
3. Player 1 gets a random Pokémon of that type at a random level. Their card shows its sprite,
   types, level, HP, PWR (base stat total) and moveset. Tap to continue.
4. **Player 2** does the same. Both cards then appear side by side. Tap to start the battle.
5. **Battle:** each round, Player 1 taps a move to highlight it, then taps it again to confirm.
   Player 2 does the same. Both attacks play out in the message box, faster Pokémon first.
   Tap after each attack to continue.
6. When a Pokémon faints, the winner is shown. Tap to go back to the title screen.

Players take turns on one mouse or touchscreen.

## Files

| File | What it is |
|---|---|
| `preview.py` | The game |
| `download.py` | Pulls Gen 1 data from [PokeAPI](https://pokeapi.co) into `pokedex.json`. It can also download the sprites (that part is commented out because they're already downloaded). |
| `download_moves.py` | Looks up every move in `pokedex.json` on PokeAPI and saves `moves.json` |
| `download_types.py` | Downloads the 17 type badges (Let's Go Pikachu/Eevee style) into `types/` |
| `type_chart.py` | The modern type chart and `effectiveness(move_type, defender_types)` |
| `pokedex.json` | Data for all 151 Pokémon, keyed `"1"` to `"151"` |
| `moves.json` | Data for the 145 moves the 151 learn by level-up in Red/Blue |
| `sprites/` | Pokémon sprites, saved as `1.png` to `151.png` |
| `types/` | Type badges, saved as `fire.png`, `water.png` and so on |
| `fonts/pixel.ttf` | The pixel font used for all text |

### pokedex.json format

```json
"1": {
  "name": "bulbasaur",
  "types": ["grass", "poison"],
  "hp": 45, "attack": 49, "defense": 49,
  "sp_attack": 65, "sp_defense": 65, "speed": 45,
  "power": 318,
  "min_level": 1,
  "moves": [{"name": "vine-whip", "level": 13}, {"name": "tackle", "level": 1}]
}
```

- `hp`, `attack`, `defense`, `sp_attack`, `sp_defense`, `speed`: base stats
- `types`: modern types, so Clefairy is Fairy and Magnemite is Electric / Steel
- `power`: all six base stats added together
- `min_level`: the lowest level this Pokémon can be. It's the level it evolves at, or 20 for a
  2nd stage and 30 for a 3rd stage when evolving isn't based on level (for example, stones or trading).
- `moves`: Red/Blue level-up moves only. They aren't sorted and can contain duplicates.

### moves.json format

```json
"razor-leaf": {
  "power": 55, "accuracy": 95, "type": "grass",
  "damage_class": "physical", "priority": 0,
  "min_hits": null, "max_hits": null, "drain": 0, "crit_rate": 1
}
```

- `power`: `null` for moves that don't use the damage formula (Seismic Toss, Sonic Boom and so on)
- `accuracy`: `null` means the move never misses
- `damage_class`: `physical`, `special` or `status`

## How the numbers work

- **Level**: random, from `min_level` to 99
- **HP**: `(2 × base HP × level) ÷ 100 + level + 10`, a simplified version of the game's formula
- **Other stats**: `(2 × base stat × level) ÷ 100 + 5`
- **Moveset**:
  1. keep the moves learned at or below the current level
  2. leave out status moves (like Growl) and Counter, which the battle doesn't handle yet
  3. sort them by level and remove duplicates
  4. keep the last 4, matching how the games keep your 4 most recent moves
  5. if nothing is left (Magikarp below Lv 15, Metapod, Kakuna, Abra, Ditto), use **Struggle**

## How the battle works

- **Who goes first**: the move with higher priority (Quick Attack), then the faster Pokémon,
  then a coin flip
- **Accuracy**: roll 1–100, and the move hits if the roll is at or below its accuracy
- **Damage**: `((2 × level ÷ 5 + 2) × power × A ÷ D) ÷ 50 + 2`, rounded down.
  Physical moves use Attack vs Defense, and special moves use Sp. Attack vs Sp. Defense.
- **Set-damage moves**: Sonic Boom does 20, Dragon Rage 40, Seismic Toss and Night Shade
  the attacker's level, and Super Fang half the defender's HP. Low Kick uses its Gen 1 power of 50.
- **One-hit KO moves** (Guillotine, Horn Drill): fail against a higher-level Pokémon; accuracy is
  30 plus the level gap
- A type with no effect (like Normal vs Ghost) blocks set-damage and one-hit KO moves

## Setup

### On the Mac (only needed to re-download the data)

```bash
cd ~/ClaudeWork/RaspberryPi/poke151
source .venv/bin/activate
pip install requests
python download.py
python download_moves.py
python download_types.py
```

Each script pauses for half a second between requests to be polite to PokeAPI, so
`download.py` and `download_moves.py` take a few minutes.

To test on the Mac: `python preview.py` (with the venv on).

### Copy to the Pi

```bash
rsync -av --exclude .venv ~/ClaudeWork/RaspberryPi/poke151/ cforourk@mewtwo-pi.local:~/poke151/
```

`--exclude .venv` skips the Mac's Python setup, which doesn't work on the Pi.

### On the Pi (Raspberry Pi OS)

```bash
sudo apt install python3-pygame python3-pil
```

No internet is needed to run the game, because everything it needs is in the folder.

## Running it

On the Pi itself:

```bash
cd ~/poke151 && python3 preview.py
```

Over SSH (the game shows up on the Pi's screen, not the Mac's):

```bash
ssh cforourk@mewtwo-pi.local
cd ~/poke151 && DISPLAY=:0 python3 preview.py
```

**Controls:** click or tap. Close the window to quit.

## Known quirks

- The pixel font's lowercase "o" looks like a capital "O". This comes from the font, not the code.
- Two mice on the Pi share one cursor, so the game can't tell them apart. Players take turns instead.

## Roadmap

Done:

- [x] Roll a random type (slot-machine spin, tap to stop), then pick a random Pokémon of that type
- [x] Download attack, defense, special and speed stats, and move power/type/accuracy
- [x] Type chart and type badges
- [x] Battle screen with HP bars, type badges, move buttons and a message box
- [x] Tap a move to pick it, tap again to confirm
- [x] Turn order, accuracy, the damage formula, set-damage and one-hit KO moves, winner screen

Next:

- [ ] STAB, type effectiveness ("It's super effective!") and the random 0.85–1.0 damage roll
- [ ] Critical hits
- [ ] Multi-hit moves (Fury Attack, Double Kick and others)
- [ ] Drain and recoil (Absorb, Take Down, Double-Edge, Struggle)
- [ ] Type badges on the big card and the VS cards

Later:

- [ ] Status moves and effects (sleep, poison, paralysis, burn, freeze, confusion), stat changes
- [ ] Special move rules: Counter, Self-Destruct/Explosion, Hyper Beam, two-turn moves, Wrap/Bind, Thrash
- [ ] Two USB controllers so move picks stay secret, and a "vs computer" mode
- [ ] Start menu with two buttons: **Get a Pokémon** and **Battle**
- [ ] Play each Pokémon's cry (from PokeAPI's `cries`) when it appears
- [ ] Show a win prediction by simulating the matchup many times
- [ ] Animation (bobbing, shake when hit, flash when fainting)
- [ ] Fullscreen
- [ ] Start automatically when the Pi boots

## Credits

- Pokémon data, sprites, type badges and cries: [PokeAPI](https://pokeapi.co)
- Pokémon is © Nintendo / Game Freak / The Pokémon Company. This is a personal,
  non-commercial fan project and isn't affiliated with them.
<!-- TODO: add where pixel.ttf came from and its license -->
