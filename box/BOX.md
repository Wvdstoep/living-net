# The living-net shelf on the Storage Box

A 1 TB Storage Box holds the data that does not fit in the workspace (40 GB). Living-net has its own folder
on it, the shelf: `living-net/`. Use it ONLY through `box/box.sh`. The tool refuses every path outside the shelf.

Other folders on the same box (`brainnet`, `living-lab`) belong to other work. Never read, change or remove them,
and never use ssh, scp or sftp to the box by hand.

## Layout
    datasets/   downloaded datasets, one .tar per dataset (pack)
    saves/      selves and checkpoints you want to keep but do not need today
    results/    finished runs
    _selftest/  two small test files from the set-up; remove them when you like

## Commands (run from living-net-eval)
    sh box/box.sh df                               room on the box
    sh box/box.sh ls [dir]                         list
    sh box/box.sh du [dir]                         size
    sh box/box.sh put <local file> <dir>           one file up
    sh box/box.sh get <file> <local path>          one file down
    sh box/box.sh pack <local dir> <name>          a whole folder up as <name>.tar (streamed)
    sh box/box.sh unpack <name> <local dir>        that folder back
    sh box/box.sh sha <file>                       sha256 of a file on the box
    sh box/box.sh mkdir <dir> | rm <file> | rmdir <dir>

## How to work with it
- The box is a shelf, not a working disk: training reads from the workspace. Bring a dataset down (unpack),
  use it, and remove the local copy when the run is done.
- Before removing a local copy that exists nowhere else: pack it, then compare. For one file, `sha` on the box
  must equal `sha256sum` here. For a packed folder, unpack it into a temp folder and compare a few files.
- Keep in the workspace only what the current run needs. Aim to stay under 25 GB used there.
- A download that is only data (a public dataset) can go straight to the shelf: fetch it into a temp folder,
  pack it, remove the temp folder.
- Speed: the box is on the same provider's network; expect tens of MB per second. A pack of several GB takes minutes.
- No secrets on the shelf. Datasets, saves and results only.
