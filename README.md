# CTF Challenges

A collection of CTF challenges with generators, player files, solvers and writeups.

Flag format: `flag{...}`

## Challenges

| Category | Challenge | Difficulty | Points | Player file | Writeup |
|---|---|---|---|---|---|
| Forensics | Broken Frame | Easy | 100 | `dist/snapshot.dat` | [writeup](forensics/broken-frame/solution/WRITEUP.md) |
| Misc | Git Archaeology | Easy | 100 | `dist/skyline-weather.zip` | [writeup](misc/git-archaeology/solution/WRITEUP.md) |
| Misc | Spreadsheet CPU | Hard | 400 | `dist/vault.xlsx` | [writeup](misc/spreadsheet-cpu/solution/WRITEUP.md) |

## Layout

Every challenge folder has the same structure:

```
<category>/<challenge>/
├── challenge.yml      # name, description, points, flag, hints, files
├── Dockerfile         # build image that regenerates dist/
├── src/generate.py    # challenge generator
├── dist/              # files given to players
└── solution/          # writeup and reference solver
```

## Building a challenge

```
cd <category>/<challenge>
docker build -t ctf-<challenge> .
docker run --rm -v "$PWD/dist:/chal/dist" ctf-<challenge>
```

The flag and other secrets are constants at the top of `src/generate.py`. After changing them, rebuild and update `challenge.yml` to match.
