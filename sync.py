"""Wrapper over solo_sdd.layout: python3 sync.py status|push|pull."""
import os, sys

here = os.path.dirname(os.path.realpath(__file__))
# The wheel holds this file as solo_sdd/data/sync.py: its own package is two folders above; a clone has it next to it.
packaged = here.endswith(os.path.join(os.sep, "solo_sdd", "data")) and not os.path.isdir(os.path.join(here, "solo_sdd"))
sys.path.insert(0, os.path.dirname(os.path.dirname(here)) if packaged else here)
from solo_sdd import layout

if __name__ == "__main__":
    sys.exit(layout.main(sys.argv[1:]))
