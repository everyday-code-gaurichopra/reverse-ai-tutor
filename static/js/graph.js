
document.getElementById('kgLoad').addEventListener('click', async ()=>{
  const topic = document.getElementById('kgTopic').value.trim() || 'General';
  const res = await fetch(`/api/graph?topic=${encodeURIComponent(topic)}`);
  const data = await res.json();
  renderKG(data);
});

function renderKG(data){
  const el = document.getElementById('kgGraph');
  el.innerHTML = '';
  const rect = el.getBoundingClientRect();
  const w = rect.width - 10, h = rect.height - 10;
  const svg = d3.select(el).append('svg').attr('width', w).attr('height', h);

  const sim = d3.forceSimulation(data.nodes)
      .force('link', d3.forceLink(data.links).id(d=>d.id).distance(120))
      .force('charge', d3.forceManyBody().strength(-280))
      .force('center', d3.forceCenter(w/2, h/2));

  const link = svg.append('g').selectAll('line').data(data.links).enter().append('line').attr('stroke','#324058');
  const node = svg.append('g').selectAll('circle').data(data.nodes).enter().append('circle').attr('r',10).attr('fill','#22d3ee');
  const label = svg.append('g').selectAll('text').data(data.nodes).enter().append('text').text(d=>d.id).attr('dx',12).attr('dy',4).attr('font-size','12px').attr('fill','#cbd5e1');

  sim.on('tick', ()=>{
    link.attr('x1', d=>d.source.x).attr('y1', d=>d.source.y).attr('x2', d=>d.target.x).attr('y2', d=>d.target.y);
    node.attr('cx', d=>d.x).attr('cy', d=>d.y);
    label.attr('x', d=>d.x).attr('y', d=>d.y);
  });
}
