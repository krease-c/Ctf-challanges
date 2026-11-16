#!/usr/bin/env python3
"""
Reference solver for Spreadsheet CPU - uses ONLY dist/vault.xlsx.
Usage: python3 solve.py ../dist/vault.xlsx

Steps a player would take:
  1. dump the hidden sheets (rom, tbl, dec) and one row of core formulas
  2. replicate the decode: w = rom[ip] XOR ((ip*40503+2531) mod 2^30)
     op = dec[w & 255], a = w>>8 & 7, b = w>>11 & 7, k = w>>14 & 0xFFFF
  3. map op numbers to meaning from the CHOOSE(...) in column z
  4. disassemble, understand the scramble, invert it from the target table
"""
import re
import sys

from openpyxl import load_workbook

wb = load_workbook(sys.argv[1])
rom = [c.value for c in wb["rom"]["A"]]
tbl = [c.value for c in wb["tbl"]["A"]]
dec = [c.value for c in wb["dec"]["A"]]

# key constants straight from the decode formula in core!C3
m = re.search(r"MOD\(A3\*(\d+)\+(\d+),(\d+)\)", wb["core"]["C3"].value)
KM, KA, KMOD = map(int, m.groups())

NAMES = {1: "MOVI", 2: "ADDI", 3: "ADD", 4: "MUL", 5: "MULI", 6: "MOD", 7: "ANDI", 8: "XOR",
         9: "INP", 10: "LDR", 11: "LEN", 12: "SUB", 13: "JNZ", 14: "JMP", 15: "HALT",
         16: "MOV", 17: "OR", 18: "NOP", 19: "LDM", 20: "STM"}


def decode(ip):
    w = rom[ip] ^ ((ip * KM + KA) % KMOD)
    return NAMES[dec[w & 255]], (w >> 8) & 7, (w >> 11) & 7, (w >> 14) & 0xFFFF


# --- disassemble reachable code (follow jumps until HALTs)
seen, todo = set(), [0]
while todo:
    ip = todo.pop()
    while ip not in seen:
        seen.add(ip)
        op, a, b, k = decode(ip)
        if op == "HALT":
            break
        if op == "JNZ":
            todo.append(k)
        if op == "JMP":
            ip = k
            continue
        ip += 1
listing = {ip: decode(ip) for ip in sorted(seen)}
for ip, (op, a, b, k) in listing.items():
    print(f"{ip:3d}: {op:4s} r{a} r{b} {k}")

# --- constants, read from the LDR instructions in program order
ldr = [k for op, a, b, k in listing.values() if op == "LDR"]
D_LEN, D_C, D_K, D_M, D_A, D_T = ldr
N = tbl[D_LEN]
ROUNDS = next(listing[ip - 2][3] for ip, ins in listing.items()
              if ins[0] == "JNZ" and listing[ins[3]][0] == "MOVI" and listing[ip - 2][0] == "MOVI"
              and listing[ins[3] + 1][0] == "LDR" and listing[ins[3] + 1][3] == D_C)

# --- invert: m = target; undo rounds in reverse order
mem = tbl[D_T:D_T + N]
for r in reversed(range(ROUNDS)):
    mul, add, c0 = tbl[D_M + r], tbl[D_A + r], tbl[D_C + r]
    key = tbl[D_K + N * r: D_K + N * r + N]
    for i in range(N - 1):                       # undo backward pass
        mem[i] ^= (mem[i + 1] * mul + add) & 255
    for i in range(N - 1, -1, -1):               # undo forward pass
        prev = mem[i - 1] if i else c0
        mem[i] = ((mem[i] - prev) & 255) ^ key[i]
print("\n" + bytes(mem).decode())
