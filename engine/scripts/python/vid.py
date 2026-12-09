#!/usr/bin/env python3
"""CLI do 7VID."""
import sys, subprocess
from core.cli import main

if __name__=="__main__":
    try: main()
    except (ValueError,KeyError,StopIteration,OSError,subprocess.CalledProcessError) as e:
        print("7VID:",e,file=sys.stderr)
        sys.exit(1)
