async function loadData() {
  const res = await fetch('/api/space-weather');
  const data = await res.json();
  const lookback = data.lookback_hours || 48;
  document.getElementById('lookbackHours').textContent = lookback;

  // Alert badge
  const badge = document.getElementById('severity');
  const sev = (data.alert?.severity || 'Calm').toLowerCase();
  badge.textContent = data.alert?.severity || 'Calm';
  badge.classList.remove('calm','moderate','severe');
  badge.classList.add(sev);

  // Reasons
  const reasons = document.getElementById('reasons');
  reasons.innerHTML = '';
  (data.alert?.reasons || []).forEach(r => {
    const li = document.createElement('li');
    li.textContent = r;
    reasons.appendChild(li);
  });

  // Table
  const tbody = document.getElementById('eventsBody');
  tbody.innerHTML = '';
  (data.events || []).forEach(e => {
    const tr = document.createElement('tr');
    const cells = [
      e.timestamp || '',
      e.source || '',
      e.type || '',
      e.level || '',
      e.kp_index || '',
      e.summary || '',
      e.link ? `<a href="${e.link}" target="_blank" rel="noopener">Link</a>` : ''
    ];
    cells.forEach((c, i) => {
      const td = document.createElement('td');
      if (i === 6) { td.innerHTML = c; } else { td.textContent = c; }
      tr.appendChild(td);
    });
    tbody.appendChild(tr);
  });
}

window.addEventListener('DOMContentLoaded', () => {
  loadData().catch(console.error);
  document.getElementById('refreshBtn').addEventListener('click', () => {
    loadData().catch(console.error);
  });
});
