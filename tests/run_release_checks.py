"""Run the Windows release gate and retain evidence, including failed commands."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import struct
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
PROFILES = ('Debug', 'Release')


def plan(profiles):
    """Use the same runners as development CI, with explicit native build selection."""
    python = sys.executable
    steps = [
        ('Test runner regressions', [python, '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_*.py'], None),
        ('Consolidated test layout', [python, 'tests/check_test_layout.py'], None),
        ('Version, license and asset provenance', [python, 'tests/check_release_metadata.py'], None),
        ('Locked dependency notices', [python, 'scripts/generate-notices.py'], None),
        ('API contract', [python, 'tests/check_api_contract.py'], None),
        ('Embedded shaders', [python, 'tests/run_shader_checks.py'], None),
        ('Rust documentation', [python, 'tests/run_rust_tests.py', '--doc'], None),
    ]
    for profile in profiles:
        release = ['--release'] if profile == 'Release' else []
        configuration = ['--configuration', profile]
        steps += [
            (f'{profile}: Rust warning check', [python, 'tests/run_rust_tests.py', '--check', *release], profile),
            (f'{profile}: Rust tests and WARP readbacks', [python, 'tests/run_rust_tests.py', *release], profile),
            (f'{profile}: Native library, tools and Rust examples',
             ['cargo', 'build', '--locked', '--lib', '--examples', '--bins', *release], profile),
            (f'{profile}: C and C++ consumers', [python, 'tests/run_native_checks.py', *configuration], profile),
            (f'{profile}: C# tests and examples', [python, 'tests/run_binding_checks.py', '--dotnet', *configuration], profile),
            (f'{profile}: Python tests and example controls', [python, 'tests/run_binding_checks.py'], profile),
            (f'{profile}: Relocated deployments', [python, 'tests/run_deployment_checks.py', *configuration], profile),
        ]
    return steps


def execute(command, log, environment, timeout):
    """Write output while running; stop a timed-out compiler and its Windows children."""
    started = time.monotonic()
    with log.open('w', encoding='utf-8') as output:
        output.write(subprocess.list2cmdline(command) + '\n')
        output.flush()
        try:
            process = subprocess.Popen(command, cwd=ROOT, env=environment,
                                       stdout=output, stderr=subprocess.STDOUT)
        except OSError as error:
            output.write(str(error) + '\n')
            return 'failed', None, time.monotonic() - started
        try:
            code = process.wait(timeout=timeout)
            status = 'passed' if code == 0 else 'failed'
        except subprocess.TimeoutExpired:
            output.write(f'\nTimed out after {timeout} seconds\n')
            code, status = None, 'timed_out'
        finally:
            # Also stop work if the operator interrupts the gate.
            if process.poll() is None:
                if os.name == 'nt':
                    subprocess.run(['taskkill', '/F', '/T', '/PID', str(process.pid)],
                                   stdout=output, stderr=subprocess.STDOUT, check=False)
                if process.poll() is None:
                    process.kill()
                process.wait()
    return status, code, time.monotonic() - started


def source_identity():
    def git(*arguments):
        try:
            return subprocess.check_output(['git', *arguments], cwd=ROOT, stderr=subprocess.DEVNULL,
                                           text=True).strip()
        except (OSError, subprocess.CalledProcessError):
            return None
    return {'commit': git('rev-parse', 'HEAD'), 'working_tree_changes': git('status', '--porcelain')}


def write_report(directory, report):
    (directory / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    rows = [
        '# Oxide release validation', '',
        f"Automated result: **{report['automated_status']}**. Manual/hardware signoff: **pending**.",
        f"Commit: `{report['source']['commit'] or 'unknown'}`. Profiles: {', '.join(report['profiles'])}.",
        'Full Debug + Release gate: ' + ('yes' if report['full_gate'] else '**no (partial run)**') + '.', '',
        '| Check | Result | Seconds | Log |', '| --- | --- | ---: | --- |',
    ]
    for step in report['steps']:
        log = '-' if step['status'] == 'not_run' else f"[{step['log']}]({step['log']})"
        rows.append(f"| {step['name']} | {step['status']} | {step['seconds']:.1f} | {log} |")
    rows += ['', 'Environment, source changes, commands, exit codes and DLL hashes are in report.json.',
             'Complete docs/release-validation.md on real hardware before approving a release.', '']
    markdown = '\n'.join(rows)
    (directory / 'report.md').write_text(markdown, encoding='utf-8')
    return markdown


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--configuration', choices=PROFILES, help='Troubleshooting only; default runs both profiles')
    parser.add_argument('--output', type=Path, default=ROOT / 'target/release-validation')
    parser.add_argument('--timeout', type=int, default=1200, help='Seconds per command (default: 1200)')
    options = parser.parse_args()
    if options.timeout <= 0:
        parser.error('--timeout must be positive')
    directory = options.output.resolve()
    directory.mkdir(parents=True, exist_ok=True)
    profiles = [options.configuration] if options.configuration else list(PROFILES)
    report = {
        'schema_version': 1, 'started_utc': datetime.now(timezone.utc).isoformat(),
        'source': source_identity(), 'profiles': profiles, 'full_gate': profiles == list(PROFILES),
        'environment': {'platform': platform.platform(), 'machine': platform.machine(),
                        'python': sys.version, 'pointer_bits': struct.calcsize('P') * 8},
        'automated_status': 'running', 'manual_hardware_status': 'pending', 'steps': [], 'native_libraries': {},
    }
    error = None
    try:
        if sys.platform != 'win32' or struct.calcsize('P') != 8 or platform.machine().lower() not in ('amd64', 'x86_64'):
            raise RuntimeError('Run on x64 Windows using 64-bit Python and the MSVC Rust toolchain')
        if os.environ.get('CARGO_TARGET_DIR') or os.environ.get('CARGO_BUILD_TARGET'):
            raise RuntimeError('Unset CARGO_TARGET_DIR and CARGO_BUILD_TARGET so every runner uses target/debug and target/release')
        steps = [
            ('Rust toolchain', ['rustc', '-vV'], None),
            ('.NET SDK', ['dotnet', '--info'], None),
            *plan(profiles),
        ]
        failed = False
        for number, (name, command, profile) in enumerate(steps, 1):
            log = f'{number:02d}-' + re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-') + '.log'
            step = {'name': name, 'command': command, 'log': log, 'status': 'not_run', 'seconds': 0, 'exit_code': None}
            report['steps'].append(step)
            if failed:
                continue
            environment = os.environ.copy()
            # Child runners must not overwrite this runner's GitHub output keys.
            environment.pop('GITHUB_OUTPUT', None)
            environment.pop('GITHUB_STEP_SUMMARY', None)
            environment['PYTHONPATH'] = str(ROOT / 'bindings/python')
            environment['PYTHONUTF8'] = '1'
            environment['RUSTDOCFLAGS'] = '-D missing_docs -D rustdoc::broken_intra_doc_links'
            environment['CARGO_TERM_COLOR'] = 'never'
            environment['RUST_BACKTRACE'] = '1'
            # Explicit selection avoids a passing Release check against the Debug DLL.
            if profile:
                environment['OXIDE_LIBRARY'] = str(ROOT / 'target' / profile.lower() / 'oxide.dll')
            print(f'[{number}/{len(steps)}] {name}', flush=True)
            status, code, seconds = execute(command, directory / log, environment, options.timeout)
            if name == 'Rust toolchain' and status == 'passed':
                if 'host: x86_64-pc-windows-msvc' not in (directory / log).read_text(encoding='utf-8', errors='replace'):
                    with (directory / log).open('a', encoding='utf-8') as output:
                        output.write('\nSelect the x86_64-pc-windows-msvc Rust toolchain\n')
                    status = 'failed'
            step.update(status=status, exit_code=code, seconds=round(seconds, 3))
            print(f'  {status} ({seconds:.1f}s)', flush=True)
            failed = status != 'passed'
            if failed:
                error = name + ': ' + (directory / log).read_text(encoding='utf-8', errors='replace')[-2200:]
            report['automated_status'] = 'failed' if failed else 'running'
            write_report(directory, report)
        report['automated_status'] = 'failed' if failed else 'passed'
        for profile in profiles:
            library = ROOT / 'target' / profile.lower() / 'oxide.dll'
            if library.is_file():
                report['native_libraries'][profile] = {'path': str(library), 'sha256': hashlib.sha256(library.read_bytes()).hexdigest()}
    except (Exception, KeyboardInterrupt) as failure:
        error = str(failure) or type(failure).__name__
        report['automated_status'] = 'failed'
    report['finished_utc'] = datetime.now(timezone.utc).isoformat()
    report['error'] = error
    markdown = write_report(directory, report)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with Path(os.environ['GITHUB_STEP_SUMMARY']).open('a', encoding='utf-8') as output:
            output.write(markdown)
    if error:
        print(error, file=sys.stderr)
        if os.environ.get('GITHUB_OUTPUT'):
            detail = re.sub(r'\x1b\[[0-9;]*m', '', error)
            detail = re.sub(r'\s+', ' ', detail)[-2500:]
            with Path(os.environ['GITHUB_OUTPUT']).open('a', encoding='utf-8') as output:
                output.write('detail=' + detail + '\n')
    print(f'Release validation report: {directory / "report.md"}')
    return int(report['automated_status'] != 'passed')


if __name__ == '__main__':
    raise SystemExit(main())
