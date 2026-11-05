'use strict';
(() => {
  const root = document.getElementById('session-app');
  if (!root) return;
  const el = id => document.getElementById(id);
  let state, fetchedAt = 0, fetching = false, nextPoll = 0;
  const format = seconds => `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;
  function hideQR(message) {
    el('qr-image').hidden = true;
    el('qr-image').removeAttribute('src');
    el('qr-placeholder').hidden = false;
    el('qr-placeholder').textContent = message;
    el('current-token').value = '';
  }
  async function poll() {
    if (fetching || document.hidden) return;
    fetching = true;
    try {
      const response = await fetch(root.dataset.url, {cache: 'no-store'});
      if (!response.ok || !response.headers.get('content-type')?.includes('application/json')) throw new Error('Sign in again or reload the page.');
      state = await response.json(); fetchedAt = performance.now(); nextPoll = fetchedAt + 3000;
      el('present-count').textContent = state.present;
      el('enrolled-count').textContent = state.total;
      el('attendance-percent').textContent = state.percentage === null ? 'No eligible students' : `${state.percentage}% of eligible students present`;
      el('session-status').textContent = state.open ? '● Check-in open' : 'Session closed';
      el('session-status').className = `status ${state.open ? 'active' : 'closed'}`;
      el('close-button').disabled = !state.open;
      const rows = state.students.map(student => {
        const row = document.createElement('tr');
        for (const value of [student.full_name, student.student_number, 'Present']) {
          const cell = document.createElement('td'); cell.textContent = value; row.append(cell);
        }
        return row;
      });
      if (!rows.length) { const row = document.createElement('tr'); const cell = document.createElement('td'); cell.colSpan = 3; cell.textContent = 'Waiting for check-ins.'; row.append(cell); rows.push(row); }
      el('present-list').replaceChildren(...rows);
      if (state.open) {
        el('qr-image').src = state.qr_data; el('qr-image').hidden = false; el('qr-placeholder').hidden = true;
        el('current-token').value = state.token;
      } else hideQR('Check-in has closed.');
      el('poll-message').textContent = 'Live · updates every 3 seconds';
    } catch (error) {
      hideQR('Connection lost. Reconnecting…');
      el('poll-message').textContent = error.message;
      nextPoll = performance.now() + 3000;
    } finally { fetching = false; }
  }
  function tick() {
    const current = performance.now();
    if (state) {
      const serverNow = state.server_now + (current - fetchedAt) / 1000;
      const remaining = state.open ? Math.max(0, Math.ceil(state.deadline - serverNow)) : 0;
      el('session-countdown').textContent = format(remaining);
      const qrLeft = state.open ? Math.max(0, Math.ceil(state.qr_expires - serverNow)) : 0;
      el('qr-countdown').textContent = `${qrLeft}s`;
      if (state.open && serverNow >= state.qr_expires) { hideQR(remaining ? 'Refreshing QR code…' : 'Check-in has closed.'); if (current >= nextPoll || nextPoll > current + 250) nextPoll = current; }
    }
    if (current >= nextPoll) poll();
  }
  el('copy-token').addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(el('current-token').value); el('copy-token').textContent = 'Copied'; }
    catch { el('current-token').select(); }
  });
  document.addEventListener('visibilitychange', () => { if (!document.hidden) { hideQR('Refreshing QR code…'); poll(); } });
  poll(); setInterval(tick, 200);
})();
