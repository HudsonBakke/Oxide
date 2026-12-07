import { createHash } from 'node:crypto';
import { createReadStream, createWriteStream } from 'node:fs';
import * as fs from 'node:fs/promises';
import { IncomingMessage } from 'node:http';
import * as https from 'node:https';
import * as path from 'node:path';
import { pipeline } from 'node:stream/promises';
import AdmZip from 'adm-zip';
import * as vscode from 'vscode';
import { PackageManifest, Release, expectedArchiveDigest, safeArchivePath, selectSdkAssets } from './sdk-core.js';

const repository = 'HudsonBakke/Oxide';
const sdkCacheRevision = 2;

function requestUrl(url: string, redirects = 0): Promise<IncomingMessage> {
  if (redirects > 5) return Promise.reject(new Error('Too many redirects while downloading the Oxide SDK.'));
  return new Promise((resolve, reject): void => {
    const outgoing = https.get(url, {
      headers: { Accept: 'application/vnd.github+json', 'User-Agent': 'oxide-vscode' }
    }, (response): void => {
      if (response.statusCode !== undefined && response.statusCode >= 300 && response.statusCode < 400) {
        const location = response.headers.location;
        response.resume();
        if (location === undefined) reject(new Error(`GitHub returned redirect ${response.statusCode} without a location.`));
        else requestUrl(new URL(location, url).toString(), redirects + 1).then(resolve, reject);
      } else if (response.statusCode !== 200) {
        response.resume();
        reject(new Error(`GitHub returned HTTP ${response.statusCode ?? 'unknown'} for ${url}.`));
      } else resolve(response);
    });
    outgoing.on('error', reject);
  });
}

async function downloadJson<T>(url: string): Promise<T> {
  const response = await requestUrl(url);
  const chunks: Buffer[] = [];
  for await (const chunk of response) chunks.push(Buffer.from(chunk));
  return JSON.parse(Buffer.concat(chunks).toString('utf8')) as T;
}

async function downloadFile(url: string, destination: string, progress: vscode.Progress<{ increment?: number; message?: string }>): Promise<void> {
  const response = await requestUrl(url);
  const total = Number(response.headers['content-length'] ?? 0);
  let received = 0;
  response.on('data', (chunk: Buffer): void => {
    received += chunk.length;
    if (total > 0) progress.report({ increment: chunk.length * 100 / total, message: `${Math.floor(received / 1048576)} MB` });
  });
  await pipeline(response, createWriteStream(destination, { flags: 'wx' }));
}

async function sha256(file: string): Promise<string> {
  const hash = createHash('sha256');
  for await (const chunk of createReadStream(file)) hash.update(chunk);
  return hash.digest('hex');
}

async function extractArchive(archive: string, destination: string): Promise<void> {
  const zip = new AdmZip(archive);
  await fs.mkdir(destination, { recursive: true });
  for (const entry of zip.getEntries()) {
    const output = safeArchivePath(destination, entry.entryName);
    if (entry.isDirectory) await fs.mkdir(output, { recursive: true });
    else {
      await fs.mkdir(path.dirname(output), { recursive: true });
      await fs.writeFile(output, entry.getData(), { flag: 'wx' });
    }
  }
}

async function findSdkRoot(directory: string): Promise<string> {
  const children = await fs.readdir(directory, { withFileTypes: true });
  const candidates = children.filter((child) => child.isDirectory() && child.name.startsWith('oxide-sdk-'));
  if (candidates.length !== 1) throw new Error('The SDK archive did not contain one Oxide SDK directory.');
  const root = path.join(directory, candidates[0].name);
  await fs.access(path.join(root, 'starters'));
  return root;
}

async function installSdk(context: vscode.ExtensionContext, releaseTag: string): Promise<string> {
  const finalDirectory = path.join(
    context.globalStorageUri.fsPath,
    'sdks',
    `v${sdkCacheRevision}`,
    releaseTag
  );
  try {
    const installed = JSON.parse(await fs.readFile(path.join(finalDirectory, 'installed.json'), 'utf8')) as { root: string };
    await fs.access(path.join(installed.root, 'starters'));
    return installed.root;
  } catch { /* Install or repair below. */ }

  return vscode.window.withProgress({
    location: vscode.ProgressLocation.Notification, title: 'Installing the Oxide SDK', cancellable: false
  }, async (progress): Promise<string> => {
    const release = await downloadJson<Release>(`https://api.github.com/repos/${repository}/releases/tags/${encodeURIComponent(releaseTag)}`);
    const assets = selectSdkAssets(release);
    progress.report({ message: 'Reading package manifest' });
    const manifest = await downloadJson<PackageManifest>(assets.manifest.browser_download_url);
    const expected = expectedArchiveDigest(manifest, assets.archive.name);
    const staging = `${finalDirectory}.installing`;
    await fs.rm(staging, { recursive: true, force: true });
    await fs.mkdir(staging, { recursive: true });
    const archive = path.join(staging, assets.archive.name);
    try {
      progress.report({ message: 'Downloading' });
      await downloadFile(assets.archive.browser_download_url, archive, progress);
      progress.report({ message: 'Verifying' });
      if (await sha256(archive) !== expected) throw new Error('The downloaded SDK failed SHA-256 verification.');
      const extracted = path.join(staging, 'contents');
      progress.report({ message: 'Extracting' });
      await extractArchive(archive, extracted);
      await fs.rm(archive, { force: true });
      const relativeRoot = path.relative(staging, await findSdkRoot(extracted));
      await fs.writeFile(path.join(staging, 'installed.json'), JSON.stringify({
        release: releaseTag, version: manifest.version, archive: assets.archive.name,
        sha256: expected, root: path.join(finalDirectory, relativeRoot)
      }, undefined, 2) + '\n');
      await fs.rm(finalDirectory, { recursive: true, force: true });
      await fs.rename(staging, finalDirectory);
      return path.join(finalDirectory, relativeRoot);
    } catch (error) {
      await fs.rm(staging, { recursive: true, force: true });
      throw error;
    }
  });
}

export async function resolveSdk(context: vscode.ExtensionContext): Promise<vscode.Uri> {
  if (process.platform !== 'win32' || process.arch !== 'x64') throw new Error('Oxide currently requires 64-bit Windows.');
  const configuration = vscode.workspace.getConfiguration('oxide');
  const override = configuration.get<string>('sdkPath', '').trim();
  if (override !== '') return vscode.Uri.file(override);
  const release = configuration.get<string>('sdkRelease', 'sdk-development').trim();
  if (release === '') throw new Error('The Oxide SDK release tag is empty.');
  if (!/^[A-Za-z0-9._-]+$/.test(release)) throw new Error('The Oxide SDK release tag contains unsupported characters.');
  return vscode.Uri.file(await installSdk(context, release));
}

export async function clearCachedSdk(context: vscode.ExtensionContext): Promise<void> {
  await fs.rm(path.join(context.globalStorageUri.fsPath, 'sdks'), { recursive: true, force: true });
}
