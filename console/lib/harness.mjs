import { readdir, readFile, realpath, stat } from 'node:fs/promises';
import { join, relative, resolve, sep, basename } from 'node:path';

const READABLE_ROOTS = ['.agents', 'docs', 'work'];

function cleanInline(value) {
  const text = String(value ?? '').trim();
  if (text.startsWith('`') && text.endsWith('`')) return text.slice(1, -1).trim();
  return text;
}

export function parseMarkdownRecord(content, fallbackId = '') {
  const lines = String(content).split(/\r?\n/);
  const heading = lines.find((line) => /^#\s+/.test(line)) ?? '';
  const rawTitle = heading.replace(/^#\s+/, '').trim();
  const title = rawTitle.includes('：') ? rawTitle.split('：').slice(1).join('：').trim() : rawTitle;
  const metadata = {};
  for (const line of lines) {
    const match = line.match(/^\s*-\s*([^：:]+)[：:]\s*(.+?)\s*$/);
    if (!match) continue;
    metadata[match[1].trim()] = cleanInline(match[2]);
  }
  const id = metadata.ID || metadata.Id || metadata.id || fallbackId;
  const status = metadata['状态'] || metadata.Status || 'UNKNOWN';
  return { id, title: title || id || basename(fallbackId), status, metadata, content: String(content) };
}

export async function readServices(root) {
  const path = join(root, 'docs/system/services.yaml');
  let text;
  try {
    text = await readFile(path, 'utf8');
  } catch (error) {
    if (error?.code === 'ENOENT') return [];
    throw error;
  }
  const services = [];
  let inServices = false;
  for (const raw of text.split(/\r?\n/)) {
    if (/^services:\s*\{\s*\}\s*$/.test(raw.trim())) return [];
    if (/^services:\s*$/.test(raw.trim())) {
      inServices = true;
      continue;
    }
    if (!inServices) continue;
    const match = raw.match(/^\s{2}([a-z0-9]+(?:-[a-z0-9]+)*)\s*:\s*(.+?)\s*$/);
    if (!match) continue;
    let repository = match[2].trim();
    if (repository.startsWith('"') && repository.endsWith('"')) {
      try { repository = JSON.parse(repository); } catch { repository = repository.slice(1, -1); }
    }
    services.push({ id: match[1], repository });
  }
  return services.sort((a, b) => a.id.localeCompare(b.id));
}

async function listDirectories(path) {
  try {
    return (await readdir(path, { withFileTypes: true })).filter((entry) => entry.isDirectory()).map((entry) => entry.name).sort();
  } catch (error) {
    if (error?.code === 'ENOENT') return [];
    throw error;
  }
}

async function listFiles(path, suffix = '.md') {
  try {
    return (await readdir(path, { withFileTypes: true })).filter((entry) => entry.isFile() && (!suffix || entry.name.endsWith(suffix))).map((entry) => entry.name).sort();
  } catch (error) {
    if (error?.code === 'ENOENT') return [];
    throw error;
  }
}

async function readRecord(path, fallbackId = '') {
  const content = await readFile(path, 'utf8');
  return parseMarkdownRecord(content, fallbackId);
}

export async function readRequirements(root) {
  const base = join(root, 'work/requirements');
  const dirs = await listDirectories(base);
  const items = [];
  for (const id of dirs) {
    const path = join(base, id, 'requirement.md');
    try {
      const record = await readRecord(path, id);
      items.push({ ...record, path: relative(root, path).split(sep).join('/') });
    } catch (error) {
      if (error?.code !== 'ENOENT') throw error;
    }
  }
  return items.sort((a, b) => b.id.localeCompare(a.id));
}

function milestoneIdFromIssue(issue) {
  const raw = issue.metadata['Milestone'] || '';
  const match = raw.match(/MS-[0-9]{8}-[a-z0-9-]+/);
  return match?.[0] ?? null;
}

export async function readRequirementDetail(root, requirementId) {
  if (!/^REQ-[A-Za-z0-9-]+$/.test(requirementId)) throw new Error('invalid requirement id');
  const base = join(root, 'work/requirements', requirementId);
  const requirementPath = join(base, 'requirement.md');
  const requirement = { ...(await readRecord(requirementPath, requirementId)), path: relative(root, requirementPath).split(sep).join('/') };

  let solution = null;
  try {
    const solutionPath = join(base, 'solution.md');
    solution = { ...(await readRecord(solutionPath, 'solution')), path: relative(root, solutionPath).split(sep).join('/') };
  } catch (error) {
    if (error?.code !== 'ENOENT') throw error;
  }

  const issueRecords = [];
  for (const file of await listFiles(join(base, 'issues'))) {
    const issuePath = join(base, 'issues', file);
    const id = file.replace(/\.md$/, '');
    const issue = { ...(await readRecord(issuePath, id)), path: relative(root, issuePath).split(sep).join('/') };
    const planPath = join(base, 'plans', file);
    try {
      issue.plan = { ...(await readRecord(planPath, id)), path: relative(root, planPath).split(sep).join('/') };
    } catch (error) {
      if (error?.code === 'ENOENT') issue.plan = null;
      else throw error;
    }
    issueRecords.push(issue);
  }

  const milestones = [];
  const milestoneRoot = join(base, 'milestones');
  for (const milestoneDir of await listDirectories(milestoneRoot)) {
    const milestonePath = join(milestoneRoot, milestoneDir, 'README.md');
    try {
      const milestone = { ...(await readRecord(milestonePath, milestoneDir)), path: relative(root, milestonePath).split(sep).join('/') };
      milestone.issues = issueRecords.filter((issue) => milestoneIdFromIssue(issue) === milestone.id);
      milestones.push(milestone);
    } catch (error) {
      if (error?.code !== 'ENOENT') throw error;
    }
  }

  const assigned = new Set(milestones.flatMap((milestone) => milestone.issues.map((issue) => issue.id)));
  const unassignedIssues = issueRecords.filter((issue) => !assigned.has(issue.id));

  const optional = {};
  for (const name of ['decisions.md']) {
    const path = join(base, name);
    try {
      optional[name.replace('.md', '')] = { ...(await readRecord(path, name)), path: relative(root, path).split(sep).join('/') };
    } catch (error) {
      if (error?.code !== 'ENOENT') throw error;
    }
  }

  const releases = [];
  for (const file of await listFiles(join(base, 'release'))) {
    const path = join(base, 'release', file);
    releases.push({ ...(await readRecord(path, file.replace(/\.md$/, ''))), path: relative(root, path).split(sep).join('/') });
  }

  return { requirement, solution, milestones, unassignedIssues, releases, ...optional };
}

async function walkFiles(root, dir, predicate = () => true) {
  const base = join(root, dir);
  const result = [];
  async function walk(current) {
    let entries;
    try {
      entries = await readdir(current, { withFileTypes: true });
    } catch (error) {
      if (error?.code === 'ENOENT') return;
      throw error;
    }
    for (const entry of entries.sort((a, b) => a.name.localeCompare(b.name))) {
      const path = join(current, entry.name);
      if (entry.isDirectory()) await walk(path);
      else if (entry.isFile()) {
        const rel = relative(root, path).split(sep).join('/');
        if (predicate(rel)) result.push({ name: entry.name, path: rel });
      }
    }
  }
  await walk(base);
  return result;
}

export async function listCatalog(root) {
  const protocol = {};
  for (const group of ['workflows', 'policies', 'roles', 'skills', 'templates']) {
    protocol[group] = await walkFiles(root, `.agents/${group}`, (path) => path.endsWith('.md'));
  }

  const systemDirs = ['docs/system', 'docs/architecture', 'docs/design', 'docs/rfcs', 'docs/adr', 'docs/testing', 'docs/runbooks', 'docs/postmortems'];
  const system = [];
  for (const dir of systemDirs) {
    const items = await walkFiles(root, dir, (path) => {
      if (path === 'docs/system/dependencies.yaml') return false;
      return path.endsWith('.md') || path.endsWith('.yaml');
    });
    system.push(...items);
  }
  return { protocol, system };
}

export async function resolveReadableDocument(root, requestedPath) {
  if (typeof requestedPath !== 'string' || requestedPath.includes('\0')) throw new Error('invalid path');
  const normalized = requestedPath.replaceAll('\\', '/').replace(/^\/+/, '');
  if (!READABLE_ROOTS.some((prefix) => normalized === prefix || normalized.startsWith(`${prefix}/`))) {
    throw new Error('path outside readable roots');
  }
  const rootReal = await realpath(root);
  const target = resolve(root, normalized);
  const targetReal = await realpath(target);
  if (!(targetReal === rootReal || targetReal.startsWith(`${rootReal}${sep}`))) throw new Error('path traversal blocked');
  const info = await stat(targetReal);
  if (!info.isFile()) throw new Error('document is not a file');
  return targetReal;
}

export async function readDocument(root, requestedPath) {
  const target = await resolveReadableDocument(root, requestedPath);
  return readFile(target, 'utf8');
}
