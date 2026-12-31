# Rubick con su arcana sobre Sinclair (Deadlock)

Herramientas para armar, a partir de **tus propias copias instaladas** de Dota 2 y Deadlock, un mod que reemplaza a Sinclair por Rubick con The Magus Cypher. Acá solo va el código: modelos, texturas, sonidos y paquetes son de Valve y no se publican (ver `.gitignore`).

## Qué hace
- Malla de la arcana ajustada al esqueleto de Sinclair, con 34 huesos nuevos con física (capa, mangas, cintas, faldón, cuello).
- 83 animaciones: 63 salen de clips de la arcana y 20 son las de Sinclair adaptadas al bastón y la capa (trepar, tirolesa, soga, caídas).
- El personaje flota: `HOV` y `BOB` en `tools/retarget.py` controlan la altura y el balanceo.
- Tamaño: `SIZE` en `tools/rubick_map.py` achica todo parejo (malla, huesos, animaciones y capa) sin tocar la velocidad. `port_effects.py` lleva el mismo número para las partículas de la capa.
- Efectos de la arcana en la capa y sumados a las habilidades; el resto de los efectos de Sinclair, en verde.
- Sonidos, íconos y retratos.

## Orden de armado
1. `norm_glb.py`, `build_textures.py` (preparan lo extraído de Dota 2)
2. `refit_mesh.py`, `build_materials.py`, `build_cube.py`
3. `build_clips.py`, `check_poses.py`
4. `port_effects.py`, `build_snapshots.py`, `build_particles.py`
5. `build_model.py` (necesita los efectos ya compilados)
   El efecto permanente de la capa se declara en `assets/ambient.txt`: `particles/rubick_arcana/rubick_arc_ambient_default.vpcf|ability_apply_ground|point_follow`
6. `build_sounds.py`, `build_ui.py`
7. `pack_vpk.py`, `verify_pack.py`

El paquete lleva también los materiales originales de Sinclair (clon, rayo, conejo, marca del piso), por si otro mod instalado los cambia.

`preview_model.py` arma un glb con la malla y los clips para mirarlos sin abrir el juego.

## Instalar
Con Deadlock cerrado, copiar `build/pak01_dir.vpk` a `game/citadel/addons/`. Ocupa el mismo lugar que el Rubick clásico: solo puede estar uno de los dos.
