import http from 'node:http';
import { readFile, stat } from 'node:fs/promises';
import { dirname, extname, join, normalize, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  listCatalog,
  readDocument,
  readRequirementDetail,
  readRequirements,
  readServices,
} from './lib/harness.mjs';
import {
  createAndSwitchBusiness,
  currentBranch,
  listBusinesses,
  registerProject,
} from './lib/git.mjs';
import { readProtocolGraph } from './lib/protocol.mjs';

const here = dirname(fileURLToPath(import.meta.url));
const defaultRoot = resolve(here, '..');
const defaultPublicDir = join(here, 'public');
const MAX_BODY = 1024 * 1024;

function sendJson(res, status, value) {
  const body = JSON.stringify(value);
  res.writeHead(status, {
    'content-type': 'application/json; charset=utf-8',
    'cache-control': 'no-store',
    'content-length': Buffer.byteLength(body),
  });
  res.end(body);
}

function sendText(res, status, body, type = 'text/plain; charset=utf-8') {
  res.writeHead(status, {
    'content-type': type,
    'cache-control': 'no-store',
    'content-length': Buffer.byteLength(body),
  });
  res.end(body);
}

async function readJson(req) {
  let size = 0;
  const chunks = [];
  for await (const chunk of req) {
    size += chunk.length;
    if (size > MAX_BODY) throw new Error('request body too large');
    chunks.push(chunk);
  }
  if (chunks.length === 0) return {};
  try {
    return JSON.parse(Buffer.concat(chunks).toString('utf8'));
  } catch {
    throw new Error('invalid JSON body');
  }
}

async function safeGitState(root) {
  try {
    return {
      branch: await currentBranch(root),
      businesses: await listBusinesses(root),
    };
  } catch {
    return { branch: 'UNKNOWN', businesses: [] };
  }
}

async function projectView(root) {
  const services = await readServices(root);
  return Promise.all(services.map(async (service) => {
    const repoDir = join(root, 'repos', service.id);
    let local = false;
    try {
      local = (await stat(join(repoDir, '.git'))).isDirectory() || (await stat(join(repoDir, '.git'))).isFile();
    } catch {
      local = false;
    }
    let runbook = false;
    try {
      runbook = (await stat(join(root, 'docs/runbooks', `${service.id}-deployment.md`))).isFile();
    } catch {
      runbook = false;
    }
    return {
      ...service,
      local,
      runbook,
      onboarding: local && runbook ? 'PASS' : 'BLOCKED',
    };
  }));
}

async function serveStatic(publicDir, pathname, res) {
  const mapped = pathname === '/' ? '/index.html' : pathname;
  const relativePath = normalize(mapped).replace(/^([/\\])+/, '');
  const target = resolve(publicDir, relativePath);
  const publicRoot = resolve(publicDir);
  if (!(target === publicRoot || target.startsWith(`${publicRoot}/`))) return false;
  let body;
  try {
    body = await readFile(target);
  } catch (error) {
    if (error?.code === 'ENOENT') return false;
    throw error;
  }
  const types = {
    '.html': 'text/html; charset=utf-8',
    '.css': 'text/css; charset=utf-8',
    '.js': 'text/javascript; charset=utf-8',
    '.svg': 'image/svg+xml',
  };
  sendText(res, 200, body, types[extname(target)] ?? 'application/octet-stream');
  return true;
}

function errorStatus(error) {
  const message = String(error?.message ?? error);
  if (message.startsWith('BLOCKED:')) return 409;
  if (/invalid|必须|不能为空|outside|traversal|not a file|too large/i.test(message)) return 400;
  return 500;
}

export function createConsoleServer({ root = defaultRoot, publicDir = defaultPublicDir } = {}) {
  return http.createServer(async (req, res) => {
    try {
      const url = new URL(req.url ?? '/', 'http://127.0.0.1');
      const pathname = url.pathname;

      if (req.method === 'GET' && pathname === '/api/state') {
        const [gitState, projects, requirements] = await Promise.all([
          safeGitState(root),
          projectView(root),
          readRequirements(root),
        ]);
        const businessId = gitState.branch.startsWith('feature/') ? gitState.branch.slice('feature/'.length) : null;
        return sendJson(res, 200, {
          branch: gitState.branch,
          businessId,
          businesses: gitState.businesses,
          projects: projects.length,
          requirements: requirements.length,
          onboarding: !businessId ? 'CREATE_BUSINESS' : projects.length === 0 ? 'IMPORT_PROJECT' : 'READY',
        });
      }

      if (req.method === 'GET' && pathname === '/api/businesses') {
        return sendJson(res, 200, await safeGitState(root));
      }

      if (req.method === 'POST' && pathname === '/api/businesses') {
        const body = await readJson(req);
        const result = await createAndSwitchBusiness(root, body.businessId);
        return sendJson(res, 200, result);
      }

      if (req.method === 'GET' && pathname === '/api/projects') {
        return sendJson(res, 200, await projectView(root));
      }

      if (req.method === 'POST' && pathname === '/api/projects') {
        const body = await readJson(req);
        const result = await registerProject(root, body.serviceId, body.repository);
        return sendJson(res, 200, result);
      }

      if (req.method === 'GET' && pathname === '/api/requirements') {
        return sendJson(res, 200, await readRequirements(root));
      }

      if (req.method === 'GET' && pathname.startsWith('/api/requirements/')) {
        const id = decodeURIComponent(pathname.slice('/api/requirements/'.length));
        return sendJson(res, 200, await readRequirementDetail(root, id));
      }

      if (req.method === 'GET' && pathname === '/api/catalog') {
        return sendJson(res, 200, await listCatalog(root));
      }

      if (req.method === 'GET' && pathname === '/api/protocol') {
        return sendJson(res, 200, await readProtocolGraph(root, { listCatalog, readDocument }));
      }

      if (req.method === 'GET' && pathname === '/api/document') {
        const path = url.searchParams.get('path');
        if (!path) return sendJson(res, 400, { status: 'FAIL', error: 'path is required' });
        const content = await readDocument(root, path);
        return sendJson(res, 200, { path, content });
      }

      if (req.method === 'GET' && await serveStatic(publicDir, pathname, res)) return;
      return sendJson(res, 404, { status: 'FAIL', error: 'Not found' });
    } catch (error) {
      const status = errorStatus(error);
      return sendJson(res, status, {
        status: status === 409 ? 'BLOCKED' : 'FAIL',
        error: String(error?.message ?? error),
      });
    }
  });
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const host = process.env.CONSOLE_HOST || '127.0.0.1';
  const port = Number.parseInt(process.env.CONSOLE_PORT || '4173', 10);
  const server = createConsoleServer();
  server.listen(port, host, () => {
    console.log(`Agent Harness Console: http://${host}:${port}`);
  });
}
