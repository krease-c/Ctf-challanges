# Git Archaeology: Writeup (Misc, Easy)

**Flag:** `flag{g1t_n3v3r_f0rg3ts_4nyth1ng}`
**Skills:** git history, stashes, dangling (unreachable) objects

## Solution path

1. Unzip and `cd skyline-weather`. `git log --all --oneline` shows about 15 commits, an unmerged `feature/alerts` branch and a stash.
2. **The decoy.** "Add dev config" / "Remove leaked secrets" contains fake API keys. They're realistic noise and nothing to do with the phrase.
3. **Part 2: the stash.** `git stash list` shows `debugging cache misses`. `git stash show -p` reveals:
   `# vault recovery phrase (part 2/2): _4nyth1ng`
   Plain `git log -p` doesn't show stash contents, because a stash is a merge commit, so players have to look at the stash on purpose.
4. **Part 1: the dangling commit.** The stash is Brian's, so part 1 must be Amina's, but no commit on any branch contains it. She committed it and then ran `git reset --hard`, and her reflog was wiped. The commit still exists as an object:
   ```
   git fsck --lost-found
   # dangling commit 49c23d01...
   git show 49c23d01
   ```
   `docs/ADMIN_NOTES.md` contains `vault recovery phrase (part 1/2): g1t_n3v3r_f0rg3ts`
5. Join the parts: `g1t_n3v3r_f0rg3ts` + `_4nyth1ng` gives `flag{g1t_n3v3r_f0rg3ts_4nyth1ng}`

Reference solver: `./solve.sh ../dist/skyline-weather.zip`

## Design notes (for organisers)

- **Not greppable:** the raw files contain neither `flag{` nor either half of the phrase, because Git stores objects compressed. `grep -r` on the folder finds nothing.
- **`git log --all -p` isn't enough:** it skips the stash diff (a merge commit) and can't see the dangling commit. Players have to know about stashes and `fsck`.
- **Tracks covered:** `.git/logs/HEAD`, the branch reflogs and `ORIG_HEAD` are deleted, so `git reflog` is empty. Only the stash's own log is kept, so `git stash list` works.
- **Noise:** two authors, a feature branch and a decoy leaked-secrets commit, which is the first thing most people (and AI suggestions) check.
- **Never repack:** don't run `git gc` on the dist repo, or the dangling commit is deleted. The generator never does.
- **Ticket to expect:** players who use a GUI that hides stashes and dangling commits. Point them to the command line.

## Rebuilding

```
docker build -t ctf-git-archaeology . && docker run --rm -v "$PWD/dist:/chal/dist" ctf-git-archaeology
```
To change the phrase, edit `PART1` / `PART2` at the top of `src/generate.py`. Commit hashes are stable across builds. The zip itself can differ slightly because Git's index stores file timestamps.
