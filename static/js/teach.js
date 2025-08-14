
let sessionId = null;
let seen = 0;
const chat = document.getElementById('chat');
const input = document.getElementById('input');
const sendBtn = document.getElementById('sendBtn');
const scoreEl = document.getElementById('score');

function addMsg(text, who='ai'){
  const div = document.createElement('div');
  div.className = `msg ${who}`;
  div.textContent = text;
  chat.appendChild(div);
  chat.scrollTop = chat.scrollHeight;
}

function currentTopic(){
  const sel = document.getElementById('topicSelect');
  const custom = document.getElementById('customTopic').value.trim();
  return custom || sel.value;
}

document.getElementById('startBtn').addEventListener('click', async ()=>{
  const topic = currentTopic();
  const res = await fetch('/api/start', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({topic})});
  const data = await res.json();
  if(data.error){ addMsg('Please log in first.', 'ai'); return; }
  sessionId = data.session_id;
  addMsg(`Topic set to "${data.topic}". Begin by explaining it in a paragraph.`, 'ai');
  loadGraph();
});

sendBtn.addEventListener('click', async ()=>{
  const text = input.value.trim();
  if(!text) return;
  addMsg(text, 'user');
  input.value = '';

  await fetch('/api/extract', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({text, topic: currentTopic()})});
  loadGraph();

  const qRes = await fetch('/api/next-question', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({topic: currentTopic(), seen})});
  const qData = await qRes.json();
  addMsg(qData.question, 'ai');
  seen++;

  const aRes = await fetch('/api/answer', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({session_id: sessionId, answer: text})});
  const aData = await aRes.json();
  if(aData.new_score !== undefined){
    scoreEl.textContent = aData.new_score;
    addMsg(`Feedback: ${aData.feedback}`, 'ai');
  }
});

async function loadGraph(){
  const res = await fetch(`/api/graph?topic=${encodeURIComponent(currentTopic())}`);
  const data = await res.json();
  renderGraph(data);
}

function renderGraph(data){
  const el = document.getElementById('graph');
  el.innerHTML = '';
  const rect = el.getBoundingClientRect();
  const w = rect.width - 10, h = rect.height - 10;
  const svg = d3.select(el).append('svg').attr('width', w).attr('height', h);

  const sim = d3.forceSimulation(data.nodes)
      .force('link', d3.forceLink(data.links).id(d=>d.id).distance(110))
      .force('charge', d3.forceManyBody().strength(-260))
      .force('center', d3.forceCenter(w/2, h/2));

  const link = svg.append('g').selectAll('line').data(data.links).enter().append('line').attr('stroke','#2d3a52');
  const node = svg.append('g').selectAll('circle').data(data.nodes).enter().append('circle').attr('r',10).attr('fill','#00FFC6')
    .call(d3.drag().on('start', (event,d)=>{ if(!event.active) sim.alphaTarget(0.3).restart(); d.fx=d.x; d.fy=d.y; })
                   .on('drag', (event,d)=>{ d.fx=event.x; d.fy=event.y; })
                   .on('end', (event,d)=>{ if(!event.active) sim.alphaTarget(0); d.fx=null; d.fy=null; }));

  const label = svg.append('g').selectAll('text').data(data.nodes).enter().append('text').text(d=>d.id).attr('dx',12).attr('dy',4).attr('font-size','12px').attr('fill','#cbd5e1');

  sim.on('tick', ()=>{
    link.attr('x1', d=>d.source.x).attr('y1', d=>d.source.y).attr('x2', d=>d.target.x).attr('y2', d=>d.target.y);
    node.attr('cx', d=>d.x).attr('cy', d=>d.y);
    label.attr('x', d=>d.x).attr('y', d=>d.y);
  });
}
