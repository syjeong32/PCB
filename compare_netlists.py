"""Compare pins in a Capture PSTXNET or Telesis export and an Allegro netlist."""
import argparse
from collections import defaultdict
from pathlib import Path
import re
import sys


def read_pst(source, path):
    pins = {}
    net = None
    lines = iter(line.strip() for line in source.splitlines() if line.strip())
    for line in lines:
        keyword = line.split()[0].upper()
        if keyword == "NET_NAME":
            value = line[len(keyword):].strip() or next(lines, "")
            match = re.fullmatch(r"'([^']+)'", value)
            if not match:
                raise ValueError("Invalid NET_NAME in {}: {}".format(path, value))
            net = match.group(1)
        elif keyword == "NODE_NAME":
            fields = line.split()
            if len(fields) != 3 or net is None:
                raise ValueError("Invalid NODE_NAME in {}: {}".format(path, line))
            member = ".".join(field.strip("'") for field in fields[1:])
            if member in pins and pins[member] != net:
                raise ValueError("Conflicting nets for {} in {}".format(member, path))
            pins[member] = net
        elif line.upper() == "END.":
            if pins:
                return pins
            break
    raise ValueError("Empty or incomplete PSTXNET file: " + str(path))


def read_nets(path):
    raw = Path(path).read_bytes()
    try:
        source = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        source = raw.decode("cp949")
    if re.search(r"(?im)^\s*FILE_TYPE\s*=\s*EXPANDEDNETLIST\s*;", source):
        return read_pst(source, path)
    # Telesis marks wrapped records with a comma before the line break.
    source = re.sub(r",[ \t]*\r?\n[ \t]*", " ", source)
    section = ""
    pins = {}
    for line in source.splitlines():
        line = line.strip()
        if line.startswith("$"):
            section = line.upper()
        elif section == "$NETS" and line:
            name, sep, members = line.partition(";")
            net = name.strip().strip("'").strip('"')
            if not sep or not net or not members.split():
                raise ValueError("Invalid net record in {}: {}".format(path, line))
            for member in members.split():
                ref, dot, pin = member.rpartition(".")
                if not ref or not dot or not pin:
                    raise ValueError("Invalid pin in {}: {}".format(path, member))
                if member in pins:
                    raise ValueError("Repeated pin in {}: {}".format(path, member))
                pins[member] = net
    if not pins or section != "$END":
        raise ValueError("Expected complete Telesis $NETS ... $END in " + str(path))
    return pins


def groups(pins):
    result = defaultdict(set)
    for pin, net in pins.items():
        result[net].add(pin)
    return result


def compare(schematic, board):
    sch_groups, pcb_groups = groups(schematic), groups(board)
    print("SCHEMATIC: {} nets, {} pins".format(len(sch_groups), len(schematic)))
    print("PCB:       {} nets, {} pins".format(len(pcb_groups), len(board)))
    for side, left, right in [("SCHEMATIC_ONLY", schematic, board),
                              ("PCB_ONLY", board, schematic)]:
        for pin in sorted(left.keys() - right.keys()):
            print(side, pin, left[pin], sep="\t")
    seen = set()
    different = schematic.keys() != board.keys()
    for pin in sorted(schematic.keys() & board.keys()):
        sch, pcb = schematic[pin], board[pin]
        if (sch, pcb) in seen:
            continue
        seen.add((sch, pcb))
        if sch_groups[sch] != pcb_groups[pcb]:
            different = True
            print("CONNECTION_DIFF", "SCH=" + sch, "PCB=" + pcb,
                  "common=" + ",".join(sorted(sch_groups[sch] & pcb_groups[pcb])),
                  "only_on_sch_net=" + ",".join(sorted(sch_groups[sch] - pcb_groups[pcb])),
                  "only_on_pcb_net=" + ",".join(sorted(pcb_groups[pcb] - sch_groups[sch])),
                  sep="\t")
        elif sch != pcb:
            print("NAME_ONLY", sch, pcb, sep="\t")
    print("CONNECTIVITY: " + ("DIFFERENT" if different else "MATCH"))
    return int(different)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("schematic", help="Capture pstxnet.dat or Telesis .net")
    parser.add_argument("board", help="Allegro Netlist w/Properties .txt")
    args = parser.parse_args()
    try:
        sys.exit(compare(read_nets(args.schematic), read_nets(args.board)))
    except (ValueError, OSError) as error:
        parser.exit(2, "ERROR: {}\n".format(error))
