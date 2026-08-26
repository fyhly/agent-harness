import { buildWorkflowLanes, nodesByGroup, relationsFor } from './protocol-view-model.js';

const style = document.createElement('link');
style.rel = 'stylesheet';
style.href = '/protocol.css';
document.head.append(style);

const GROUPS = [['workflows', 'Workflow'], ['policies', 'Policy'], ['roles', 'Role'], ['skills', 'Skill'], ['templates', 'Template']];
const MODES = [['flow', '工作流视图'], ['relations', '关系视图'], ['documents', '文档视图']];
const ui = { mode: 'flow', group: 'workflows', selected: null, graph: null, catalog: null, rendering: false };
const content = document.querySelector('#content');
const title = document.querySelector('#sectionTitle');
const subtitle = document.querySelector('#sectionSubtitle');
const eyebrow = document.querySelector('#sectionEyebrow');
let observer;

function escapeHtml(value) {
  return String(value ?? '').replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;').replaceAll("'", '&#039;');
}

function inlineMarkdown(value) {
  return value.replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
}

function markdown(source) {
  const lines = escapeHtml(source || '').split(/\r?\n/);
  let html = '', inCode = false, inList = false;
  for (const line of lines) {
    if (line.startsWith('```')) {
      if (inList) { html += '</ul>'; inList = false; }
      html += inCode ? '</code></pre>' : '<pre><code>';
      inCode = !inCode;
      continue;
    }
    if (inCode) { html += `${line}\n`; continue; }
    const heading = line.match(/^(#{1,3})\s+(.+)$/);
    if (heading) {
      if (inList) { html += '</ul>'; inList = false; }
      html += `<h${heading[1].length}>${inlineMarkdown(heading[2])}</h${heading[1].length}>`;
      continue;
    }
    const item = line.match(/^\s*-\s+(.+)$/);
    if (item) {
      if (!inList) { html += '<ul>'; inList = true; }
      html += `<li>${inlineMarkdown(item[1])}</li>`;
      continue;
    }
    if (inList) { html += '</ul>'; inList = false; }
    if (line.trim()) html += `<p>${inlineMarkdown(line)}</p>`;
  }
  if (inList) html += '</ul>';
  if (inCode) html += '</code></pre>';
  return html;
}

async function getJson(path) {
  const response = await fetch(path, { headers: { accept: 'application/json' } });
  if (!response.ok) throw new Error(HTTP ${response.status}`);
  return response.json();
}

function active() {
  return Boolean(document.querySelector('[data-nav="protocol"].active'));
}

function groupLabel(group) {
  return Object.fromEntries(GROUPS)[group] || group;
}

function node(path) {
  return ui.graph?.nodes?.find((item) => item.path === path) || null;
}

function selectDefault() {
  if (ui.selected && node(ui.selected)) return;
  ui.selected = node('.agents/workflows/intake.md')?.path || ui.graph?.nodes?.[0]?.path || null;
}

function relationChips(nodes) {
  if (!nodes.length) return '<span class="protocol-empty-rel">暂无当前文档引用</span>';
  return `<div class="protocol-chips">${nodes.map((item) => `<button type="button" class="protocol-chip" data-protocol-v3-node="${escapeHtml(item.path)}">${escapeHtml(groupLabel(item.group))} · ${escapeHtml(item.title)}</button>`).join('')}</div>`;
}

function inspector() {
  const selected = node(ui.selected) || ui.graph?.nodes?.[0];
  if (!selected) return '<aside class="card protocol-inspector"><div class="empty"><p>暂无协议文档。</p></div></aside>';
  const relations = relationsFor(ui.graph, selected.path);
  return `<aside class="card protocol-inspector">
    <div class="protocol-inspector-head"><div><div class="eyebrow">${escapeHtml(groupLabel(selected.group))}</div><h2>${escapeHtml(selected.title)}</h2><div class="protocol-path">${escapeHtml(selected.path)}</div></div><button type="button" class="secondary-button" data-protocol-v3-open-doc>查看原文</button></div>
    <div class="protocol-relations"><div class="protocol-relation-group"><h3>它引用</h3>${relationChips(relations.outbound)}</div><div class="protocol-relation-group"><h3>被这些文档引用</h3>${relationChips(relations.inbound)}</div></div>
    <div id="protocolV3Document" class="protocol-document document-view" hidden></div>
  </aside>`;
}

function flowNode(item) {
  return `<button type="button" class="protocol-flow-node ${ui.selected === item.path ? 'active' : ''}" data-protocol-v3-node="${escapeHtml(item.path)}"><span>${escapeHtml(item.title)}</span><small>${escapeHtml(item.path.replace('.agents/workflows/', ''))}</small></button>`;
}

function single(nodes) {
  return nodes.map(flowNode).join('') || '<span class="muted">当前正式 Workflow 中未找到该节点。</span>';
}

function flowLane(nodes) {
  return `<div class="protocol-lane">${nodes.map((item, index) => `${index ? '<span class="protocol-flow-arrow">→</span>' : ''}${flowNode(item)}`).join('')}</div>`;
}

function metrics() {
  return `<div class="protocol-metrics">${GROUPS.map(([group, label]) => `<div class="protocol-metric"><span class="muted">${label}</span><strong>${ui.graph?.counts?.[group] ?? 0}</strong></div>`).join('')}</div>`;
}

function flowView() {
  const lanes = buildWorkflowLanes(ui.graph);
  return `${metrics()}<div class="protocol-layout"><div class="card protocol-flow-card">
    <div class="eyebrow">Repository Onboarding</div><h2>项目接入是独立基础流程</h2><p class="muted">不创建 Work Item，也不进入开发和发布链。</p><div class="protocol-onboarding">${single(lanes.onboarding)}</div>
    <hr class="protocol-separator"><div class="eyebrow">Implementation Flow</div><h2>实施任务按类型分流，再汇入 Implementation Delivery</h2>
    <div class="protocol-branch-flow"><div class="protocol-branch-entry">${single(lanes.intake)}</div><div class="protocol-flow-arrow vertical">↓</div><div class="protocol-branches">
      <div class="protocol-branch-card"><span class="eyebrow">Requirement</span>${single(lanes.requirement)}</div>
      <div class="protocol-branch-card"><span class="eyebrow">Bug / Incident / Tech Debt / Maintenance</span><div class="protocol-secondary-grid compact">${lanes.workItems.map((item) => `<button type="button" class="protocol-mini-node ${ui.selected === item.path ? 'active' : ''}" data-protocol-v3-node="${escapeHtml(item.path)}"><strong>${escapeHtml(item.title)}</strong><span>${escapeHtml(item.path.replace('.agents/workflows/', ''))}</span></button>`).join('') || '<span class="muted">暂无类型 Workflow</span>'}</div><div class="protocol-flow-arrow vertical">↓</div>${single(lanes.planning)}</div>
    </div><div class="protocol-flow-arrow vertical">↓</div><div class="protocol-branch-entry">${single(lanes.implementation)}</div></div>
    ${flowLane(lanes.delivery)}
    ${lanes.support.length ? `<div class="eyebrow" style="margin-top:16px">支撑工作流</div><div class="protocol-secondary-grid">${lanes.support.map((item) => `<button type="button" class="protocol-mini-node ${ui.selected === item.path ? 'active' : ''}" data-protocol-v3-node="${escapeHtml(item.path)}"><strong>${escapeHtml(item.title)}</strong><span>${escapeHtml(item.path.replace('.agents/workflows/', ''))}</span></button>`).join('')}</div>` : ''}
  </div>${inspector()}</div>`;
}

function relationsView() {
  const nodes = nodesByGroup(ui.graph, ui.group);
  return `<div class="tabs protocol-group-tabs">${GROUPS.map(([group, label]) => `<button type="button" class="tab ${ui.group === group ? 'active' : ''}" data-protocol-v3-group="${group}">${label} <span class="muted">${ui.graph?.counts?.[group] ?? 0}</span></button>`).join('')}</div><div class="protocol-layout"><div class="protocol-node-grid">${nodes.map((item) => {
    const rel = relationsFor(ui.graph, item.path);
    return `<button type="button" class="protocol-node-card ${ui.selected === item.path ? 'active' : ''}" data-protocol-v3-node="${escapeHtml(item.path)}"><div class="protocol-node-title">${escapeHtml(item.title)}</div><div class="protocol-node-meta">${escapeHtml(item.path)}</div><div class="protocol-node-counts"><span>引用 ${rel.outbound.length}</span><span>被引用 ${rel.inbound.length}</span></div></button>`;
  }).join('') || '<div class="empty"><p>暂无文档。</p></div>'}</div>${inspector()}</div>`;
}

function documentsView() {
  const labels = [['workflows', '工作流'], ['policies', '规范'], ['roles', '角色'], ['skills', '技能'], ['templates', '模板']];
  const items = ui.catalog?.protocol?.[ui.group] || [];
  return `<div class="tabs">${labels.map(([group, label]) => `<button type="button" class="tab ${ui.group === group ? 'active' : ''}" data-protocol-v3-group="${group}">${label}</button>`).join('')}</div><div class="split"><div class="document-list">${items.map((item) => `<button class="document-button" type="button" data-protocol-v3-doc="${escapeHtml(item.path)}">${escapeHtml(item.path.replace(`.agents/${ui.group}/`, ''))}</button>`).join('') || '<div class="empty"><p>暂无文档</p></div>'}</div><div class="card document-view" id="protocolV3CatalogDocument"><div class="empty"><h2>选择一个文档</h2><p>Source of Truth 仍然是仓库中的 .agents 文件。</p></div></div></div>`;
}

async function loadDocument(path, selector) {
  const target = document.querySelector(selector);
  if (!target) return;
  try {
    const doc = await getJson(`/api/document?path=${encodeURIComponent(path)}`);
    target.hidden = false;
    target.innerHTML = `<div class="eyebrow">${escapeHtml(path)}</div><div class="markdown">${markdown(doc.content)}</div>`;
  } catch (error) {
    target.hidden = false;
    target.innerHTML = `<div class="empty"><p>${escapeHtml(error.message)}</p></div>`;
  }
}

function bind() {
  document.querySelectorAll('[data-protocol-v3-mode]').forEach((button) => button.addEventListener('click', () => { ui.mode = button.dataset.protocolV3Mode; render(); }));
  document.querySelectorAll('[data-protocol-v3-group]').forEach((button) => button.addEventListener('click', () => { ui.group = button.dataset.protocolV3Group; const first = nodesByGroup(ui.graph, ui.group)[0]; if (ui.mode === 'relations' && first) ui.selected = first.path; render(); }));
  document.querySelectorAll('[data-protocol-v3-node]').forEach((button) => button.addEventListener('click', () => { ui.selected = button.dataset.protocolV3Node; render(); }));
  document.querySelector('[data-protocol-v3-open-doc]')?.addEventListener('click', () => ui.selected && loadDocument(ui.selected, '#protocolV3Document'));
  document.querySelectorAll('[data-protocol-v3-doc]').forEach((button) => button.addEventListener('click', () => loadDocument(button.dataset.protocolV3Doc, '#protocolV3CatalogDocument')));
}

function render() {
  if (!active() || !ui.graph) return;
  observer?.disconnect();
  ui.rendering = true;
  content.dataset.protocolV3 = '1';
  eyebrow.textContent = '.agents/';
  title.textContent = '流程与规范';
  subtitle.textContent = '从现有 .agents/ 实时读取 Workflow、Policy、Role、Skill、Template，并展示流程与引用关系。';
  const body = ui.mode === 'flow' ? flowView() : ui.mode === 'relations' ? relationsView() : documentsView();
  content.innerHTML = `<div class="tabs protocol-mode-tabs">${MODES.map(([key, label]) => `<button type="button" class="tab ${ui.mode === key ? 'active' : ''}" data-protocol-v3-mode="${key}">${label}</button>`).join('')}</div>${body}`;
  bind();
  ui.rendering = false;
  observer?.observe(content, { childList: true, subtree: true });
}

async function activate() {
  if (!active()) return;
  try {
    if (!ui.graph || !ui.catalog) [ui.graph, ui.catalog] = await Promise.all([getJson('/api/protocol'), getJson('/api/catalog')]);
    selectDefault();
    render();
  } catch (error) {
    console.error('Protocol visualization failed', error);
  }
}

observer = new MutationObserver(() => {
  if (ui.rendering || !active()) return;
  queueMicrotask(() => activate());
});
observer.observe(content, { childList: true, subtree: true });

document.addEventListener('click', (event) => {
  if (event.target.closest?.('[data-nav="protocol"]')) queueMicrotask(() => activate());
});

if (active()) queueMicrotask(() => activate());
