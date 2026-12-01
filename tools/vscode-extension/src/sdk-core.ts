import * as path from 'node:path';

export interface ReleaseAsset {
  readonly name: string;
  readonly browser_download_url: string;
}

export interface Release {
  readonly tag_name: string;
  readonly assets: readonly ReleaseAsset[];
}

export interface PackageManifest {
  readonly version: string;
  readonly artifacts: Readonly<Record<string, string>>;
}

export function selectSdkAssets(release: Release): { archive: ReleaseAsset; manifest: ReleaseAsset } {
  const archives = release.assets.filter((asset) => /^oxide-sdk-.+-windows-x64\.zip$/.test(asset.name));
  const manifest = release.assets.find((asset) => asset.name === 'manifest.json');
  if (archives.length !== 1 || manifest === undefined) {
    throw new Error(`Release ${release.tag_name} does not contain one Windows x64 SDK and manifest.json.`);
  }
  return { archive: archives[0], manifest };
}

export function expectedArchiveDigest(manifest: PackageManifest, archiveName: string): string {
  const digest = manifest.artifacts[archiveName];
  if (digest === undefined || !/^[0-9a-f]{64}$/.test(digest)) {
    throw new Error(`The package manifest has no valid checksum for ${archiveName}.`);
  }
  return digest;
}

export function safeArchivePath(root: string, entryName: string): string {
  const normalized = entryName.replaceAll('\\', '/');
  if (normalized.startsWith('/') || /^[A-Za-z]:/.test(normalized)) {
    throw new Error(`The SDK archive contains an absolute path: ${entryName}`);
  }
  const destination = path.resolve(root, normalized);
  const relative = path.relative(path.resolve(root), destination);
  if (relative.startsWith('..') || path.isAbsolute(relative)) {
    throw new Error(`The SDK archive escapes its destination: ${entryName}`);
  }
  return destination;
}
