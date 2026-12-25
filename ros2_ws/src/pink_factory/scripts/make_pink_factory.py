#!/usr/bin/env python3
"""Pink Factory: a small logistics center for Pinky Pro robots. One layout -> world, map, stop points, a picture.

    python3 scripts/make_pink_factory.py    writes worlds/pink_factory.world, maps/pink_factory.pgm and .yaml,
                                            config/nodes.yaml and config/layout.png

Units are meters. x to the right, y up. The room is 6 x 4 m, its center is 0, 0.
"""
import os

import yaml
from PIL import Image, ImageDraw, ImageFont

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))      # the package folder
WORLDS, MAPS, CONFIG = (os.path.join(PKG, d) for d in ("worlds", "maps", "config"))
RES = 0.05                                   # map resolution
X0, Y0, X1, Y1 = -3.0, -2.0, 3.0, 2.0        # inner side of the walls
ORIGIN = (-3.125, -2.125)                    # map origin: cell borders fall on the shelf and wall faces
AISLE = 0.45                                 # narrow aisle: one robot
SHELF = (1.44, 0.24, 0.72)                   # the shelf model of pinky_gz_sim

# ---- obstacles: (name, kind, center x, center y, size x, size y, height) ------------------------------------
obstacles = []


def box(name, kind, cx, cy, sx, sy, h):
    obstacles.append((name, kind, cx, cy, sx, sy, h))


T = 0.05
box("wall_top", "wall", 0, Y1 + T / 2, X1 - X0 + 2 * T, T, 0.4)
box("wall_bottom", "wall", 0, Y0 - T / 2, X1 - X0 + 2 * T, T, 0.4)
box("wall_left", "wall", X0 - T / 2, 0, T, Y1 - Y0, 0.4)
box("wall_right", "wall", X1 + T / 2, 0, T, Y1 - Y0, 0.4)

# shelf block: four rows of two shelves, three narrow aisles between the rows, one narrow cross aisle at x = 0
ROW_Y = [1.05, 0.35, -0.35, -1.05]
SHELF_X = [-(AISLE / 2 + SHELF[0] / 2), AISLE / 2 + SHELF[0] / 2]
for r, y in enumerate(ROW_Y):
    for c, x in enumerate(SHELF_X):
        box(f"shelf_{'ABCD'[r]}{c + 1}", "shelf", x, y, SHELF[0], SHELF[1], SHELF[2])

# charging bays on the left wall: dividers make three pockets
for i, y in enumerate([1.8, 0.6, -0.6, -1.8]):
    box(f"bay_divider_{i + 1}", "divider", -2.75, y, 0.5, 0.05, 0.25)

# conveyors: receiving (in) and shipping (out) come through the right wall, a sorting line runs along the top wall
box("conveyor_in", "conveyor", 2.675, 1.0, 0.65, 0.30, 0.16)
box("conveyor_out", "conveyor", 2.675, -1.0, 0.65, 0.30, 0.16)
box("conveyor_sort", "conveyor", 0.0, 1.85, 1.6, 0.30, 0.16)

# ---- stop points: the nodes of the lane graph -----------------------------------------------------------------
LX, RX = -2.05, 2.05                     # wide lanes on the left and on the right (x of their center lines)
TY, BY = 1.45, -1.60                     # wide lanes at the top (below the sorting line) and at the bottom
AY = [0.70, 0.0, -0.70]                  # narrow aisles
nodes = {
    "charge_1": (-2.70, 1.2, 0.0, "charging bay"), "charge_2": (-2.70, 0.0, 0.0, "charging bay"), "charge_3": (-2.70, -1.2, 0.0, "charging bay"),
    "receive": (2.05, 1.0, 0.0, "in front of the receiving conveyor"), "ship": (2.05, -1.0, 0.0, "in front of the shipping conveyor"),
    "wait_nw": (LX, TY, 0.0, "corner, wide"), "wait_ne": (RX, TY, 0.0, "corner, wide"),
    "wait_sw": (LX, BY, 0.0, "corner, wide"), "wait_se": (RX, BY, 0.0, "corner, wide"),
    "cross_top": (0.0, TY, 0.0, "cross aisle meets the top lane"), "cross_bottom": (0.0, BY, 0.0, "cross aisle meets the bottom lane"),
}
for i, y in enumerate(AY):
    a = "abc"[i]
    nodes[f"aisle_{a}_west"] = (LX, y, 0.0, "entry of a narrow aisle")
    nodes[f"aisle_{a}_east"] = (RX, y, 3.1416, "entry of a narrow aisle")
    nodes[f"aisle_{a}_cross"] = (0.0, y, 0.0, "crossing of two narrow aisles")
    nodes[f"shelf_{a}_west"] = (-0.95, y, 0.0, "shelf stop in a narrow aisle")
    nodes[f"shelf_{a}_east"] = (0.95, y, 0.0, "shelf stop in a narrow aisle")
edges = [("wait_nw", "cross_top"), ("cross_top", "wait_ne"), ("wait_sw", "cross_bottom"), ("cross_bottom", "wait_se"),
         ("cross_top", "aisle_a_cross"), ("aisle_a_cross", "aisle_b_cross"), ("aisle_b_cross", "aisle_c_cross"),
         ("aisle_c_cross", "cross_bottom"),
         ("wait_nw", "aisle_a_west"), ("aisle_a_west", "aisle_b_west"), ("aisle_b_west", "aisle_c_west"), ("aisle_c_west", "wait_sw"),
         ("wait_ne", "receive"), ("receive", "aisle_a_east"), ("aisle_a_east", "aisle_b_east"), ("aisle_b_east", "aisle_c_east"),
         ("aisle_c_east", "ship"), ("ship", "wait_se"),
         ("charge_1", "wait_nw"), ("charge_2", "aisle_b_west"), ("charge_3", "wait_sw")]
for a in "abc":
    edges += [(f"aisle_{a}_west", f"shelf_{a}_west"), (f"shelf_{a}_west", f"aisle_{a}_cross"),
              (f"aisle_{a}_cross", f"shelf_{a}_east"), (f"shelf_{a}_east", f"aisle_{a}_east")]
NARROW = {tuple(sorted(e)) for e in edges if all(n.startswith(("aisle_", "shelf_")) and "_cross" in n or n.startswith("shelf_")
                                                  or (n.startswith("aisle_") and n.endswith(("west", "east"))) for n in e)
          and not (e[0].endswith(("west", "east")) and e[1].endswith(("west", "east")) and e[0].startswith("aisle") and e[1].startswith("aisle"))}
NARROW |= {tuple(sorted(e)) for e in [("cross_top", "aisle_a_cross"), ("aisle_c_cross", "cross_bottom")]}

# floor marks (no collision): name, center x, center y, size x, size y, r g b
marks = [("mark_charge_%d" % (i + 1), -2.70, y, 0.40, 0.40, 0.35, 0.80, 0.45) for i, y in enumerate([1.2, 0.0, -1.2])]
marks += [("mark_receive", 2.05, 1.0, 0.40, 0.40, 0.30, 0.55, 0.95), ("mark_ship", 2.05, -1.0, 0.40, 0.40, 0.98, 0.60, 0.20)]


# ---- world ------------------------------------------------------------------------------------------------------
def static_box(name, cx, cy, sx, sy, h, rgb, z0=0.0, collide=True):
    col = f"""
        <collision name="collision"><geometry><box><size>{sx:.3f} {sy:.3f} {h:.3f}</size></box></geometry></collision>""" if collide else ""
    r, g, b = rgb
    return f"""
    <model name="{name}">
      <static>true</static>
      <pose>{cx:.3f} {cy:.3f} {z0 + h / 2:.4f} 0 0 0</pose>
      <link name="link">{col}
        <visual name="visual">
          <geometry><box><size>{sx:.3f} {sy:.3f} {h:.3f}</size></box></geometry>
          <material><ambient>{r} {g} {b} 1</ambient><diffuse>{r} {g} {b} 1</diffuse><specular>0.1 0.1 0.1 1</specular></material>
        </visual>
      </link>
    </model>"""


LOGO = (0.0, -1.61, 1.20, 0.74)              # center x, y and size of the logo on the floor (picture ratio 1.62 : 1)
BELT_SPEED = 0.08                            # m/s
# conveyor: name -> (direction of travel as yaw, x of the belt start and end in world coordinates, y)
BELTS = {"conveyor_in": (3.1416, 2.95, 2.40, 1.0), "conveyor_out": (0.0, 2.40, 2.95, -1.0), "conveyor_sort": (0.0, -0.75, 0.75, 1.85)}
PARCEL = 0.06                                # a parcel is a cube
PARCELS = 6
STORE = (0.0, 40.0)                           # far outside the hall: where parcels wait when they are not in the scene


def conveyor(name, cx, cy, sx, sy, h):
    """A belt between two side rails on a closed base. The belt is a link of its own that the TrackController moves
    along its x axis; the model is turned so that x is the direction of travel. A stopper closes the end of the belt."""
    yaw = BELTS[name][0]
    rail = 0.03

    def part(pn, px, py, psx, psy, ph, pz, rgb, collide=True):
        r, g, b = rgb
        col = f"""
        <collision name="{pn}_collision"><pose>{px:.3f} {py:.3f} {pz + ph / 2:.4f} 0 0 0</pose><geometry><box><size>{psx:.3f} {psy:.3f} {ph:.3f}</size></box></geometry>
          <surface><friction><ode><mu>0.9</mu><mu2>0.9</mu2></ode></friction></surface></collision>""" if collide else ""
        return col + f"""
        <visual name="{pn}_visual"><pose>{px:.3f} {py:.3f} {pz + ph / 2:.4f} 0 0 0</pose>
          <geometry><box><size>{psx:.3f} {psy:.3f} {ph:.3f}</size></box></geometry>
          <material><ambient>{r} {g} {b} 1</ambient><diffuse>{r} {g} {b} 1</diffuse><specular>0.2 0.2 0.2 1</specular></material>
        </visual>"""
    pink, gray, dark = (0.90, 0.35, 0.60), (0.55, 0.57, 0.62), (0.12, 0.12, 0.14)
    frame = part("base", 0, 0, sx, sy, h - 0.05, 0.0, gray)
    frame += part("rail_a", 0, sy / 2 - rail / 2, sx, rail, 0.05, h - 0.05, pink)
    frame += part("rail_b", 0, -sy / 2 + rail / 2, sx, rail, 0.05, h - 0.05, pink)
    frame += part("stopper", sx / 2 - 0.01, 0, 0.02, sy - 2 * rail, 0.05, h - 0.05, pink)
    belt = part("belt", 0, 0, sx, sy - 2 * rail, 0.02, h - 0.05, dark)
    for k in range(int(sx / 0.1)):                 # light stripes, so that the belt reads as a belt
        belt += part(f"stripe_{k}", -sx / 2 + 0.05 + k * 0.1, 0, 0.012, sy - 2 * rail, 0.0205, h - 0.05, (0.30, 0.30, 0.34), collide=False)
    return f"""
    <model name="{name}">
      <static>true</static>
      <pose>{cx:.3f} {cy:.3f} 0 0 0 {yaw}</pose>
      <link name="frame">{frame}
      </link>
      <link name="belt">{belt}
      </link>
      <plugin filename="gz-sim-track-controller-system" name="gz::sim::systems::TrackController">
        <link>belt</link>
        <odometry_publish_frequency>1</odometry_publish_frequency>
      </plugin>
    </model>"""


def parcel(k):
    x, y = STORE[0], STORE[1] + (k - PARCELS / 2) * 0.15
    return f"""
    <model name="parcel_{k + 1}">
      <pose>{x:.3f} {y:.3f} {PARCEL / 2 + 0.001:.4f} 0 0 0</pose>
      <link name="link">
        <inertial><mass>0.03</mass><inertia><ixx>2e-5</ixx><iyy>2e-5</iyy><izz>2e-5</izz><ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial>
        <collision name="collision"><geometry><box><size>{PARCEL} {PARCEL} {PARCEL}</size></box></geometry>
          <surface><friction><ode><mu>0.9</mu><mu2>0.9</mu2></ode></friction></surface></collision>
        <visual name="visual"><geometry><box><size>{PARCEL} {PARCEL} {PARCEL}</size></box></geometry>
          <material><ambient>0.76 0.60 0.42 1</ambient><diffuse>0.76 0.60 0.42 1</diffuse><specular>0.05 0.05 0.05 1</specular></material></visual>
        <visual name="tape"><pose>0 0 {PARCEL / 2:.3f} 0 0 0</pose><geometry><box><size>{PARCEL + 0.001} 0.012 0.001</size></box></geometry>
          <material><ambient>0.9 0.35 0.6 1</ambient><diffuse>0.9 0.35 0.6 1</diffuse></material></visual>
      </link>
    </model>"""


def world(camera=False):
    s = """<?xml version="1.0" ?>
<!-- Pink Factory: generated by make_pink_factory.py - change the layout there, not here -->
<sdf version="1.8">
  <world name="pink_factory">
    <physics name="1ms" type="ignored">
      <max_step_size>0.001</max_step_size>
      <real_time_factor>1.0</real_time_factor>
    </physics>
    <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
    <plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors"><render_engine>ogre2</render_engine></plugin>
    <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
    <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
    <plugin filename="gz-sim-imu-system" name="gz::sim::systems::Imu"/>
    <scene><ambient>0.9 0.9 0.9 1</ambient><background>0.75 0.78 0.82 1</background><grid>false</grid></scene>
    <light type="directional" name="sun">
      <cast_shadows>false</cast_shadows>
      <visualize>false</visualize>
      <pose>0 0 4 0 0 0</pose>
      <diffuse>1 1 1 1</diffuse>
      <specular>0.3 0.3 0.3 1</specular>
      <direction>-0.2 0.1 -1</direction>
    </light>

    <model name="floor">
      <static>true</static>
      <link name="link">
        <collision name="collision"><geometry><plane><normal>0 0 1</normal><size>100 100</size></plane></geometry></collision>
        <!-- floor and logo use the same kind of material (a texture), so that their whites match -->
        <visual name="visual">
          <geometry><plane><normal>0 0 1</normal><size>6.1 4.1</size></plane></geometry>
          <material>
            <diffuse>1 1 1 1</diffuse><specular>0.1 0.1 0.1 1</specular>
            <pbr><metal><albedo_map>file://pf_img/floor_white.png</albedo_map></metal></pbr>
          </material>
        </visual>
        <!-- the PinkLAB logo in the wide lane at the bottom, where no shelf covers it -->
        <visual name="logo">
          <pose>LOGO_X LOGO_Y 0.002 0 0 0</pose>
          <geometry><plane><normal>0 0 1</normal><size>LOGO_W LOGO_H</size></plane></geometry>
          <material>
            <diffuse>1 1 1 1</diffuse><specular>0.1 0.1 0.1 1</specular>
            <pbr><metal><albedo_map>file://pf_img/pinklab_logo.png</albedo_map></metal></pbr>
          </material>
        </visual>
      </link>
    </model>
"""
    s = s.replace("LOGO_X", str(LOGO[0])).replace("LOGO_Y", str(LOGO[1])).replace("LOGO_W", str(LOGO[2])).replace("LOGO_H", str(LOGO[3]))
    for name, kind, cx, cy, sx, sy, h in obstacles:
        if kind == "shelf":
            # the model's link sits 0.2 m before its origin
            s += f"""
    <include>
      <uri>model://shelf</uri>
      <name>{name}</name>
      <pose>{cx + 0.2:.3f} {cy:.3f} 0 0 0 0</pose>
    </include>"""
        elif kind == "conveyor":
            s += conveyor(name, cx, cy, sx, sy, h)
        else:
            s += static_box(name, cx, cy, sx, sy, h, (0.93, 0.93, 0.95) if kind == "wall" else (0.90, 0.35, 0.60))
    for k in range(PARCELS):
        s += parcel(k)
    # the stored parcels stand on the big collision plane of the model "floor", 40 m away
    for name, cx, cy, sx, sy, r, g, b in marks:
        s += static_box(name, cx, cy, sx, sy, 0.004, (r, g, b), z0=0.003, collide=False)
    if camera:                                     # only for the picture from above
        s += """
    <model name="top_camera">
      <static>true</static>
      <pose>0 0 6.2 0 1.5708 1.5708</pose>
      <link name="link">
        <sensor name="top_camera" type="camera">
          <camera><horizontal_fov>0.95</horizontal_fov><image><width>1920</width><height>1280</height></image><clip><near>0.1</near><far>20</far></clip></camera>
          <always_on>1</always_on><update_rate>2</update_rate><topic>top_camera</topic>
        </sensor>
      </link>
    </model>"""
    return s + "\n  </world>\n</sdf>\n"


# ---- map ----------------------------------------------------------------------------------------------------------
def make_map():
    w = round((X1 - X0 + 0.25) / RES)
    h = round((Y1 - Y0 + 0.25) / RES)
    im = Image.new("L", (w, h), 254)
    px = im.load()
    for name, kind, cx, cy, sx, sy, _ in obstacles:
        for j in range(h):
            for i in range(w):
                x0, y0 = ORIGIN[0] + i * RES, ORIGIN[1] + j * RES
                ox = min(x0 + RES, cx + sx / 2) - max(x0, cx - sx / 2)
                oy = min(y0 + RES, cy + sy / 2) - max(y0, cy - sy / 2)
                if ox > 0 and oy > 0 and ox * oy > 0.2 * RES * RES:
                    px[i, h - 1 - j] = 0
    for j in range(h):                              # outside the walls: unknown
        for i in range(w):
            x, y = ORIGIN[0] + (i + 0.5) * RES, ORIGIN[1] + (j + 0.5) * RES
            if (x < X0 - T or x > X1 + T or y < Y0 - T or y > Y1 + T) and px[i, h - 1 - j] != 0:
                px[i, h - 1 - j] = 205
    im.save(os.path.join(MAPS, "pink_factory.pgm"))
    with open(os.path.join(MAPS, "pink_factory.yaml"), "w") as f:
        f.write(f"image: pink_factory.pgm\nmode: trinary\nresolution: {RES}\norigin: [{ORIGIN[0]}, {ORIGIN[1]}, 0]\n"
                "negate: 0\noccupied_thresh: 0.65\nfree_thresh: 0.25\n")
    return im


def picture(im):
    k = 24
    big = im.resize((im.width * k, im.height * k), Image.NEAREST).convert("RGB")
    d = ImageDraw.Draw(big)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 26)
    except OSError:
        font = ImageFont.load_default()

    def P(x, y):
        return ((x - ORIGIN[0]) / RES * k, big.height - (y - ORIGIN[1]) / RES * k)
    for a, b in edges:
        narrow = tuple(sorted((a, b))) in NARROW
        d.line([P(*nodes[a][:2]), P(*nodes[b][:2])], fill=(220, 60, 140) if narrow else (60, 120, 220), width=7 if narrow else 4)
    for n, (x, y, yaw, what) in nodes.items():
        cx, cy = P(x, y)
        d.ellipse((cx - 11, cy - 11, cx + 11, cy + 11), fill=(30, 30, 30))
        d.text((cx + 14, cy - 34), n, fill=(0, 0, 0), font=font)
    big.save(os.path.join(CONFIG, "layout.png"))


if __name__ == "__main__":
    for d in (WORLDS, MAPS, CONFIG):
        os.makedirs(d, exist_ok=True)
    with open(os.path.join(WORLDS, "pink_factory.world"), "w") as f:
        f.write(world())
    with open(os.path.join(WORLDS, "pink_factory_camera.world"), "w") as f:      # with a camera above, for pictures
        f.write(world(camera=True))
    im = make_map()
    with open(os.path.join(CONFIG, "nodes.yaml"), "w") as f:
        yaml.safe_dump({"frame": "map", "narrow_aisle_width": AISLE, "belt_speed": BELT_SPEED, "parcel_size": PARCEL,
                        "parcels": [f"parcel_{k + 1}" for k in range(PARCELS)], "parcel_store": list(STORE),
                        "belts": {n: {"yaw": v[0], "start_x": v[1], "end_x": v[2], "y": v[3], "top_z": 0.13,
                                      "cmd_topic": f"/model/{n}/link/belt/track_cmd_vel"} for n, v in BELTS.items()},
                        "nodes": {n: {"x": x, "y": y, "yaw": yaw, "what": what} for n, (x, y, yaw, what) in nodes.items()},
                        "edges": [{"from": a, "to": b, "narrow": tuple(sorted((a, b))) in NARROW} for a, b in edges]},
                       f, sort_keys=False)
    picture(im)
    print(len(obstacles), "obstacles,", len(nodes), "nodes,", len(edges), "edges,", sum(tuple(sorted(e)) in NARROW for e in edges), "narrow; map", im.size)
