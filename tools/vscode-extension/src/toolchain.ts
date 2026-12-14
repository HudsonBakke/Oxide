import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { Language } from './core.js';

const execute = promisify(execFile);

export interface ToolchainRequirement {
  readonly command: string;
  readonly arguments: readonly string[];
  readonly label: string;
  readonly minimumMajor?: number;
}

export function toolchainRequirement(language: Language): ToolchainRequirement {
  if (language === 'python') {
    return {
      command: 'python',
      arguments: ['-c', 'import struct,sys; print(sys.version.split()[0], struct.calcsize("P") * 8)'],
      label: '64-bit Python 3.11 or newer',
      minimumMajor: 3
    };
  }
  if (language === 'csharp') {
    return { command: 'dotnet', arguments: ['--version'], label: '.NET 10 SDK or newer', minimumMajor: 10 };
  }
  if (language === 'c' || language === 'cpp') {
    return { command: 'cmake', arguments: ['--version'], label: 'CMake and Visual Studio 2022 C++ build tools' };
  }
  return { command: 'cargo', arguments: ['--version'], label: 'stable Rust with the MSVC Windows toolchain' };
}

export function firstVersion(output: string): readonly number[] | undefined {
  const match = output.match(/(\d+)\.(\d+)(?:\.(\d+))?/);
  return match?.slice(1).map((value) => Number(value));
}

export async function ensureToolchain(language: Language): Promise<void> {
  const requirement = toolchainRequirement(language);
  let output: string;
  try {
    const result = await execute(requirement.command, [...requirement.arguments], { windowsHide: true });
    output = `${result.stdout}\n${result.stderr}`;
  } catch {
    throw new Error(`Install ${requirement.label}, then restart VS Code.`);
  }
  const version = firstVersion(output);
  if (requirement.minimumMajor !== undefined && (version === undefined || version[0] < requirement.minimumMajor)) {
    throw new Error(`Install ${requirement.label}; found ${output.trim() || 'an unknown version'}.`);
  }
  if (language === 'python' && (version === undefined || version[0] !== 3 || version[1] < 11)) {
    throw new Error(`Install ${requirement.label}; found ${output.trim() || 'an unknown version'}.`);
  }
  if (language === 'python' && !/\b64\b/.test(output)) {
    throw new Error(`Install ${requirement.label}; the selected Python interpreter is not 64-bit.`);
  }
}
