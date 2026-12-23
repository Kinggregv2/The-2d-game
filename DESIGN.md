# 1d game: shared design

## From the user
- Player is a shape living in a 2D world and sees it as a 1D line.
- Distance is shown only by darkness: darker = further.
- A lime crosshair (a vertical line) marks the middle of the view.
- The player has two eyes. In each direction the nearer of the two distances counts (5 and 5.2 gives 5).
- The eyes are the two corners of one side, the front side. The player faces straight out of that side, and that is the direction for mining and so on.
- Attacks are done by spinning, and the view spins with the player. Other attacks come later.
- Touching an edge of another shape always does the same damage, however blunt it is and whether or not it was an attack.
- An NPC of a higher level than the player fights back when attacked.
- While right click is held, all creatures including the player are really slow, so shapes are easier to recognize. Parts that move relative to their own creature keep their speed.
- The user will add more complex creatures, made of several shapes. Do not invent them.
- All characters are regular polygons. Level = sides - 2 (triangle 1, square 2, ...).
- Materials: stone gray, wood brown, water blue. Players and NPCs red.
- No AI-made art of any kind. If art is needed, ask the user to make it. Plain colors drawn by code are fine.
- Not JavaScript or HTML.
- The main difficulty is getting all necessary game information from the 1D view. Do not add anything on screen that gives away the surroundings.
- Creating a world asks for baby mode, on or off. It only decides whether there is a minimap in the corner; it must not change anything else.
- The minimap shows only what the player can see at that moment: nothing through walls, nothing behind the player.
- Extreme mode is a second toggle at world creation. It shows something closer to a 2D image: each ray from the eye bounces 4 times and every bounce point is drawn, scanned from one end of the view to the other, darker the further the ray has travelled (not the distance from the player). It is not meant to be easy to read.

## Working defaults (coordinator's picks, not the user's; easy to change)
- Python 3 with pygame-ce. No other dependencies. Run with `python main.py`.
- Tile world, 1 unit per tile. Water blocks movement.

## Files and owners (edit only your own)
| File | Thread |
|---|---|
| main.py, core.py, view.py, player.py, requirements.txt | 1D view and movement |
| terrain.py | Terrain generation |
| inventory.py | Inventory system |
| npcs.py, combat.py | NPCs, levels and fighting |

## Interfaces
- core: class `Game` with `.world`, `.inventory`, `.npcs`, `.entities` (list), `.player`. main.py builds it, calls each module's `setup(game)` in the order terrain, inventory, npcs, player, view, then runs the loop. Optional per-module hooks: `handle_event(game, event)`, `update(game, dt)` (dt in seconds), `draw(game, screen)`.
- core: `Entity(kind, x, y, sides, radius, angle=0, hp=...)`, kind is 'player' or 'npc', with a unique `.id`
- terrain: `game.world.generate(seed)`, `.get(x,y)` returns None|'stone'|'wood'|'water', `.set(x,y,material)`, `.is_solid(x,y)`, `.spawn_point()` returns (x,y)
- inventory: `game.inventory.add(material,n)`, `.remove(material,n)` returns bool, `.count(material)`, `.selected`
  - also `.select(material)`, `.collect()`, `.place()`; settings are constants at the top of inventory.py
  - keys taken: F collect, R place, 1/2/3 select. Display sits at the bottom center of the screen (lowest 50px).
  - assumes angle 0 = +x, y grows with sin(angle), tile (tx,ty) covers tx..tx+1
- npcs: `game.npcs.spawn(x,y,sides)`, module functions `level_of(entity)`, `level_up(entity)`
- view: `raycast(game,x,y,angle)` returns an object with dist, type ('material'|'entity'|None), material, entity, tile (x,y), prev (last empty tile before the hit)

Stub a missing module for your own testing; do not write its file. Needed interface changes go in this file.

## Added by spin attacks
- Key taken: Space, one full spin. `combat.start_spin(entity)` starts one, `entity.spin` is the radians left (0 when not spinning).
- "Edge" is read as a corner: a corner entering another shape takes `combat.DAMAGE` (1) from that shape's `hp`. Each corner hurts once per touch, so ramming does 1 damage and a full spin up to 3 or 4, whatever the level (`HIT_GAP`).
- `game.combat.update` runs at the end of `player.update`. It also pushes overlapping shapes apart, so movement code does not check for other shapes.
- At 0 hp an NPC is removed; the player returns to the spawn point with full health and the same inventory.
- Settings are constants at the top of combat.py and npcs.py. How the player levels up is not decided.

## Added by slow motion and creatures with parts
- Holding right click sets `game.pace` to `player.SLOW_PACE` (0.15), otherwise it is 1. Anything that makes a creature move, turn, spin or wait must use `dt * game.pace`. Looking around with the mouse or arrows is not slowed.
- `entity.age` runs at full speed and drives moving parts. The stalker's walking is slowed too; the fog, dizziness and appearing timers are not.
- An entity has a body (its own `sides` and `radius`, which set its level) and optional `parts`. `entity.shapes()` gives every polygon in the world right now, body first. `entity.reach` is the distance that holds them all. Any part can hurt and be hurt; health is shared. Only the body collides with blocks.
- To add a creature with a square circling a pentagon body:

```python
import math
from core import Part

def circle(t):  # t in seconds; returns x, y, angle relative to the body
    return math.cos(t) * 0.6, math.sin(t) * 0.6, t

game.npcs.spawn(x, y, sides=5, parts=[Part(4, 0.15, move=circle)])
```

  A part that does not move needs no function: `Part(3, 0.2, x=0.4)`.

## Added by 1D view and movement
- `game.player` exists from the start (sides 3, radius 0.3, hp 10). Right after `terrain.setup`, main calls `game.world.generate(game.seed)` and moves the player to `spawn_point()`, so later `setup` calls can use the world. Do not generate again. `python main.py 123` fixes the seed.
- Every module needs `setup(game)`. `update` gets dt of at most 0.05 and is skipped while `game.paused`. Set `game.running = False` to quit.
- `draw`: view paints the whole background first, then the other modules draw on top. The window is resizable, so use `screen.get_size()`. The view is a 48px strip at mid-height: keep it clear.
- Only pygame's display, font and mixer parts are started. The mixer is opened by `audio.start()`.
- Keys taken: WASD, arrow keys, Esc (releases the mouse). Left click captures the mouse for turning.
- `view.raycast(game, x, y, angle, max_dist=16, entities=None, tiles=None)`: with no hit, type is None and dist is max_dist. Share one `view.Tiles(game.world)` between many rays of the same frame to save time. An entity whose shape contains the start point is ignored.
- Polygon corners sit at `radius` from the centre, first corner towards `entity.first_corner`. The player has a flat side towards `angle`, NPCs and the stalker a corner. Use `combat.corners(shape)` rather than computing them from `angle`.
- The eyes move closer together as the player gains sides, because the front side gets shorter. `game.sight` holds only the nearer hit per direction, and everything that asks what the player sees should use it. `view.look_ahead(game)` is the same for the middle of the view.
- `raycast` results also have `start`, where the ray began: the eye that saw it. Do not measure `dist` from the player's centre.
- `view.COLORS`: stone, wood, water, entity as (r, g, b).

## Added by world creation and baby mode
- `menu.py`: the world creation screen (seed, plus toggles for baby mode and extreme mode, both off by default). The game is built only after "Create". `python main.py 123` fills in the seed.
- `new_game(seed, baby_mode, extreme_mode)` in main.py makes a game without the screen, for testing. `game.baby_mode` and `game.extreme_mode` hold the choices; a seed may be a number or a word.
- `minimap.py`: top right corner, only in baby mode. North stays up. The player is white, NPCs are red. It draws only `game.sight`, the ray hits of the 1D view this frame.
- `extreme.py`: up to 4 rows of 48px right under the 1D line, one per bounce, only in extreme mode. Keep that area clear too. Bounced rays fade to black at 48 tiles travelled; the 1D line keeps its 16. Bounced rays can show the player.
- `raycast` results also have `edge`, the direction (x, y) of the surface that was hit.

## Added by blind mode
- `blind.py`: a toggle on the create world screen, `game.blind_mode`. It covers the view in black and plays `game.sight` as sound twice a second, left to right and from the left ear to the right. Nearer = higher; nothing in sight = silence.
- It replaces extreme mode (turning one on turns the other off). The minimap still shows if baby mode is on.
- Anything drawn before `blind` in `DRAW_ORDER` is hidden. Put new pictures of the world there, and text or menus after it.
- Settings are constants at the top of the file. Tones are made in code; there are no sound files.

## Added by ray-traced sound
- `audio.py`: the one sound output. Call `audio.start()` before playing anything; it returns False without a sound device. Mixer channel 0 belongs to blind mode, the rest to world sounds.
- `sounds.py`: what makes a sound, and playing it. `sound_rays.py`: how it travels. Air, characters, wood, water and stone are all materials in one table, `MATERIALS`. At every boundary part bounces back and the rest goes on, depending on the material the sound runs into (so wood to air bounces less than air to wood).
- 24 rays from the player, up to 4 bounces in a row. Each way to the source gives an echo with its own delay, volume, muffling and direction. Settings are constants at the top of both files.
- Sound travels 100 tiles per second, slower than real, so echoes stand out.
- Footsteps, spins and hits are found by watching `game.entities`, so new creatures make sound by themselves. For anything else, append `(name, x, y)` to `game.noises`.
- `samples.py`: placeholder sounds made in code. A file with the same name in `sounds/` replaces one, see `sounds/README.md`. No AI-made audio.

## Added by the extras
- `stalker.py`, `fog.py`, `dizziness.py`, `mimic.py`: optional surprises. To remove one, delete its file or set `ENABLED = False` in it. Nothing else changes. Settings are constants at the top of each file.
- `extras.py` loads the ones that exist. To drop the whole system, delete `extras.py` and its lines in main.py.
- `new_game(..., with_extras=False)` makes a game without any of them. The tutorial uses this.
- Mimics are real stone tiles until the player gets close, then normal NPCs (squares). The stalker is an entity of kind `'stalker'`, so the wandering code leaves it alone.
- Fog also cuts `game.sight`, so the minimap and the bounced rays show nothing the fog hides.

## Added by the tutorial
- `tutorial.py`: opened with "Tutorial" on the create world screen. A small closed room and a list of lessons (`LESSONS`), each with a text, a goal and a check. Add a lesson by writing a `Lesson` class and putting it in the list.
- `game.tutorial` is None in a normal game, and then nothing of it runs or shows.
- Set `game.back_to_menu = True` with `game.running = False` to return to the create world screen.
- Keys taken in the tutorial only: Enter (next lesson), Esc (leave, once the mouse is free).

## Added by terrain (Python)
- `setup(game)` creates `game.world`. It generates itself on first use from `game.seed` (random if missing); calling `generate(seed)` is only needed for a chosen or new world.
- World is `world.size` (160) tiles square. Spawn is an open area in the middle with wood, stone and water within 12 tiles.
- `set()` returns False when nothing changed: the outer wall is permanent. Check it before adding a collected tile to the inventory.
- `random_open_point(min_dist=0)` returns the centre of a random open tile that far from the start, or None. All open tiles are reachable from spawn at generation.
- `sh build_linux.sh` (needs uv) makes `dist/1d-game-linux.tar.gz`, a single program that needs no Python. Rebuild after changing any part. Keep `dist/` out of git.
- `build_packages.sh` builds the Fedora (.rpm), Debian (.deb) and Arch (.pkg.tar.zst) packages into `dist/`, set up in `nfpm.yaml`.
