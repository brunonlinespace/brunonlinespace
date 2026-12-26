#!/usr/bin/env python3
"""Portable launcher with a dependency-free version query."""
import sys
from brunonlinespace import APP_NAME, __version__

if __name__ == '__main__':
    if sys.argv[1:] == ['--version']:
        print(f'{APP_NAME} {__version__}')
        raise SystemExit(0)
    if sys.argv[1:] == ['--developer-intake-protocol-version']:
        if not sys.platform.startswith('linux'):
            raise SystemExit(2)
        print('1')
        raise SystemExit(0)
    if sys.argv[1:2] == ['--developer-intake']:
        from pathlib import Path
        args = sys.argv[2:]
        if (not sys.platform.startswith('linux') or len(args) > 1 or
                (args and (Path(args[0]).suffix.casefold() != '.zip' or not Path(args[0]).is_file()))):
            print('Developer Intake requires zero or one existing source ZIP.', file=sys.stderr)
            raise SystemExit(2)
        from brunonlinespace.app import main
        raise SystemExit(main(intake_only=True, intake_path=Path(args[0]).resolve() if args else None))
    if any(arg in {'--developer-intake', '--developer-intake-protocol-version'} for arg in sys.argv[1:]):
        raise SystemExit(2)
    from brunonlinespace.app import main
    raise SystemExit(main())
