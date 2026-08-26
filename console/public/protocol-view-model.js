const FLOW_PATHS = {
  onboarding: ['.agents/workflows/repository-onboarding.md'],
  intake: ['.agents/workflows/intake.md'],
  requirement: ['.agents/workflows/requirement-delivery.md'],
  workItems: [
    '.agents/workflows/bug.md',
    '.agents/workflows/incident.md',
    '.agents/workflows/tech-debt.md',
    '.agents/workflows/maintenance.md',
  ],
  planning: ['.agents/workflows/planning.md'],
  implementation: ['.agents/workflows/implementation-delivery.md'],
  delivery: [
    '.agents/workflows/development.md',
    '.agents/workflows/review.md',
    '.agents/workflows/testing.md',
    '.agents/workflows/promotion.md',
    '.agents/workflows/release.md',
  ],
  support: [
    '.agents/workflows/troubleshooting.md',
    '.agents/workflows/documentation-maintenance.md',
  ],
};

function nodeMap(graph) {
  return new Map((graph?.nodes || []).map((node) => [node.path, node]));
}

export function buildWorkflowLanes(graph) {
  const nodes = nodeMap(graph);
  return Object.fromEntries(Object.entries(FLOW_PATHS).map(([lane, paths]) => [
    lane,
    paths.map((path) => nodes.get(path)).filter(Boolean),
  ]));
}

export function nodesByGroup(graph, group) {
  return (graph?.nodes || [])
    .filter((node) => node.group === group)
    .slice()
    .sort((a, b) => a.title.localeCompare(b.title) || a.path.localeCompare(b.path));
}

export function relationsFor(graph, path) {
  const nodes = nodeMap(graph);
  const inboundPaths = new Set();
  const outboundPaths = new Set();
  for (const edge of graph?.edges || []) {
    if (edge.source === path) outboundPaths.add(edge.target);
    if (edge.target === path) inboundPaths.add(edge.source);
  }
  const stable = (paths) => [...paths].map((item) => nodes.get(item)).filter(Boolean).sort((a, b) => a.group.localeCompare(b.group) || a.title.localeCompare(b.title));
  return { inbound: stable(inboundPaths), outbound: stable(outboundPaths) };
}
