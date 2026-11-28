"""Subprocess entry point for the case coordinator. No resource write endpoint."""
import json
import sys
from observer import observe


if __name__ == '__main__':
    native, incidents, case, op, options = sys.argv[1:]
    print(json.dumps(observe(native, incidents, case, op, **json.loads(options))))
