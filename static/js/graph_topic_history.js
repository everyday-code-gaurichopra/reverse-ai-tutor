// graph_topic_history.js
async function loadTopics() {
  const res = await fetch('/api/topics');
  const data = await res.json();
  const sel = document.getElementById('topicSelect');
  sel.innerHTML = '';
  if (!data.topics || data.topics.length === 0) {
    const opt = document.createElement('option');
    opt.value = '';
    opt.textContent = '-- No topics yet --';
    sel.appendChild(opt);
    return;
  }
  const placeholder = document.createElement('option');
  placeholder.value = '';
  placeholder.textContent = '-- Select a Topic --';
  sel.appendChild(placeholder);
  data.topics.forEach(t => {
    const opt = document.createElement('option');
    opt.value = t;
    opt.textContent = t;
    sel.appendChild(opt);
  });
}

document.getElementById('kgLoad').addEventListener('click', async ()=>{
  const topic = document.getElementById('topicSelect').value;
  if(!topic){ alert('Please select a topic from the dropdown.'); return; }
  document.getElementById('allHistory').style.display = 'none';
  document.getElementById('kgContainer').style.display = 'grid';
  const res = await fetch(`/api/graph?topic=${encodeURIComponent(topic)}`);
  const data = await res.json();
  renderGraph(data);
});

document.getElementById('viewHistoryBtn').addEventListener('click', async ()=>{
  document.getElementById('kgContainer').style.display = 'none';
  document.getElementById('allHistory').style.display = 'block';
  const res = await fetch('/api/history/all');
  const data = await res.json();
  const list = document.getElementById('historyList');
  list.innerHTML = '';
  if(!data.history || data.history.length===0){
    list.textContent = 'No history yet.';
    return;
  }
  data.history.forEach(h => {
    const el = document.createElement('div');
    el.className = 'session-item';
    el.style.display = 'block';
    el.style.marginBottom = '8px';
    el.innerHTML = `<div style="display:flex;justify-content:space-between;"><strong>${h.topic}</strong><span>${new Date(h.created_at).toLocaleString()}</span></div>
                    <div style="color:var(--muted);margin-top:6px;">Score: ${h.score} | Concepts: ${h.concepts.join(', ') || '—'}</div>`;
    list.appendChild(el);
  });
});

// reuse previous renderGraph implementation (basic d3)
function renderGraph(data){
  const el = document.getElementById('kgGraph');
  el.innerHTML = '';
  const rect = el.getBoundingClientRect();
  const w = rect.width || el.clientWidth || 800;
  const h = rect.height || el.clientHeight || 500;
  const svg = d3.select(el).append('svg').attr('width', w).attr('height', h);

  const sim = d3.forceSimulation(data.nodes)
      .force('link', d3.forceLink(data.links).id(d=>d.id).distance(120))
      .force('charge', d3.forceManyBody().strength(-280))
      .force('center', d3.forceCenter(w/2, h/2));

  const link = svg.append('g').selectAll('line').data(data.links).enter().append('line').attr('stroke','#324058');
  const node = svg.append('g').selectAll('circle').data(data.nodes).enter().append('circle').attr('r',10).attr('fill','#22d3ee')
      .on('click', (event,d)=> showDetails(d));

  const label = svg.append('g').selectAll('text').data(data.nodes).enter().append('text').text(d=>d.id).attr('dx',12).attr('dy',4).attr('font-size','12px').attr('fill','#cbd5e1');

  sim.on('tick', ()=>{
    link.attr('x1', d=>d.source.x).attr('y1', d=>d.source.y).attr('x2', d=>d.target.x).attr('y2', d=>d.target.y);
    node.attr('cx', d=>d.x).attr('cy', d=>d.y);
    label.attr('x', d=>d.x).attr('y', d=>d.y);
  });
}

function showDetails(node){
  const details = document.getElementById('kgDetails');
  details.innerHTML = `<strong>${node.id}</strong><div style="color:var(--muted);margin-top:8px;">Group: ${node.group}</div>`;
}

// initialize topics on load
window.addEventListener('load', ()=>{
  loadTopics();
});