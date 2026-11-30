"""Regression tests for release evidence and failure propagation; no Windows device needed."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import run_release_checks as gate


class ReleaseGateChecks(unittest.TestCase):
    def test_process_failure_and_missing_executable_are_recorded(self):
        with tempfile.TemporaryDirectory() as scratch:
            log = Path(scratch) / 'command.log'
            status, code, _ = gate.execute(
                [sys.executable, '-c', 'print("kept diagnostic"); raise SystemExit(7)'], log, os.environ.copy(), 10)
            self.assertEqual((status, code), ('failed', 7))
            self.assertIn('kept diagnostic', log.read_text())
            status, code, _ = gate.execute([str(Path(scratch) / 'missing-program')], log, os.environ.copy(), 10)
            self.assertEqual((status, code), ('failed', None))
            self.assertTrue(log.read_text())

    def test_timeout_stops_command_and_preserves_log(self):
        with tempfile.TemporaryDirectory() as scratch:
            log = Path(scratch) / 'command.log'
            status, code, _ = gate.execute(
                [sys.executable, '-c', 'import time; time.sleep(60)'], log, os.environ.copy(), 0.1)
            self.assertEqual((status, code), ('timed_out', None))
            self.assertIn('Timed out', log.read_text())

    def test_both_profiles_select_matching_native_and_test_configuration(self):
        steps = gate.plan(gate.PROFILES)
        for profile in gate.PROFILES:
            selected = [(name, command) for name, command, value in steps if value == profile]
            self.assertEqual(len(selected), 7)
            for name, command in selected:
                if 'Rust' in name:
                    self.assertEqual('--release' in command, profile == 'Release')
                if 'C#' in name or 'deployments' in name or 'consumers' in name:
                    self.assertEqual(command[command.index('--configuration') + 1], profile)

    def test_failed_gate_marks_later_checks_not_run_and_keeps_manual_pending(self):
        def fail(command, log, environment, timeout):
            log.write_text('intentional test failure')
            return 'failed', 9, 0.01

        with tempfile.TemporaryDirectory() as scratch, \
                patch.object(sys, 'argv', ['runner', '--output', scratch]), \
                patch.object(sys, 'platform', 'win32'), \
                patch.object(gate.platform, 'machine', return_value='AMD64'), \
                patch.object(gate, 'source_identity', return_value={'commit': 'abc', 'working_tree_changes': ''}), \
                patch.dict(os.environ, {}, clear=True), \
                patch.object(gate, 'execute', side_effect=fail) as execute:
            self.assertEqual(gate.main(), 1)
            self.assertEqual(execute.call_count, 1)
            report = json.loads((Path(scratch) / 'report.json').read_text())
            self.assertEqual(report['automated_status'], 'failed')
            self.assertEqual(report['manual_hardware_status'], 'pending')
            self.assertTrue(report['full_gate'])
            self.assertTrue(all(step['status'] == 'not_run' for step in report['steps'][1:]))

    def test_partial_success_cannot_be_reported_as_full_release_gate(self):
        def succeed(command, log, environment, timeout):
            if environment.get('OXIDE_LIBRARY'):
                self.assertEqual(Path(environment['OXIDE_LIBRARY']), gate.ROOT / 'target/release/oxide.dll')
            log.write_text('host: x86_64-pc-windows-msvc' if command[0] == 'rustc' else 'passed')
            return 'passed', 0, 0.01

        with tempfile.TemporaryDirectory() as scratch, \
                patch.object(sys, 'argv', ['runner', '--configuration', 'Release', '--output', scratch]), \
                patch.object(sys, 'platform', 'win32'), \
                patch.object(gate.platform, 'machine', return_value='AMD64'), \
                patch.object(gate, 'source_identity', return_value={'commit': 'abc', 'working_tree_changes': ''}), \
                patch.dict(os.environ, {}, clear=True), \
                patch.object(gate, 'execute', side_effect=succeed):
            self.assertEqual(gate.main(), 0)
            report = json.loads((Path(scratch) / 'report.json').read_text())
            self.assertEqual(report['automated_status'], 'passed')
            self.assertFalse(report['full_gate'])
            self.assertEqual(report['manual_hardware_status'], 'pending')
            self.assertIn('partial run', (Path(scratch) / 'report.md').read_text())


if __name__ == '__main__':
    unittest.main()
