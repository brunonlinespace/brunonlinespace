#!/usr/bin/env python3
"""Portable launcher with a dependency-free version query."""
import sys
from brunonlinespace import APP_NAME, __version__

if __name__ == '__main__':
    if sys.argv[1:] == ['--version']:
        print(f'{APP_NAME} {__version__}')
        raise SystemExit(0)
    from brunonlinespace.app import main
    raise SystemExit(main())
