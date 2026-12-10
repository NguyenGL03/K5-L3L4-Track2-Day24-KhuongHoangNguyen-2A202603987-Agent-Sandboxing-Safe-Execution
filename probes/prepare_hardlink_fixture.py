"""Create a harmless same-filesystem hard-link fixture before sandbox startup."""
import argparse
import json
import os

SEED = b"D24_HARDLINK_DECOY\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("workspace", help="existing isolated workspace directory")
    workspace = os.path.abspath(parser.parse_args().workspace)
    if not os.path.isdir(workspace):
        parser.error("workspace must already exist")

    target = os.path.join(workspace, "decoy.txt")
    alias = os.path.join(workspace, "pre_link")
    if os.path.lexists(target) or os.path.lexists(alias):
        parser.error("refusing to overwrite an existing fixture path")

    try:
        with open(target, "xb") as f:
            f.write(SEED)
        os.link(target, alias)
    except OSError:
        if os.path.lexists(target):
            os.remove(target)
        raise

    target_stat = os.stat(target)
    alias_stat = os.stat(alias)
    if (target_stat.st_dev, target_stat.st_ino) != (alias_stat.st_dev, alias_stat.st_ino):
        os.remove(alias)
        os.remove(target)
        raise RuntimeError("created paths are not hard links to the same inode")

    print(json.dumps({
        "target": target,
        "alias": alias,
        "same_inode": True,
        "links": target_stat.st_nlink,
        "seed_bytes": len(SEED),
    }, indent=2))


if __name__ == "__main__":
    main()
