import { dirname, posix } from 'node:path';

const GROUPS = ['workflows', 'policies', 'roles', 'skills', 'templates'];
const PROTOCOL_PREFIX = '.agents/';

function protocolGroup(path) {
  const match = String(path).match(/^\.agents\/(workflows|policies|roles|skills|templates)\//);
  return match?.[1] ?? null;
}

function titleFromMarkdown(content, fallback) {
  const heading = String(content).split(/\r?\n/).find((line) => /^#\s+/.test(line));
  if (!heading) return fallback;
  const title = heading.replace(/^#\s+/, '').trim();
  const colon = title.indexOf('：');
  return colon >= 0 ? title.slice(colon + 1).trim() || fallback : title || fallback;
}

function nodeName(path) {
  const parts = String(path).split('/');
  const file = parts.at(-1) || path;
  if (file === 'README.md' && parts.length > 2) return parts.at(-2);
  if (file === 'SKILL.md' && parts.length > 2) return parts.at(-2);
  return file.replace(/\.md$/i, '');
}

export function resolveProtocolReference(sourcePath, href) {
  if (typeof href !== 'string') return null;
  let target = href.trim();
  if (!target || target.startsWith('#') || /^[a-z]+:\/\//i.test(target) || target.startsWith('mailto:')) return null;
  target = target.split('#', 1)[0].split('?', 1)[0];
  if (!target) return null;
  if (target.endsWith('/')) target += 'README.md';
  const base = posix.dirname(sourcePath.replaceAll('\\', '/'));
  const resolved = posix.normalize(posix.join(base, target));
  if (!resolved.startsWith(PROTOCOL_PREFIX) || !protocolGroup(resolved)) return null;
  if (!resolved.endsWith('.md')) return null;
  return resolved;
}

function markdownReferences(content) {
  const refs = [];
  const regex = /\[[^\]]*\]\(([^)]+)\)/g;
  for (const match of String(content).matchAll(regex)) refs.push(match[1]);
  return refs;
}

export function buildProtocolGraph(entries) {
  const normalized = entries
    .filter((entry) => protocolGroup(entry.path))
    .map((entry) => ({ path: entry.path.replaceAll('\\', '/'), content: String(entry.content ?? '') }));

  const nodePaths = new Set(normalized.map((entry) => entry.path));
  const nodes = normalized.map((entry) => ({
    path: entry.path,
    group: protocolGroup(entry.path),
    title: titleFromMarkdown(entry.content, nodeName(entry.path)),
  })).sort((a, b) => a.path.localeCompare(b.path));

  const edgeKeys = new Set();
  const edges = [];
  const unresolvedKeys = new Set();
  const unresolved = [];
  for (const entry of normalized) {
    for (const href of markdownReferences(entry.content)) {
      const target = resolveProtocolReference(entry.path, href);
      if (!target || target === entry.path) continue;
      if (!nodePaths.has(target)) {
        const key = `${entry.path}\u0000${target}`;
        if (!unresolvedKeys.has(key)) {
          unresolvedKeys.add(key);
          unresolved.push({ source: entry.path, target });
        }
        continue;
      }
      const key = `${entry.path}\u0000${target}`;
      if (edgeKeys.has(key)) continue;
      edgeKeys.add(key);
      edges.push({ source: entry.path, target });
    }
  }
  edges.sort((a, b) => `${a.source}\u0000${a.target}`.localeCompare(`${b.source}\u0000${b.target}`));
  unresolved.sort((a, b) => `${a.source}\u0000${a.target}`.localeCompare(`${b.source}\u0000${b.target}`));

  const counts = Object.fromEntries(GROUPS.map((group) => [group, nodes.filter((node) => node.group === group).length]));
  return { nodes, edges, unresolved, counts };
}

export async function readProtocolGraph(root, { listCatalog, readDocument }) {
  const catalog = await listCatalog(root);
  const entries = [];
  for (const group of GROUPS) {
    for (const item of catalog.protocol?.[group] || []) {
      entries.push({ path: item.path, content: await readDocument(root, item.path) });
    }
  }
  return buildProtocolGraph(entries);
}
