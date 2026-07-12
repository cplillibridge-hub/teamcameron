# Air Force Reloaded ✈️

A vertical-scrolling arcade shoot-'em-up in the classic shmup style. Fly an
**F-35 Lightning II** over a procedurally scrolling ocean, blast the enemy
armada, collect stars, upgrade your jet in the hangar, and take down the
**Leviathan** flying fortress.

Everything — art, sound, and code — is generated procedurally in a single
self-contained HTML file with zero dependencies.

## Play

Open `index.html` in any modern browser, or serve it:

```bash
cd air-force-reloaded
python3 -m http.server 8080
# then visit http://localhost:8080
```

## Controls

| Input | Action |
|---|---|
| Mouse / touch drag | Fly the jet (it hovers above your pointer/finger) |
| WASD / Arrow keys | Fly the jet |
| — | Guns fire automatically |
| `P` / `Esc` | Pause |
| `M` | Mute |
| `Space` / `Enter` | Start / retry from menus |

## Features

- **F-35 Lightning II** player jet, drawn procedurally with canvas paths —
  chined nose, trapezoid wings, canted twin tails, and afterburner flame
- **5 enemy types**: dive fighters, weaving drones, heavy gunships,
  kamikaze jets, and island gun turrets that track you
- **Boss fight**: the Leviathan flying fortress with three attack patterns
  and an enrage phase
- **Star economy**: enemies drop stars; spend them in the **hangar** on
  4 persistent upgrades (main cannon, homing missiles, armor, star magnet)
- Combo score multiplier, health/rapid-fire powerups, screen shake,
  particle explosions, procedural WebAudio sound effects
- Progress (stars, upgrades, best score) saved in `localStorage`
- Works with mouse, keyboard, and touch — mobile friendly
