#!/usr/bin/env python3
"""
Spreadsheet CPU - challenge generator (Misc, Hard)

Builds dist/vault.xlsx: a password checker implemented as a CPU made only of
spreadsheet formulas (no macros). One row of the hidden "core" sheet is one
clock cycle. The CPU has 8 registers (r0-r7) and 32 bytes of RAM (m00-m31).

The program:
  1. checks LEN(password) == 32
  2. copies the password into RAM
  3. runs ROUNDS rounds of an invertible scramble
       forward : m[i] = ((m[i] ^ K[r][i]) + m[i-1]) & 255     (m[-1] = C[r])
       backward: m[i] ^= (m[i+1] * MUL[r] + ADD[r]) & 255     (i = 30 .. 0)
  4. ORs together m[i] ^ T[i]; zero means ACCESS GRANTED.

Every output byte depends on every input byte, so there is no per-character
oracle. The intended solve is: decode ROM -> disassemble -> invert the scramble.

Requirements: pip install openpyxl
Usage:        python3 generate.py
"""
import random
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as col

FLAG = "flag{c3ll_by_c3ll_th3_cpu_t1cks}"
assert len(FLAG) == 32

ROUNDS = 2
N_ROWS = 2600          # unrolled clock cycles; program needs ~2,400
ROM_SIZE = 512
TBL_SIZE = 256
KEY_MUL, KEY_ADD, KEY_MOD = 40503, 2531, 1 << 30   # ROM word decryption key

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "dist" / "vault.xlsx"
rng = random.Random(0xC0FFEE)

# ---------------------------------------------------------------- ISA ----
# internal op index (1-based, used by CHOOSE in the sheet)
OPS = ["MOVI", "ADDI", "ADD", "MUL", "MULI", "MOD", "ANDI", "XOR", "INP", "LDR",
       "LEN", "SUB", "JNZ", "JMP", "HALT", "MOV", "OR", "NOP", "LDM", "STM"]
OP = {name: i + 1 for i, name in enumerate(OPS)}
NO_REG_WRITE = {OP["JNZ"], OP["JMP"], OP["HALT"], OP["NOP"], OP["STM"]}

# every raw opcode byte (0-255) maps to some op -> several aliases per op
DEC = [OP[OPS[i % len(OPS)]] for i in range(256)]
rng.shuffle(DEC)
ALIASES = {op: [raw for raw, o in enumerate(DEC) if o == op] for op in OP.values()}

# ------------------------------------------------------------ data table --
tbl = [0] * TBL_SIZE
D_LEN, D_C, D_M, D_A, D_K, D_T = 0, 4, 8, 12, 16, 96
tbl[D_LEN] = 32
C = [rng.randrange(256) for _ in range(ROUNDS)]
MUL = [rng.randrange(3, 256, 2) for _ in range(ROUNDS)]
ADD = [rng.randrange(256) for _ in range(ROUNDS)]
K = [[rng.randrange(256) for _ in range(32)] for _ in range(ROUNDS)]
for r in range(ROUNDS):
    tbl[D_C + r], tbl[D_M + r], tbl[D_A + r] = C[r], MUL[r], ADD[r]
    tbl[D_K + 32 * r: D_K + 32 * r + 32] = K[r]


def scramble(data):
    m = list(data)
    for r in range(ROUNDS):
        prev = C[r]
        for i in range(32):
            m[i] = ((m[i] ^ K[r][i]) + prev) & 255
            prev = m[i]
        for i in range(30, -1, -1):
            m[i] ^= (m[i + 1] * MUL[r] + ADD[r]) & 255
    return m


T = scramble(FLAG.encode())
tbl[D_T:D_T + 32] = T
USED = {D_LEN} | {D_C + r for r in range(ROUNDS)} | {D_M + r for r in range(ROUNDS)} | \
       {D_A + r for r in range(ROUNDS)} | set(range(D_K, D_K + 32 * ROUNDS)) | set(range(D_T, D_T + 32))
for i in range(TBL_SIZE):            # fill unused table slots with noise
    if i not in USED:
        tbl[i] = rng.randrange(256)

# -------------------------------------------------------------- program --
SRC = f"""
start:  LEN  r2
        MOVI r0 0
        LDR  r4 r0 {D_LEN}
        MOV  r3 r2
        SUB  r3 r4
        JNZ  r3 fail
load:   INP  r2 r0
        STM  r2 r0
        ADDI r0 1
        MOV  r3 r0
        SUB  r3 r4
        JNZ  r3 load
        MOVI r5 0
round:  MOVI r0 0
        LDR  r1 r5 {D_C}
        MOV  r7 r5
        MULI r7 32
fwd:    LDM  r2 r0
        MOV  r3 r0
        ADD  r3 r7
        LDR  r3 r3 {D_K}
        XOR  r2 r3
        ADD  r2 r1
        ANDI r2 255
        STM  r2 r0
        MOV  r1 r2
        ADDI r0 1
        MOV  r3 r0
        SUB  r3 r4
        JNZ  r3 fwd
        MOVI r0 0
bwd:    MOVI r1 30
        SUB  r1 r0
        MOV  r3 r1
        ADDI r3 1
        LDM  r3 r3
        LDR  r2 r5 {D_M}
        MUL  r3 r2
        LDR  r2 r5 {D_A}
        ADD  r3 r2
        ANDI r3 255
        LDM  r2 r1
        XOR  r2 r3
        STM  r2 r1
        ADDI r0 1
        MOV  r3 r0
        MOVI r2 31
        SUB  r3 r2
        JNZ  r3 bwd
        ADDI r5 1
        MOV  r3 r5
        MOVI r2 {ROUNDS}
        SUB  r3 r2
        JNZ  r3 round
        MOVI r0 0
        MOVI r6 0
cmp:    LDM  r2 r0
        LDR  r3 r0 {D_T}
        XOR  r2 r3
        OR   r6 r2
        ADDI r0 1
        MOV  r3 r0
        SUB  r3 r4
        JNZ  r3 cmp
        MOVI r7 1
        JNZ  r6 fail
        HALT
fail:   MOVI r7 0
        HALT
"""


def assemble(src):
    lines, labels = [], {}
    for raw in src.strip().splitlines():
        if ":" in raw:
            lab, raw = raw.split(":", 1)
            labels[lab.strip()] = len(lines)
        parts = raw.split()
        if parts:
            lines.append(parts)
    prog = []
    for parts in lines:
        name, args = parts[0], parts[1:]
        a = b = imm = 0
        is_reg = lambda x: x[0] == "r" and x[1:].isdigit()
        regs = [int(x[1:]) for x in args if is_reg(x)]
        rest = [x for x in args if not is_reg(x)]
        if regs:
            a = regs[0]
        if len(regs) > 1:
            b = regs[1]
        if rest:
            imm = labels[rest[0]] if rest[0] in labels else int(rest[0])
        prog.append((OP[name], a, b, imm))
    return prog


PROG = assemble(SRC)


def encode(addr, op, a, b, imm):
    raw = rng.choice(ALIASES[op])
    w = raw | (a << 8) | (b << 11) | (imm << 14)
    return w ^ ((addr * KEY_MUL + KEY_ADD) % KEY_MOD)


ROM = [encode(i, *ins) for i, ins in enumerate(PROG)]
# junk after the program: plausible but unreachable instructions
while len(ROM) < ROM_SIZE:
    i = len(ROM)
    junk = (rng.choice(list(OP.values())), rng.randrange(8), rng.randrange(8), rng.randrange(256))
    ROM.append(encode(i, *junk))


# ------------------------------------------------- reference emulator -----
def emulate(password, max_cycles=N_ROWS):
    """Mirrors the spreadsheet semantics exactly (errors -> 0)."""
    R, M, pc = [0] * 8, [0] * 32, 0
    for cyc in range(max_cycles):
        w = ROM[pc] ^ ((pc * KEY_MUL + KEY_ADD) % KEY_MOD)
        op, a, b, imm = DEC[w & 255], (w >> 8) & 7, (w >> 11) & 7, (w >> 14) & 0xFFFF
        ra, rb = R[a], R[b]
        res = {
            1: lambda: imm, 2: lambda: ra + imm, 3: lambda: ra + rb, 4: lambda: ra * rb,
            5: lambda: ra * imm, 6: lambda: ra % rb if rb else 0,
            7: lambda: ra & imm if ra >= 0 else 0, 8: lambda: ra ^ rb if min(ra, rb) >= 0 else 0,
            9: lambda: ord(password[rb]) if 0 <= rb < len(password) else 0,
            10: lambda: tbl[rb + imm] if 0 <= rb + imm < TBL_SIZE else 0,
            11: lambda: len(password), 12: lambda: ra - rb, 16: lambda: rb,
            17: lambda: ra | rb if min(ra, rb) >= 0 else 0,
            19: lambda: M[rb] if 0 <= rb < 32 else 0,
        }.get(op, lambda: ra)()
        if op == OP["STM"] and 0 <= rb < 32:
            M[rb] = ra
        if op not in NO_REG_WRITE:
            R[a] = res
        if op == OP["HALT"]:
            return R[7], cyc + 1, R, M
        pc = imm if op == OP["JMP"] or (op == OP["JNZ"] and ra != 0) else pc + 1
    return None, max_cycles, R, M


# ---------------------------------------------------------- workbook -----
def build_xlsx():
    wb = Workbook()
    ui = wb.active
    ui.title = "Vault"
    core = wb.create_sheet("core")
    rom = wb.create_sheet("rom")
    tb = wb.create_sheet("tbl")
    dec = wb.create_sheet("dec")

    for i, w in enumerate(ROM):
        rom.cell(i + 1, 1, w)
    for i, v in enumerate(tbl):
        tb.cell(i + 1, 1, v)
    for i, v in enumerate(DEC):
        dec.cell(i + 1, 1, v)

    INPUT = "Vault!$C$5"
    RA = f"rom!$A$1:$A${ROM_SIZE}"
    TA = f"tbl!$A$1:$A${TBL_SIZE}"
    DA = "dec!$A$1:$A$256"
    # column layout
    PC, ENC, W, OPC, A, B, IMM, XA, XB, RES, WE, NPC = range(1, 13)
    R0 = 13                      # r0..r7 -> columns 13..20
    M0 = 21                      # m00..m31 -> columns 21..52
    headers = ["ip", "rom", "w", "op", "a", "b", "k", "x", "y", "z", "we", "ip'"] + \
              [f"r{i}" for i in range(8)] + [f"m{i:02d}" for i in range(32)]
    for c, h in enumerate(headers, 1):
        core.cell(1, c, h)
    # row 2: reset state
    core.cell(2, NPC, 0)
    for c in range(R0, M0 + 32):
        core.cell(2, c, 0)

    regs_prev = lambda p: ",".join(f"{col(R0 + k)}{p}" for k in range(8))
    for r in range(3, N_ROWS + 3):
        p = r - 1
        L = lambda c: f"{col(c)}{r}"
        P = lambda c: f"{col(c)}{p}"
        ra, rb, imm, opc = L(XA), L(XB), L(IMM), L(OPC)
        mem_prev = f"${col(M0)}{p}:${col(M0 + 31)}{p}"
        f = {
            PC: f"={P(NPC)}",
            ENC: f"=INDEX({RA},{L(PC)}+1)",
            W: f"=_xlfn.BITXOR({L(ENC)},MOD({L(PC)}*{KEY_MUL}+{KEY_ADD},{KEY_MOD}))",
            OPC: f"=INDEX({DA},MOD({L(W)},256)+1)",
            A: f"=MOD(INT({L(W)}/256),8)",
            B: f"=MOD(INT({L(W)}/2048),8)",
            IMM: f"=MOD(INT({L(W)}/16384),65536)",
            XA: f"=CHOOSE({L(A)}+1,{regs_prev(p)})",
            XB: f"=CHOOSE({L(B)}+1,{regs_prev(p)})",
            RES: (f"=IFERROR(CHOOSE({opc},{imm},{ra}+{imm},{ra}+{rb},{ra}*{rb},{ra}*{imm},"
                  f"IF({rb}=0,0,MOD({ra},{rb})),_xlfn.BITAND({ra},{imm}),_xlfn.BITXOR({ra},{rb}),"
                  f"CODE(MID({INPUT},{rb}+1,1)),INDEX({TA},{rb}+{imm}+1),LEN({INPUT}),{ra}-{rb},"
                  f"{ra},{ra},{ra},{rb},_xlfn.BITOR({ra},{rb}),{ra},INDEX({mem_prev},1,{rb}+1),{ra}),0)"),
            WE: f"=IF(OR({opc}=13,{opc}=14,{opc}=15,{opc}=18,{opc}=20),0,1)",
            NPC: (f"=IF({opc}=15,{L(PC)},IF({opc}=14,{imm},"
                  f"IF(AND({opc}=13,{ra}<>0),{imm},{L(PC)}+1)))"),
        }
        for c, formula in f.items():
            core.cell(r, c, formula)
        for k in range(8):
            core.cell(r, R0 + k, f"=IF(AND({L(WE)}=1,{L(A)}={k}),{L(RES)},{P(R0 + k)})")
        for k in range(32):
            core.cell(r, M0 + k, f"=IF(AND({opc}=20,{rb}={k}),{ra},{P(M0 + k)})")

    last = N_ROWS + 2
    # ----- UI sheet
    ui.column_dimensions["B"].width = 18
    ui.column_dimensions["C"].width = 44
    ui["B2"] = "SKYLINE VAULT v3"
    ui["B2"].font = Font(bold=True, size=16)
    ui["B3"] = "Authorised personnel only. All checks run locally on the vault CPU."
    ui["B3"].font = Font(italic=True, color="666666")
    ui["B5"] = "Password:"
    ui["B5"].font = Font(bold=True)
    ui["C5"] = "enter password here"
    ui["C5"].fill = PatternFill("solid", fgColor="FFF7D6")
    ui["B7"] = "Status:"
    ui["B7"].font = Font(bold=True)
    ui["C7"] = (f'=IF(core!{col(OPC)}{last}<>15,"CPU STILL RUNNING",'
                f'IF(core!{col(R0 + 7)}{last}=1,"ACCESS GRANTED","ACCESS DENIED"))')
    ui["C7"].font = Font(bold=True, size=14)
    ui["B8"] = "Cycles:"
    ui["C8"] = f"=COUNTIF(core!{col(OPC)}3:{col(OPC)}{last},\"<>15\")+1"
    ui["C8"].alignment = Alignment(horizontal="left")

    core.sheet_state = "hidden"
    for s in (rom, tb, dec):
        s.sheet_state = "veryHidden"
    wb.calculation.fullCalcOnLoad = True
    OUT.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT)


def main():
    ok, cycles, *_ = emulate(FLAG)
    assert ok == 1, "flag rejected by emulator"
    assert cycles <= N_ROWS, f"needs {cycles} cycles"
    for bad in ["flag{c3ll_by_c3ll_th3_cpu_t1ckz}", "x" * 32, "short"]:
        assert emulate(bad)[0] == 0
    build_xlsx()
    print(f"[+] wrote {OUT}  ({len(PROG)} instructions, {cycles} cycles for the flag)")


if __name__ == "__main__":
    main()
