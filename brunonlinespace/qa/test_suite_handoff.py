import hashlib, subprocess, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from brunonlinespace.developer.suite_handoff import available_bridge, handoff_arguments
from brunonlinespace.developer.developer_intake_vault import DeveloperIntakeSessionVault

class HandoffTests(unittest.TestCase):
    def test_bridge_negotiation(self):
        with tempfile.TemporaryDirectory() as td:
            home=Path(td); bridge=home/'.local/bin/suite-pythoine'; bridge.parent.mkdir(parents=True)
            with patch('brunonlinespace.developer.suite_handoff.Path.home',return_value=home),patch('brunonlinespace.developer.suite_handoff.sys.platform','linux'):
                self.assertIsNone(available_bridge())
                bridge.write_text('#!/bin/sh\ncase "$1" in --version) echo "Suite Pythoine 1.3.1";; --developer-install-protocol-version) echo 1;; *) exit 2;; esac\n');bridge.chmod(0o700)
                self.assertEqual(available_bridge(),bridge)
                bridge.write_text('#!/bin/sh\necho "Suite Pythoine 1.3.0"\n')
                self.assertIsNone(available_bridge())
                bridge.write_text('#!/bin/sh\ncase "$1" in --version) echo "Suite Pythoine 1.3.1";; *) echo 9;; esac\n')
                self.assertIsNone(available_bridge())
                with patch('brunonlinespace.developer.suite_handoff.subprocess.run',side_effect=subprocess.TimeoutExpired('suite',4)):
                    self.assertIsNone(available_bridge())
            with patch('brunonlinespace.developer.suite_handoff.sys.platform','win32'):
                self.assertIsNone(available_bridge())
    def test_exact_retained_bytes_and_arguments(self):
        with tempfile.TemporaryDirectory() as td:
            base=Path(td); source=base/'with spaces.zip'; source.write_bytes(b'original')
            digest=hashlib.sha256(source.read_bytes()).hexdigest()
            vault=DeveloperIntakeSessionVault(base=base/'vault'); retained=vault.stage_exact_copy(source);source.unlink()
            self.assertEqual(vault.digest,digest)
            self.assertEqual(handoff_arguments(retained,digest),['--install-package',str(retained),'--source','brunonlinespace','--wizard','--sha256',digest])
            with self.assertRaises(ValueError):handoff_arguments(retained,'invalid')
            vault.cleanup();self.assertFalse(retained.exists())
