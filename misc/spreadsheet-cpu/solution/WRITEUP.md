# Spreadsheet CPU: Writeup (Misc, Hard)

**Flag:** `flag{c3ll_by_c3ll_th3_cpu_t1cks}`
**Skills:** spreadsheet internals, virtual machine reversing, writing a disassembler, inverting a cipher

## The machine

`vault.xlsx` has one visible sheet, `Vault` (password in `C5`, status in `C7`), plus:

| Sheet | Visibility | Contents |
|---|---|---|
| `core` | hidden | The CPU. Each row is one clock cycle (about 2,600 rows, roughly 135k formulas). |
| `rom` | very hidden | 512 encrypted instruction words |
| `tbl` | very hidden | 256-entry data table (constants, keys, target) |
| `dec` | very hidden | 256-entry opcode decode table |

Very hidden sheets don't appear in Excel's "Unhide" dialog. Players can reveal them with the VBA editor, `openpyxl`, by unzipping the `.xlsx` and reading `xl/worksheets/*.xml`, or in LibreOffice.

**One row of `core`** (row `r` reads the state from row `r-1`):
- `ip` is the instruction pointer.
- `rom` is `rom[ip]`.
- `w = rom XOR ((ip*40503 + 2531) mod 2^30)` decrypts the instruction using its address.
- `op = dec[w & 255]`, `a = (w>>8)&7`, `b = (w>>11)&7`, `k = (w>>14)&0xFFFF`.
- `x` and `y` are the values of registers `ra` and `rb`.
- `z = CHOOSE(op, ...)` is the ALU. Its 20 branches define the instruction set.
- `we` says whether the instruction writes a register, and `ip'` is the next instruction pointer (JNZ/JMP/HALT logic).
- `r0..r7` hold the registers and `m00..m31` the RAM. STM (op 20) writes RAM.

The instruction set, read from the `CHOOSE` order:

| # | Op | Effect | # | Op | Effect |
|---|---|---|---|---|---|
| 1 | MOVI | `ra = k` | 11 | LEN | `ra = len(pw)` |
| 2 | ADDI | `ra += k` | 12 | SUB | `ra -= rb` |
| 3 | ADD | `ra += rb` | 13 | JNZ | `if ra: ip = k` |
| 4 | MUL | `ra *= rb` | 14 | JMP | `ip = k` |
| 5 | MULI | `ra *= k` | 15 | HALT | stop |
| 6 | MOD | `ra %= rb` | 16 | MOV | `ra = rb` |
| 7 | ANDI | `ra &= k` | 17 | OR | `ra \|= rb` |
| 8 | XOR | `ra ^= rb` | 18 | NOP | nothing |
| 9 | INP | `ra = ord(pw[rb])` | 19 | LDM | `ra = mem[rb]` |
| 10 | LDR | `ra = tbl[rb + k]` | 20 | STM | `mem[rb] = ra` |

The `dec` table maps all 256 raw opcode bytes onto these 20 operations, so each operation has about 12 aliases.

## Solution path

1. Dump `rom`, `tbl`, `dec` and one row of `core` formulas.
2. Re-implement the decode and disassemble from `ip = 0`, following jumps. 69 instructions are reachable; everything after the second HALT is junk.
3. Read the program:
   - Check `len == tbl[0]` (32).
   - Copy the password into `mem[0..31]`.
   - Repeat for 2 rounds (`r`):
     - Forward pass: `m[i] = ((m[i] ^ tbl[16 + 32r + i]) + m[i-1]) & 255`, where `m[-1] = tbl[4 + r]`.
     - Backward pass: for `i = 30` down to `0`, `m[i] ^= (m[i+1] * tbl[8 + r] + tbl[12 + r]) & 255`.
   - OR together `m[i] ^ tbl[96 + i]`. If the result is 0, `r7 = 1`, which means granted.
4. Invert, starting from `m = tbl[96:128]`. Undo the rounds in reverse order. For each round, first undo the backward pass (ascending `i`), then the forward pass (descending `i`):
   `m[i] = ((m[i] - m[i-1]) & 255) ^ key[i]`
5. The bytes spell `flag{c3ll_by_c3ll_th3_cpu_t1cks}`. Type it into `C5` to see ACCESS GRANTED.

Reference solver, which uses only the xlsx: `python3 solve.py ../dist/vault.xlsx`

Alternative valid solve: model the disassembled program symbolically in z3 and solve for the input. This still requires the full decode and disassembly.

## Design notes (for organisers)

- **No per-character oracle:** each round's forward and backward passes give full diffusion. Flipping any one input character changes all 32 output bytes (verified), so players can't brute-force a character at a time by watching cells.
- **Not greppable:** the flag appears nowhere. The program is encrypted per address, and the target is the scrambled form of the flag.
- **AI resistance:** the logic is spread over roughly 135k formulas plus encrypted ROM. An AI can help write the decoder, but players have to extract the data, run the decode and reason about the disassembly themselves.
- **Tested** in LibreOffice Calc 24.2 (headless): the flag gives ACCESS GRANTED in 2,428 cycles, and wrong inputs give ACCESS DENIED. A Python emulator that mirrors the formulas cycle for cycle produced identical results. The file uses `BITXOR`/`BITAND`/`BITOR`, so it needs Excel 2013 or newer.

**Tickets to expect**
- "It says CPU STILL RUNNING / shows nothing": the spreadsheet is in manual calculation mode. Press F9 (Excel) or Ctrl+Shift+F9 (LibreOffice).
- Recalculating takes a few seconds in LibreOffice; this is normal.
- Google Sheets may be very slow with 135k formulas. Recommend Excel or LibreOffice.

## Rebuilding

```
docker build -t ctf-spreadsheet-cpu . && docker run --rm -v "$PWD/dist:/chal/dist" ctf-spreadsheet-cpu
```
Change `FLAG` (exactly 32 characters) at the top of `src/generate.py`. The generator checks the flag against its emulator before writing the file. Keys, opcode aliases and junk come from a fixed seed, so builds are reproducible.
