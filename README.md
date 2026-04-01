# Network Topology Simulator

A desktop application that lets students visually simulate and interact with
four core network topologies — **Bus**, **Star**, **Ring**, and **Mesh** —
with real-time data transfer animation and node failure simulation.

> Built with Python 3 and Tkinter. No external libraries required.

---

## Features

- Simulate Bus, Star, Ring, and Mesh topologies with accurate node layouts
- Animate data packets traveling hop-by-hop along the shortest path
- Click any two nodes to manually send a packet between them
- Toggle node failures at runtime and observe how each topology responds
- BFS (Breadth-First Search) automatically reroutes packets around failed nodes
- Live timestamped event log — every packet, hop, arrival, and failure recorded
- Network partition detection when no path exists between nodes
- Status bar showing topology, node count, status, and total packets sent
- Reset button restores all nodes to healthy state instantly

---

## Requirements

- Python 3.x
- Tkinter (included with standard Python on Windows and macOS)

### Install Tkinter on Linux

```bash
# Ubuntu / Debian
sudo apt install python3-tk

# Fedora
sudo dnf install python3-tkinter

# macOS (Homebrew)
brew install python-tk
```

Verify Tkinter is working:

```bash
python3 -m tkinter
```

A small test window should appear. If it does, everything is ready.

---

## Installation

```bash
git clone https://github.com/YOUR-USERNAME/network-topology-simulator.git
cd network-topology-simulator
```

No additional installation needed — uses only Python's standard library.

---

## Run

```bash
python network_simulator.py
```

---

## How to Use

| Step | Action |
|------|--------|
| 1 | Select a topology — **Bus**, **Star**, **Ring**, or **Mesh** |
| 2 | Click a node to select it as the **source** (turns amber) |
| 3 | Click another node as the **destination** — packet animates along shortest path |
| 4 | Click **Send Data** without selecting to send a random packet |
| 5 | Click **Fail Node**, then click any node to simulate hardware failure |
| 6 | Send data again — simulator reroutes or reports a partition |
| 7 | Click **Reset** to restore all nodes |

---

## Topology Behaviour Under Failure

| Topology | Structure | Failure Impact |
|----------|-----------|----------------|
| **Bus** | All nodes share one backbone cable | Failure breaks the backbone — nodes beyond it cannot communicate |
| **Star** | All nodes connect only to a central hub | Hub failure instantly isolates all nodes |
| **Ring** | Each node connects to exactly two neighbours | One failure reroutes the long way; two failures partition the network |
| **Mesh** | Every node has multiple direct connections | Redundant paths allow routing around most failures |

---

## Project Structure

```
network-topology-simulator/
├── network_simulator.py   # Main application — run this
└── README.md              # This file
```

### Key Classes

| Class | Responsibility |
|-------|---------------|
| `Node` | Stores position, label, hub status, and failed state |
| `Packet` | Stores path, current pixel position, and frame-by-frame movement |
| `NetworkSimulator` | Main Tkinter window — UI, topology building, drawing, BFS, animation |

---

## How Pathfinding Works

The simulator uses **Breadth-First Search (BFS)** to find the shortest path
(fewest hops) between any two nodes.

When a node is marked as failed it is excluded from the adjacency list before
BFS runs, so the algorithm naturally routes around it. If no path exists at
all, the simulator reports a **network partition**.

BFS guarantees the shortest path in an unweighted graph, making it ideal for
hop-count based routing simulation.

---

## Screenshots

> _Add screenshots of each topology here after cloning_

---

## License

This project is licensed under the [MIT License](LICENSE).

---

## Topics

`python` `tkinter` `networking` `topology` `simulation` `bfs`
`computer-networks` `educational` `graph-algorithms`
