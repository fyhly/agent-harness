import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, mkdir, writeFile, readFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import {
  assertBusinessId,
  assertServiceId,
  findBaseBranch,
  createAndSwitchBusiness,
  serializeServices,
} from '../lib/git.mjs';

const exec = promisify(execFile);

async function git(cwd, args) {
  return exec('git', args, { cwd });
}

async function repoFixture() {
  const root = await mkdtemp(join(tmpdir(), 'harness-git-'));
  await git(root, ['init', '-b', 'main']);
  await git(root, ['config', 'user.email', 'console@example.test']);
  await git(root, ['config', 'user.name', 'Console Test']);
  await mkdir(join(root, 'docs/system'), { recursive: true });
  await writeFile(join(root, 'docs/system/services.yaml'), 'schema_version: 1\nservices: {}\n');
  await writeFile(join(root, '.gitignore'), 'repos/\n');
  await git(root, ['add', '.']);
  await git(root, ['commit', '-m', 'init']);
  return root;
}

test('business and service ids accept lowercase kebab-case only', () => {
  assert.equal(assertBusinessId('stock-quant'), 'stock-quant');
  assert.equal(assertServiceId('backtest-engine'), 'backtest-engine');
  assert.throws(() => assertBusinessId('Stock Quant'));
  assert.throws(() => assertServiceId('../service'));
});

test('findBaseBranch uses existing master first, then main', async () => {
  const root = await repoFixture();
  assert.equal(await findBaseBranch(root), 'main');
  await git(root, ['branch', 'master']);
  assert.equal(await findBaseBranch(root), 'master');
});

test('createAndSwitchBusiness creates feature branch only from clean workspace', async () => {
  const root = await repoFixture();
  const result = await createAndSwitchBusiness(root, 'stock-quant');
  assert.equal(result.branch, 'feature/stock-quant');
  assert.equal((await git(root, ['branch', '--show-current'])).stdout.trim(), 'feature/stock-quant');
  await writeFile(join(root, 'dirty.txt'), 'dirty');
  await assert.rejects(() => createAndSwitchBusiness(root, 'another-business'), /BLOCKED/);
});

test('serializeServices preserves the minimal schema and stable order', () => {
  const text = serializeServices([
    { id: 'zeta', repository: 'git@example.com:zeta.git' },
    { id: 'alpha', repository: 'https://example.com/alpha.git' },
  ]);
  assert.equal(text, 'schema_version: 1\nservices:\n  alpha: "https://example.com/alpha.git"\n  zeta: "git@example.com:zeta.git"\n');
});

test('registerProject validates repository, clones it, registers service and reports BLOCKED without runbook', async () => {
  const { registerProject } = await import('../lib/git.mjs');
  const root = await repoFixture();
  await createAndSwitchBusiness(root, 'stock-quant');

  const source = await mkdtemp(join(tmpdir(), 'service-source-'));
  await git(source, ['init', '-b', 'main']);
  await git(source, ['config', 'user.email', 'service@example.test']);
  await git(source, ['config', 'user.name', 'Service Test']);
  await writeFile(join(source, 'README.md'), '# Service\n');
  await git(source, ['add', '.']);
  await git(source, ['commit', '-m', 'init service']);

  const result = await registerProject(root, 'backtest-engine', source);
  assert.equal(result.status, 'BLOCKED');
  assert.match(result.summary, /Runbook/);
  const services = await readFile(join(root, 'docs/system/services.yaml'), 'utf8');
  assert.match(services, /backtest-engine/);
  assert.equal((await git(join(root, 'repos/backtest-engine'), ['branch', '--show-current'])).stdout.trim(), 'main');
  assert.equal((await git(root, ['status', '--porcelain'])).stdout.trim(), '');
});
