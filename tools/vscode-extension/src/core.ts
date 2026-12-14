export const languages = ['csharp', 'cpp', 'c', 'python', 'rust'] as const;

export type Language = typeof languages[number];

export interface LanguageDescription {
  readonly id: Language;
  readonly label: string;
  readonly starterDirectory: string;
}

export const languageDescriptions: readonly LanguageDescription[] = [
  { id: 'csharp', label: 'C#', starterDirectory: 'csharp' },
  { id: 'cpp', label: 'C++', starterDirectory: 'cpp' },
  { id: 'c', label: 'C', starterDirectory: 'c' },
  { id: 'python', label: 'Python', starterDirectory: 'python' },
  { id: 'rust', label: 'Rust', starterDirectory: 'rust' }
];

export function validateProjectName(value: string): string | undefined {
  if (value.length === 0) return 'Enter a project name.';
  if (!/^[A-Za-z][A-Za-z0-9_-]*$/.test(value)) {
    return 'Use letters, numbers, underscores, or hyphens, beginning with a letter.';
  }
  return undefined;
}

export function languageById(id: string): LanguageDescription | undefined {
  return languageDescriptions.find((language) => language.id === id);
}
