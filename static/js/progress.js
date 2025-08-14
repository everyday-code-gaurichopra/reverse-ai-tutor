
(async function(){
  const res = await fetch('/api/progress');
  const data = await res.json();

  const ctx = document.getElementById('scoreChart').getContext('2d');
  const labels = data.map(d => new Date(d.created_at).toLocaleString());
  const scores = data.map(d => d.score);
  new Chart(ctx, {
    type: 'line',
    data: { labels, datasets: [{ label: 'Score', data: scores }] },
    options: { responsive: true, scales: { y: { beginAtZero: true } } }
  });

  const list = document.getElementById('sessionList');
  data.forEach(d => {
    const item = document.createElement('div');
    item.className = 'session-item';
    item.innerHTML = `<span>${d.topic}</span><span>${new Date(d.created_at).toLocaleString()}</span><strong>${d.score}</strong>`;
    list.appendChild(item);
  });
})();
