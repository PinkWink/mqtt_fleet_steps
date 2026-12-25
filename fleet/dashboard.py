#!/usr/bin/env python3
"""The fleet dashboard: the map of the Pink Factory with every robot on it.

    python3 fleet/dashboard.py

No ROS 2 here: positions, health and results come over MQTT, the map and the stops are
two files of the repository. Click a robot, then a stop: the dashboard sends a command.
"""
import json
import math
import os
import time
import tkinter as tk

import yaml

from who import BROKER, HERE, PORT, QOS, Roster, topic

FACTORY = os.path.join(HERE, "..", "ros2_ws", "src", "pink_factory")
MAP = os.path.join(FACTORY, "maps", "pink_factory.pgm")
MAP_ORIGIN, MAP_RES = (-3.125, -2.125), 0.05      # from maps/pink_factory.yaml, meters
ZOOM = 8                                          # screen pixels per map pixel
COLOR = {"ok": "#3ecf7a", "silent": "#f0b429", "offline": "#8a8f98"}
SHOWN = ("charge", "receive", "ship", "shelf")    # the stops that get a name on the map


class Fleet(Roster):
    """The roster of episode 11, plus results and a way to send commands."""

    def __init__(self):
        super().__init__(client_id="dashboard")
        self.results = []                         # the newest results, as text
        self.sent = 0

    def on_connect(self, client, userdata, flags, rc):
        super().on_connect(client, userdata, flags, rc)
        client.subscribe(topic("+", "result"), qos=QOS["result"])

    def on_message(self, client, userdata, msg):
        if msg.topic.endswith("/result"):
            name = msg.topic.split("/")[1]
            r = json.loads(msg.payload)
            how = "ok" if r.get("ok") else r.get("error", "failed")
            self.note(f"{name} {r.get('goal')}: {how}")
        else:
            super().on_message(client, userdata, msg)

    def send(self, name, goal):
        self.sent += 1
        cmd = {"id": int(time.time()) % 100000 * 10 + self.sent % 10, "goal": goal}
        self.client.publish(topic(name, "cmd"), json.dumps(cmd), qos=QOS["cmd"])
        self.note(f"{name} {goal}: sent")

    def note(self, text):
        self.results = self.results[-5:] + [f"{time.strftime('%H:%M:%S')}  {text}"]


class Dashboard:
    def __init__(self):
        self.fleet = Fleet()
        nodes = os.path.join(FACTORY, "config", "nodes.yaml")
        self.stops = yaml.safe_load(open(nodes))["nodes"]
        self.selected = None                      # the robot the next click commands

        self.win = tk.Tk()
        self.win.title("Fleet dashboard")
        self.win.geometry("1502x870")
        self.win.configure(bg="#14161c")
        self.map = tk.PhotoImage(file=MAP).zoom(ZOOM)
        self.canvas = tk.Canvas(self.win, width=self.map.width(),
                                height=self.map.height(), highlightthickness=0)
        self.canvas.place(x=20, y=20)
        self.canvas.bind("<Button-1>", self.on_click)
        text = dict(justify="left", anchor="nw", bg="#14161c")
        mono = "DejaVu Sans Mono"
        self.side = tk.Label(self.win, font=(mono, 15), fg="#f2f2f4", **text)
        self.side.place(x=1045, y=20, width=440, height=680)
        self.log = tk.Label(self.win, font=(mono, 14), fg="#c8ccd4", **text)
        self.log.place(x=20, y=715, width=1460, height=150)

    def to_screen(self, x, y):
        """Map meters -> canvas pixels. The map image starts at its top left corner."""
        px = (x - MAP_ORIGIN[0]) / MAP_RES * ZOOM
        py = self.map.height() - (y - MAP_ORIGIN[1]) / MAP_RES * ZOOM
        return px, py

    def on_click(self, event):
        """A click on a robot selects it; a click on a stop sends that robot there."""
        for name, robot in self.fleet.robots.items():
            s = robot["state"]
            if s and self.near(event, s["x"], s["y"], 22):
                self.selected = name
                return
        for stop, p in self.stops.items():
            if self.selected and self.near(event, p["x"], p["y"], 18):
                self.fleet.send(self.selected, stop)
                return

    def near(self, event, x, y, pixels):
        px, py = self.to_screen(x, y)
        return abs(event.x - px) <= pixels and abs(event.y - py) <= pixels

    def draw(self):
        """Five times per second: the map, the stops, the robots, the list, the log."""
        c = self.canvas
        c.delete("all")
        c.create_image(0, 0, image=self.map, anchor="nw")
        for stop, p in self.stops.items():
            px, py = self.to_screen(p["x"], p["y"])
            c.create_rectangle(px - 5, py - 5, px + 5, py + 5, outline="#ec70aa",
                               width=2)
            if stop.startswith(SHOWN):
                c.create_text(px, py + 16, text=stop, fill="#b0308a",
                              font=("DejaVu Sans", 10))
        lines = [f"robots: {len(self.fleet.robots)}", ""]
        for name in sorted(self.fleet.robots):
            robot = self.fleet.robots[name]
            health, s = self.fleet.health(robot), robot["state"]
            mark = ">" if name == self.selected else " "
            lines.append(f"{mark} {name}   {health}")
            if s:
                self.draw_robot(name, s, COLOR[health])
                lines.append(f"    {s['status']:7s} battery {s['battery']:3d} %")
                lines.append(f"    goal {s['goal'] or '-'}")
            lines.append("")
        lines += ["click a robot,", "then a stop"]
        self.side.configure(text="\n".join(lines))
        self.log.configure(text="\n".join(self.fleet.results))
        self.win.after(200, self.draw)

    def draw_robot(self, name, s, color):
        c = self.canvas
        px, py = self.to_screen(s["x"], s["y"])
        if s["goal"] in self.stops:               # a line to where it is going
            g = self.stops[s["goal"]]
            c.create_line(px, py, *self.to_screen(g["x"], g["y"]), fill=color,
                          dash=(6, 4), width=2)
        ring = "#ffffff" if name == self.selected else "#14161c"
        c.create_oval(px - 13, py - 13, px + 13, py + 13, fill=color, outline=ring,
                      width=3)
        hx, hy = self.to_screen(s["x"] + 0.22 * math.cos(s["yaw"]),
                                s["y"] + 0.22 * math.sin(s["yaw"]))
        c.create_line(px, py, hx, hy, fill="#14161c", width=4)
        c.create_text(px, py - 24, text=name, fill="#14161c",
                      font=("DejaVu Sans", 12, "bold"))

    def run(self):
        self.fleet.client.connect(BROKER, PORT, keepalive=60)
        self.fleet.client.loop_start()            # MQTT in its thread, the window here
        self.draw()
        self.win.mainloop()
        self.fleet.client.disconnect()
        self.fleet.client.loop_stop()


if __name__ == "__main__":
    Dashboard().run()
