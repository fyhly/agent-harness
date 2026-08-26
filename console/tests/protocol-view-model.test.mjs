import test from 'node:test';
import assert from 'node:assert/strict';
import {
  buildWorkflowLanes,
  relationsFor,
  nodesByGroup,
} from '../public/protocol-view-model.js';

const graph = {
  nodes: [
    { path: '.agents/workflows/intake.md', group: 'workflows', title: 'Intake' },
    { path: '.agents/workflows/requirement-delivery.md', group: 'workflows', title: 'Requirement Delivery' },
    { path: '.agents/workflows/bug.md', group: 'workflows', title: 'Bug' },
    { path: '.agents/workflows/planning.md', group: 'workflows', title: 'Planning' },
    { path: '.agents/workflows/implementation-delivery.md', group: 'workflows', title: 'Implementation Delivery' },
    { path: '.agents/workflows/development.md', group: 'workflows', title: 'Development' },
    { path: '.agents/workflows/troubleshooting.md', group: 'workflows', title: 'Troubleshooting' },
    { path: '.agents/workflows/review.md', group: 'workflows', title: 'Review' },
    { path: '.agents/workflows/testing.md', group: 'workflows', title: 'Testing' },
    { path: '.agents/workflows/promotion.md', group: 'workflows', title: 'Promotion' },
    { path: '.agents/workflows/release.md', group: 'workflows', title: 'Release' },
    { path: '.agents/workflows/repository-onboarding.md', group: 'workflows', title: 'Repository Onboarding' },
    { path: '.agents/policies/delivery-safety.md', group: 'policies', title: 'Delivery Safety' },
    { path: '.agents/roles/developer.md', group: 'roles', title: 'Developer' },
  ],
  edges: [
    { source: '.agents/workflows/development.md', target: '.agents/policies/delivery-safety.md' },
    { source: '.agents/roles/developer.md', target: '.agents/workflows/development.md' },
  ],
};

test('buildWorkflowLanes maps only existing workflow nodes into the console delivery visualization', () => {
  const lanes = buildWorkflowLanes(graph);
  assert.deepEqual(lanes.onboarding.map((node) => node.title), ['Repository Onboarding']);
  assert.deepEqual(lanes.intake.map((node) => node.title), ['Intake']);
  assert.deepEqual(lanes.requirement.map((node) => node.title), ['Requirement Delivery']);
  assert.deepEqual(lanes.workItems.map((node) => node.title), ['Bug']);
  assert.deepEqual(lanes.planning.map((node) => node.title), ['Planning']);
  assert.deepEqual(lanes.implementation.map((node) => node.title), ['Implementation Delivery']);
  assert.deepEqual(lanes.delivery.map((node) => node.title), ['Development', 'Review', 'Testing', 'Promotion', 'Release']);
  assert.deepEqual(lanes.support.map((node) => node.title), ['Troubleshooting']);
});

test('relationsFor returns inbound and outbound current graph nodes', () => {
  const relations = relationsFor(graph, '.agents/workflows/development.md');
  assert.deepEqual(relations.outbound.map((node) => node.title), ['Delivery Safety']);
  assert.deepEqual(relations.inbound.map((node) => node.title), ['Developer']);
});

test('nodesByGroup returns stable alphabetic group views', () => {
  assert.deepEqual(nodesByGroup(graph, 'workflows').slice(0, 3).map((node) => node.title), ['Bug', 'Development', 'Implementation Delivery']);
});
