import test from 'node:test';
import assert from 'node:assert/strict';
import {
  buildProtocolGraph,
  resolveProtocolReference,
} from '../lib/protocol.mjs';

test('resolveProtocolReference normalizes relative markdown links into protocol paths', () => {
  assert.equal(
    resolveProtocolReference('.agents/workflows/development.md', '../policies/delivery-safety.md'),
    '.agents/policies/delivery-safety.md',
  );
  assert.equal(
    resolveProtocolReference('.agents/skills/git-delivery/SKILL.md', '../../workflows/review.md#gate'),
    '.agents/workflows/review.md',
  );
  assert.equal(
    resolveProtocolReference('.agents/roles/developer.md', '../policies/'),
    '.agents/policies/README.md',
  );
});

test('resolveProtocolReference ignores external and non-protocol links', () => {
  assert.equal(resolveProtocolReference('.agents/workflows/development.md', 'https://example.com/x.md'), null);
  assert.equal(resolveProtocolReference('.agents/workflows/development.md', '../../docs/testing/README.md'), null);
  assert.equal(resolveProtocolReference('.agents/workflows/development.md', '#local'), null);
});

test('buildProtocolGraph creates typed nodes and unique cross-document edges from existing markdown links', () => {
  const graph = buildProtocolGraph([
    {
      path: '.agents/workflows/development.md',
      content: '# Development\n\n遵守 [Delivery Safety](../policies/delivery-safety.md) 与 [Developer](../roles/developer.md)。\n再次引用 [Delivery Safety](../policies/delivery-safety.md)。',
    },
    {
      path: '.agents/policies/delivery-safety.md',
      content: '# Delivery Safety\n',
    },
    {
      path: '.agents/roles/developer.md',
      content: '# Developer\n\n使用 [Issue Worktree](../skills/issue-worktree/SKILL.md)。',
    },
    {
      path: '.agents/skills/issue-worktree/SKILL.md',
      content: '# Issue Worktree\n',
    },
  ]);

  assert.deepEqual(graph.counts, {
    workflows: 1,
    policies: 1,
    roles: 1,
    skills: 1,
    templates: 0,
  });
  assert.equal(graph.nodes.find((node) => node.path === '.agents/workflows/development.md').title, 'Development');
  assert.equal(graph.nodes.find((node) => node.path === '.agents/workflows/development.md').group, 'workflows');
  assert.deepEqual(
    graph.edges.map((edge) => [edge.source, edge.target]).sort(),
    [
      ['.agents/roles/developer.md', '.agents/skills/issue-worktree/SKILL.md'],
      ['.agents/workflows/development.md', '.agents/policies/delivery-safety.md'],
      ['.agents/workflows/development.md', '.agents/roles/developer.md'],
    ],
  );
});

test('buildProtocolGraph keeps unresolved protocol references as evidence without inventing target nodes', () => {
  const graph = buildProtocolGraph([
    {
      path: '.agents/workflows/development.md',
      content: '# Development\n\n遵守 [Missing](../policies/missing.md)。',
    },
  ]);
  assert.equal(graph.nodes.length, 1);
  assert.equal(graph.edges.length, 0);
  assert.deepEqual(graph.unresolved, [{
    source: '.agents/workflows/development.md',
    target: '.agents/policies/missing.md',
  }]);
});
