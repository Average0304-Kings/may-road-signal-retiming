import os, sys
sys.path.append(os.path.join(os.environ["SUMO_HOME"], "tools"))
import sumolib

NET = "network/may-road.net.xml"
OUT = "demand/test_all_turns.rou.xml"

CARS_PER_MOVEMENT = 10   # change this number to add more or fewer cars
GAP = 30                 # seconds between waves of cars

net = sumolib.net.readNet(NET)

# the signalised junction with the most approaches = your main intersection
tls = [n for n in net.getNodes() if n.getType() == "traffic_light"]
node = max(tls, key=lambda n: len(n.getIncoming()))
print("Junction:", node.getID())

movements = []
for inc in node.getIncoming():
    if not inc.allows("passenger"):
        continue
    for out in inc.getOutgoing():
        if not out.allows("passenger"):
            continue
        if out.getToNode() == inc.getFromNode():   # skip U-turns
            continue
        print(f"{inc.getName() or '?'} ({inc.getID()}) -> {out.getName() or '?'} ({out.getID()})")
        movements.append((inc.getID(), out.getID()))

trips = []
for wave in range(CARS_PER_MOVEMENT):
    for m, (a, b) in enumerate(movements):
        trips.append((wave * GAP + m * 2, a, b))   # movements offset by 2 s within each wave
trips.sort()

with open(OUT, "w") as f:
    f.write("<routes>\n")
    f.write('    <vType id="car" vClass="passenger"/>\n')
    for i, (dep, a, b) in enumerate(trips):
        f.write(f'    <trip id="m{i}" type="car" depart="{dep}" from="{a}" to="{b}" departLane="best"/>\n')
    f.write("</routes>\n")

print(f"Wrote {len(trips)} trips to {OUT}")