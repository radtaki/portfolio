# Taki: a rickshaw ride

A 3D street in Dhaka that tells Taki's story. You ride a painted rickshaw from stop to stop by
scrolling, swiping, or with the arrow keys, and go inside the buildings to see more.
React + Vite + Three.js, with the models and their light made in Blender.

Deploys to GitHub Pages on every push to `main` (Settings → Pages → Source: "GitHub Actions").

- `src/content.js`: facts, links and videos. Empty links show "link coming".
- `src/stops.js`: what the card says at each stop and inside each building.
- `src/world/ride.js`: the camera, the time of day, the rickshaw's movement, going in and out.
- `src/world/assets.js`: loads the street and gives it its materials.
- `src/world/room.js`: the rooms you can turn all the way round in.
- `src/world/life.js`: the people, animals and traffic.
- `src/world/road.js`: the game on the road (marigolds, puddles) and the reflections in the wet street.
- `src/finds.js`: the thing to find in each room, and the names at the end. `src/finds.webp` holds their pictures, in the same order.
- `src/world/look.js`: contrast, sharpness and grain of the final picture.
- `public/world/`: the finished 3D files. Made by the scripts below, not by hand.
- `src/Plain.jsx`: the text-only version, also shown when 3D isn't available.
- Video thumbnails are in `src/yt/<video id>.jpg`.

Run locally:

    npm install
    npm run dev

## Changing the 3D world

Only needed to change a sign, a room or the street. It takes Python 3.13 with
`pip install bpy pillow numpy requests` (Blender as a Python module) and a work folder:

    export B3D=/path/to/a/work/folder

1. `download.py` fetches the scanned props, materials and skies into `ph/`, `tex/` and `hdr/`.
   Copy `tools/blender/art` to `$B3D/art`, then `node art.cjs $B3D/art` draws the posters and boards and `node rickshaw_art.cjs $B3D` paints the rickshaw. After a change to the rickshaw alone, run `export_rickshaw.py` and `textures.py rickshaw`.
2. `props.py <names>` shrinks the props.
3. `export_rickshaw.py` and `seg.py 0` to `seg.py 9` (the street) build each piece and calculate its light.
   Add `--look` to `seg.py` for a quick picture first. `textures.py` then collects everything into `public/world/`.
4. `interiors.py <name>` photographs a room in every direction (`studio --dark` for the one without power), and
   `pack_rooms.py <names>` saves the pictures for the site. Add `--look 0 90 180 270` for a quick test.
5. `crowd.py` dresses the people, `moves.py` makes their movements, `animals.py` and `traffic.py` the rest, and
   `pack_life.py public/world` puts them in one file. `market.py public/world/street.json` decides who stands where.

`land.py` holds the ten buildings, `street.py` everything between them, `stalls.py` the bazaar stalls,
`interiors.py` the rooms, and `inside.py` and `textiles.py` their furniture, cloth and walls.

## Credits

Props, materials and skies: [Poly Haven](https://polyhaven.com) (CC0). People:
[MakeHuman and MPFB](https://static.makehumancommunity.org) (CC0 assets). Their movements: the
[CMU Graphics Lab Motion Capture Database](http://mocap.cs.cmu.edu), created with funding from NSF EIA-0196217.

Animals, all from Sketchfab under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), simplified and recoloured for this site:
- [dog walk](https://sketchfab.com/3d-models/0972e51c873e4956a5da30e7668cd5d5) by a850366
- [Animated Dog, Shiba Inu](https://sketchfab.com/3d-models/9abfce885a834399b2c3ccaed51cd474) by quander
- [cat Walk](https://sketchfab.com/3d-models/fc6e597a81ce4dc291dcca6a9e6888ba) by erinaekasyaharani
- [Cow+motions](https://sketchfab.com/3d-models/cfacf56db7934b6cb7382fd1c3e428f1) by Kapi777
- [Crow](https://sketchfab.com/3d-models/d5a9b0df4da3493688b63ce42c8a83e2) by alexanders823
- [Pigeon](https://sketchfab.com/3d-models/5884a0f5200c44ceaa7d0399bea577f9) by FourthGreen

Everything else was modelled for this site.
