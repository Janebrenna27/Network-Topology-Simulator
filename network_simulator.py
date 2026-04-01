import tkinter as tk
from tkinter import ttk
import math
import time
import random
from collections import deque

# ── Constants ──────────────────────────────────────────────────────────────────
CANVAS_W, CANVAS_H = 700, 420
NODE_R = 22
PACKET_R = 8
PACKET_SPEED = 4          # pixels per frame
FRAME_MS = 16             # ~60 fps

COLORS = {
    "bg":          "#F8F7F4",
    "canvas_bg":   "#EEECEA",
    "edge":        "#B4B2A9",
    "edge_fail":   "#F09595",
    "node_fill":   "#E6F1FB",
    "node_stroke": "#185FA5",
    "node_text":   "#0C447C",
    "hub_fill":    "#EAF3DE",
    "hub_stroke":  "#3B6D11",
    "hub_text":    "#27500A",
    "sel_fill":    "#FAEEDA",
    "sel_stroke":  "#854F0B",
    "sel_text":    "#633806",
    "fail_fill":   "#FCEBEB",
    "fail_stroke": "#A32D2D",
    "fail_text":   "#791F1F",
    "packet":      "#D85A30",
    "packet_out":  "#FFFFFF",
    "log_ok":      "#1D9E75",
    "log_fail":    "#E24B4A",
    "log_info":    "#185FA5",
    "log_normal":  "#5F5E5A",
    "btn_bg":      "#FFFFFF",
    "btn_fg":      "#3d3d3a",
    "accent_bg":   "#1D9E75",
    "accent_fg":   "#FFFFFF",
    "danger_bg":   "#FCEBEB",
    "danger_fg":   "#A32D2D",
}


# ── Node ───────────────────────────────────────────────────────────────────────
class Node:
    def __init__(self, nid, x, y, label, is_hub=False):
        self.id = nid
        self.x = x
        self.y = y
        self.label = label
        self.is_hub = is_hub
        self.failed = False


# ── Packet ─────────────────────────────────────────────────────────────────────
class Packet:
    def __init__(self, path, nodes):
        self.path = path
        self.nodes = nodes
        self.step = 0
        self.px = float(nodes[path[0]].x)
        self.py = float(nodes[path[0]].y)
        self.done = False

    def advance(self):
        if self.step >= len(self.path) - 1:
            self.done = True
            return
        target = self.nodes[self.path[self.step + 1]]
        dx = target.x - self.px
        dy = target.y - self.py
        dist = math.hypot(dx, dy)
        if dist <= PACKET_SPEED:
            self.px = target.x
            self.py = target.y
            self.step += 1
            if self.step >= len(self.path) - 1:
                self.done = True
        else:
            self.px += dx / dist * PACKET_SPEED
            self.py += dy / dist * PACKET_SPEED


# ── Main application ───────────────────────────────────────────────────────────
class NetworkSimulator(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Network Topology Simulator")
        self.resizable(False, False)
        self.configure(bg=COLORS["bg"])

        self.topo = "bus"
        self.fail_mode = False
        self.selected_node = None
        self.nodes = []
        self.edges = []
        self.packets = []
        self.pkt_count = 0
        self.animating = False

        self._build_ui()
        self._build_topology("bus")
        self._draw()
        self._log("Simulator ready. Choose a topology, click nodes, send data!", "info")

    # ── UI ─────────────────────────────────────────────────────────────────────
    def _build_ui(self):
        toolbar = tk.Frame(self, bg=COLORS["bg"], pady=8, padx=12)
        toolbar.pack(fill="x")

        tk.Label(toolbar, text="Topology:", bg=COLORS["bg"],
                 fg=COLORS["log_normal"], font=("Helvetica", 11)).pack(side="left", padx=(0, 6))

        self.topo_btns = {}
        for name in ("Bus", "Star", "Ring", "Mesh"):
            b = tk.Button(
                toolbar, text=name,
                command=lambda n=name.lower(): self._switch_topo(n),
                bg=COLORS["btn_bg"], fg=COLORS["btn_fg"],
                relief="flat", bd=0, padx=12, pady=4,
                font=("Helvetica", 11), cursor="hand2",
                activebackground="#E6F1FB", activeforeground=COLORS["node_stroke"],
            )
            b.pack(side="left", padx=3)
            self.topo_btns[name.lower()] = b

        self.btn_reset = tk.Button(
            toolbar, text="↺  Reset", command=self._reset,
            bg=COLORS["btn_bg"], fg=COLORS["btn_fg"],
            relief="flat", bd=0, padx=12, pady=4,
            font=("Helvetica", 11), cursor="hand2",
            activebackground=COLORS["canvas_bg"])
        self.btn_reset.pack(side="right", padx=3)

        self.btn_fail = tk.Button(
            toolbar, text="✕  Fail Node", command=self._toggle_fail_mode,
            bg=COLORS["btn_bg"], fg=COLORS["log_fail"],
            relief="flat", bd=0, padx=12, pady=4,
            font=("Helvetica", 11), cursor="hand2",
            activebackground=COLORS["danger_bg"])
        self.btn_fail.pack(side="right", padx=3)

        self.btn_send = tk.Button(
            toolbar, text="▶  Send Data", command=self._send_data,
            bg=COLORS["accent_bg"], fg=COLORS["accent_fg"],
            relief="flat", bd=0, padx=14, pady=4,
            font=("Helvetica", 11, "bold"), cursor="hand2",
            activebackground="#0F6E56", activeforeground="#FFFFFF")
        self.btn_send.pack(side="right", padx=3)

        self.canvas = tk.Canvas(
            self, width=CANVAS_W, height=CANVAS_H,
            bg=COLORS["canvas_bg"], highlightthickness=0)
        self.canvas.pack(padx=12, pady=0)
        self.canvas.bind("<Button-1>", self._on_canvas_click)

        # Status bar
        status_bar = tk.Frame(self, bg=COLORS["bg"], padx=12, pady=6)
        status_bar.pack(fill="x")
        self.lbl_topo   = self._stat_badge(status_bar, "Topology", "Bus")
        self.lbl_nodes  = self._stat_badge(status_bar, "Nodes", "5")
        self.lbl_status = self._stat_badge(status_bar, "Status", "Idle")
        self.lbl_pkts   = self._stat_badge(status_bar, "Packets sent", "0")

        tk.Label(
            self,
            text="Click a node → select source.  Click another → send packet.  Fail Mode → click node to toggle failure.",
            bg=COLORS["bg"], fg="#888780", font=("Helvetica", 10)
        ).pack(pady=(0, 4))

        log_frame = tk.Frame(self, bg=COLORS["bg"], padx=12)
        log_frame.pack(fill="x", pady=(0, 12))

        self.log_text = tk.Text(
            log_frame, height=5, bg=COLORS["btn_bg"],
            fg=COLORS["log_normal"], font=("Courier", 10),
            relief="flat", bd=0, state="disabled",
            highlightthickness=1, highlightbackground="#D3D1C7")
        self.log_text.pack(fill="x")
        self.log_text.tag_config("ok",   foreground=COLORS["log_ok"])
        self.log_text.tag_config("fail", foreground=COLORS["log_fail"])
        self.log_text.tag_config("info", foreground=COLORS["log_info"])

        self._highlight_topo_btn("bus")

    def _stat_badge(self, parent, label, value):
        f = tk.Frame(parent, bg="#E8E6DF", padx=10, pady=4)
        f.pack(side="left", padx=(0, 8))
        tk.Label(f, text=label + ": ", bg="#E8E6DF", fg="#888780",
                 font=("Helvetica", 10)).pack(side="left")
        lbl = tk.Label(f, text=value, bg="#E8E6DF", fg=COLORS["btn_fg"],
                       font=("Helvetica", 10, "bold"))
        lbl.pack(side="left")
        return lbl

    def _highlight_topo_btn(self, active):
        for name, btn in self.topo_btns.items():
            if name == active:
                btn.config(bg=COLORS["node_stroke"], fg="#FFFFFF")
            else:
                btn.config(bg=COLORS["btn_bg"], fg=COLORS["btn_fg"])

    # ── Topology builders ──────────────────────────────────────────────────────
    def _build_topology(self, t):
        self.nodes = []
        self.edges = []
        cx, cy = CANVAS_W // 2, CANVAS_H // 2

        if t == "bus":
            xs = [80, 190, 310, 430, 560]
            for i, x in enumerate(xs):
                self.nodes.append(Node(i, x, cy, f"N{i+1}"))
            for i in range(len(xs) - 1):
                self.edges.append((i, i + 1))

        elif t == "star":
            self.nodes.append(Node(0, cx, cy, "Hub", is_hub=True))
            n, r = 6, 145
            for i in range(n):
                a = (i / n) * math.tau - math.pi / 2
                self.nodes.append(Node(i + 1,
                    int(cx + r * math.cos(a)), int(cy + r * math.sin(a)), f"N{i+1}"))
                self.edges.append((0, i + 1))

        elif t == "ring":
            n, r = 6, 145
            for i in range(n):
                a = (i / n) * math.tau - math.pi / 2
                self.nodes.append(Node(i,
                    int(cx + r * math.cos(a)), int(cy + r * math.sin(a)), f"N{i+1}"))
            for i in range(n):
                self.edges.append((i, (i + 1) % n))

        elif t == "mesh":
            positions = [
                (cx, 50), (cx - 180, 130), (cx + 180, 130),
                (cx - 220, 300), (cx, 300), (cx + 220, 300),
            ]
            for i, (x, y) in enumerate(positions):
                self.nodes.append(Node(i, x, y, f"N{i+1}"))
            for a, b in [(0,1),(0,2),(1,2),(1,3),(1,4),(2,4),(2,5),(3,4),(4,5),(0,3),(0,5)]:
                self.edges.append((a, b))

    # ── Drawing ────────────────────────────────────────────────────────────────
    def _draw(self):
        c = self.canvas
        c.delete("all")

        if self.topo == "bus":
            by = CANVAS_H // 2 + 55
            c.create_line(40, by, CANVAS_W - 40, by,
                          fill=COLORS["edge"], width=3)
            c.create_text(CANVAS_W // 2, by + 16,
                          text="shared bus", fill=COLORS["edge"],
                          font=("Helvetica", 10))
            for node in self.nodes:
                c.create_line(node.x, node.y + NODE_R, node.x, by,
                              fill=COLORS["edge"], width=1.5, dash=(4, 3))

        for a_id, b_id in self.edges:
            a, b = self.nodes[a_id], self.nodes[b_id]
            blocked = a.failed or b.failed
            c.create_line(a.x, a.y, b.x, b.y,
                          fill=COLORS["edge_fail"] if blocked else COLORS["edge"],
                          width=1 if blocked else 1.5,
                          dash=(4, 4) if blocked else ())

        for pkt in self.packets:
            r = PACKET_R
            c.create_oval(pkt.px - r, pkt.py - r, pkt.px + r, pkt.py + r,
                          fill=COLORS["packet"], outline=COLORS["packet_out"], width=2)

        for node in self.nodes:
            is_sel = (self.selected_node == node.id)
            if node.failed:
                fill, stroke, tc = COLORS["fail_fill"], COLORS["fail_stroke"], COLORS["fail_text"]
            elif is_sel:
                fill, stroke, tc = COLORS["sel_fill"], COLORS["sel_stroke"], COLORS["sel_text"]
            elif node.is_hub:
                fill, stroke, tc = COLORS["hub_fill"], COLORS["hub_stroke"], COLORS["hub_text"]
            else:
                fill, stroke, tc = COLORS["node_fill"], COLORS["node_stroke"], COLORS["node_text"]

            c.create_oval(node.x - NODE_R, node.y - NODE_R,
                          node.x + NODE_R, node.y + NODE_R,
                          fill=fill, outline=stroke, width=2 if is_sel else 1.5)
            if node.failed:
                d = 10
                c.create_line(node.x-d, node.y-d, node.x+d, node.y+d,
                               fill=stroke, width=2)
                c.create_line(node.x+d, node.y-d, node.x-d, node.y+d,
                               fill=stroke, width=2)
            c.create_text(node.x, node.y, text=node.label, fill=tc,
                          font=("Helvetica", 11, "bold" if node.is_hub else "normal"))

    # ── BFS ────────────────────────────────────────────────────────────────────
    def _bfs(self, src, dst):
        adj = {n.id: [] for n in self.nodes}
        for a_id, b_id in self.edges:
            if not self.nodes[a_id].failed and not self.nodes[b_id].failed:
                adj[a_id].append(b_id)
                adj[b_id].append(a_id)
        visited = {src: None}
        q = deque([src])
        while q:
            cur = q.popleft()
            if cur == dst:
                path, c = [], dst
                while c is not None:
                    path.append(c)
                    c = visited[c]
                path.reverse()
                return path
            for nb in adj[cur]:
                if nb not in visited:
                    visited[nb] = cur
                    q.append(nb)
        return None

    # ── Actions ────────────────────────────────────────────────────────────────
    def _switch_topo(self, name):
        self.topo = name
        self._highlight_topo_btn(name)
        counts = {"bus": 5, "star": 7, "ring": 6, "mesh": 6}
        self.lbl_topo.config(text=name.capitalize())
        self.lbl_nodes.config(text=str(counts[name]))
        self._reset_state()
        self._log(f"Switched to {name.capitalize()} topology", "info")

    def _reset(self):
        self._reset_state()
        self._log(f"Reset: {self.topo.capitalize()} topology", "info")

    def _reset_state(self):
        self.packets.clear()
        self.selected_node = None
        self.fail_mode = False
        self.animating = False
        self.pkt_count = 0
        self.btn_fail.config(text="✕  Fail Node",
                             bg=COLORS["btn_bg"], fg=COLORS["log_fail"])
        self._build_topology(self.topo)
        self._update_status("Idle")
        self.lbl_pkts.config(text="0")
        self._draw()

    def _toggle_fail_mode(self):
        self.fail_mode = not self.fail_mode
        if self.fail_mode:
            self.btn_fail.config(text="✕  Click a node",
                                  bg=COLORS["danger_bg"], fg=COLORS["fail_stroke"])
            self._update_status("Fail mode — click node to toggle")
        else:
            self.btn_fail.config(text="✕  Fail Node",
                                  bg=COLORS["btn_bg"], fg=COLORS["log_fail"])
            self._update_status("Idle")

    def _send_data(self):
        active = [n for n in self.nodes if not n.failed]
        if len(active) < 2:
            self._log("Not enough active nodes.", "fail")
            return
        if self.selected_node is not None:
            src = self.nodes[self.selected_node]
            if src.failed:
                self._log(f"{src.label} is failed — pick another source.", "fail")
                self.selected_node = None
                self._draw()
                return
            dst = random.choice([n for n in active if n.id != src.id])
        else:
            src = random.choice(active)
            dst = random.choice([n for n in active if n.id != src.id])
        self._launch_packet(src.id, dst.id)

    def _launch_packet(self, src_id, dst_id):
        path = self._bfs(src_id, dst_id)
        if path is None:
            self._log(
                f"No path: {self.nodes[src_id].label} → {self.nodes[dst_id].label}  — partitioned!",
                "fail")
            self._update_status("Partitioned")
            self._draw()
            return
        self.pkt_count += 1
        self.lbl_pkts.config(text=str(self.pkt_count))
        self.packets.append(Packet(path, self.nodes))
        hops = " → ".join(self.nodes[i].label for i in path)
        self._log(f"Packet #{self.pkt_count}: {hops}", "info")
        self._update_status("Transmitting")
        self.selected_node = None
        if not self.animating:
            self._animate()

    def _on_canvas_click(self, event):
        hit = next((n for n in self.nodes
                    if math.hypot(n.x - event.x, n.y - event.y) <= NODE_R + 4), None)
        if hit is None:
            self.selected_node = None
            self._draw()
            return

        if self.fail_mode:
            hit.failed = not hit.failed
            self._log(f"Node {hit.label} {'failed ✕' if hit.failed else 'recovered ✓'}",
                      "fail" if hit.failed else "ok")
            self._draw()
            return

        if self.selected_node is None:
            if hit.failed:
                self._log(f"{hit.label} is failed — choose a healthy node.", "fail")
                return
            self.selected_node = hit.id
            self._log(f"Source: {hit.label} (click destination to send)", "info")
            self._draw()
        elif self.selected_node == hit.id:
            self.selected_node = None
            self._draw()
        else:
            if hit.failed:
                self._log(f"{hit.label} is failed — pick a healthy destination.", "fail")
                return
            src_id = self.selected_node
            self.selected_node = None
            self._launch_packet(src_id, hit.id)

    # ── Animation ──────────────────────────────────────────────────────────────
    def _animate(self):
        self.animating = True
        for pkt in self.packets:
            pkt.advance()
        done = [p for p in self.packets if p.done]
        for p in done:
            self._log(f"Arrived at {self.nodes[p.path[-1]].label} ✓", "ok")
        self.packets = [p for p in self.packets if not p.done]
        self._draw()
        if self.packets:
            self.after(FRAME_MS, self._animate)
        else:
            self.animating = False
            self._update_status("Idle")

    # ── Helpers ────────────────────────────────────────────────────────────────
    def _update_status(self, text):
        self.lbl_status.config(text=text)

    def _log(self, msg, tag=""):
        self.log_text.config(state="normal")
        ts = time.strftime("%H:%M:%S")
        self.log_text.insert("end", f"[{ts}] {msg}\n", tag)
        self.log_text.see("end")
        lines = int(self.log_text.index("end-1c").split(".")[0])
        if lines > 200:
            self.log_text.delete("1.0", f"{lines - 200}.0")
        self.log_text.config(state="disabled")


# ── Entry point ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = NetworkSimulator()
    app.mainloop()
