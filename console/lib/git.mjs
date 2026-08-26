import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { access, mkdir, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { readServices } from './harness.mjs';

const exec = promisify(execFile);
const ID_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;

async function git(root, args, options = {}) {
  const { stdout = '', stderr = '' } = await exec('git', args, { cwd: root, maxBuffer: 4 * 1024 * 1024, ...options });
  return { stdout: stdout.trimEnd(), stderr: stderr.trimEnd() };
}

export function assertBusinessId(value) {
  const id = String(value ?? '').trim();
  if (!ID_RE.test(id)) throw new Error('business-id 必须是小写 kebab-case');
  return id;
}

export function assertServiceId(value) {
  const id = String(value ?? '').trim();
  if (!ID_RE.test(id)) throw new Error('service-id 必须是小写 kebab-case');
  return id;
}

async function branchExists(root, branch) {
  try {
    await git(root, ['show-ref', '--verify', '--quiet', `refs/heads/${branch}`]);
    return true;
  } catch {
    return false;
  }
}

export async function findBaseBranch(root) {
  if (await branchExists(root, 'master')) return 'master';
  if (await branchExists(root, 'main')) return 'main';
  throw new Error('BLOCKED: 未找到 master 或 main 基线分支');
}

export async function currentBranch(root) {
  return (await git(root, ['branch', '--show-current'])).stdout || 'DETACHED';
}

export async function isClean(root) {
  return (await git(root, ['status', '--porcelain'])).stdout.length === 0;
}

export async function listBusinesses(root) {
  const output = (await git(root, ['for-each-ref', '--format=%(refname:short)', 'refs/heads/feature/*'])).stdout;
  return output.split(/\r?\n/).filter(Boolean).map((branch) => ({ branch, id: branch.slice('feature/'.length) })).sort((a, b) => a.id.localeCompare(b.id));
}

export async function createAndSwitchBusiness(root, businessId) {
  const id = assertBusinessId(businessId);
  if (!(await isClean(root))) throw new Error('BLOCKED: 当前 Git 工作区存在未提交变更，不能切换业务分支');
  const branch = `feature/${id}`;
  if (await branchExists(root, branch)) {
    await git(root, ['switch', branch]);
    return { status: 'PASS', id, branch, created: false };
  }
  const base = await findBaseBranch(root);
  await git(root, ['switch', '-c', branch, base]);
  return { status: 'PASS', id, branch, base, created: true };
}

export function serializeServices(services) {
  const normalized = [...services].map(({ id, repository }) => ({ id: assertServiceId(id), repository: String(repository).trim() })).sort((a, b) => a.id.localeCompare(b.id));
  if (normalized.length === 0) return 'schema_version: 1\nservices: {}\n';
  return `schema_version: 1\nservices:\n${normalized.map(({ id, repository }) => `  ${id}: ${JSON.stringify(repository)}`).join('\n')}\n`;
}

async function pathExists(path) {
  try {
    await access(path);
    return true;
  } catch {
    return false;
  }
}

function assertRepository(value) {
  const repository = String(value ?? '').trim();
  if (!repository || /[\0\r\n]/.test(repository)) throw new Error('Repository 不能为空或包含换行');
  return repository;
}

export async function registerProject(root, serviceId, repositoryValue) {
  const id = assertServiceId(serviceId);
  const repository = assertRepository(repositoryValue);
  const branch = await currentBranch(root);
  if (!branch.startsWith('feature/')) throw new Error('BLOCKED: 只有 feature/<business-id> 业务分支可以导入项目');
  if (!(await isClean(root))) throw new Error('BLOCKED: 当前 Git 工作区存在未提交变更，不能导入项目');

  const services = await readServices(root);
  const sameId = services.find((item) => item.id === id);
  const sameRepo = services.find((item) => item.repository === repository && item.id !== id);
  if (sameId && sameId.repository !== repository) throw new Error(`BLOCKED: Service ${id} 已登记其他 Repository`);
  if (sameRepo) throw new Error(`BLOCKED: Repository 已由 Service ${sameRepo.id} 登记`);

  try {
    await exec('git', ['ls-remote', '--symref', repository, 'HEAD'], { cwd: root, maxBuffer: 4 * 1024 * 1024 });
  } catch (error) {
    throw new Error(`BLOCKED: 无法验证 Repository: ${error?.stderr?.trim() || error?.message || 'unknown error'}`);
  }

  const reposDir = join(root, 'repos');
  const target = join(reposDir, id);
  await mkdir(reposDir, { recursive: true });
  if (await pathExists(target)) {
    let origin;
    try {
      origin = (await git(target, ['remote', 'get-url', 'origin'])).stdout;
    } catch {
      throw new Error(`BLOCKED: repos/${id} 已存在但不是可验证的 Git Repository`);
    }
    if (origin !== repository) throw new Error(`BLOCKED: repos/${id} 的 origin 与登记 Repository 不一致`);
    if (!(await isClean(target))) throw new Error(`BLOCKED: repos/${id} 存在未提交变更，拒绝同步`);
  } else {
    await exec('git', ['clone', repository, target], { cwd: root, maxBuffer: 16 * 1024 * 1024 });
  }

  let committed = false;
  if (!sameId) {
    const nextServices = [...services, { id, repository }];
    const servicesPath = join(root, 'docs/system/services.yaml');
    await writeFile(servicesPath, serializeServices(nextServices), 'utf8');
    await git(root, ['add', 'docs/system/services.yaml']);
    await git(root, ['commit', '-m', `chore: onboard ${id} repository`]);
    committed = true;
  }

  const runbookPath = join(root, 'docs/runbooks', `${id}-deployment.md`);
  const runbookReady = await pathExists(runbookPath);
  return {
    status: runbookReady ? 'PASS' : 'BLOCKED',
    service: id,
    repository,
    branch,
    committed,
    runbook: runbookReady ? `docs/runbooks/${id}-deployment.md` : null,
    summary: runbookReady
      ? `Repository ${id} 已登记、同步并存在 Deployment Runbook`
      : `Repository ${id} 已登记并同步；Deployment Runbook 尚无可验证来源，Repository Onboarding 保持 BLOCKED`,
  };
}

export { git };
