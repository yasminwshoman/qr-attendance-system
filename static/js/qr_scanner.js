'use strict';
(() => {
  const start = document.getElementById('start-camera');
  const stop = document.getElementById('stop-camera');
  const output = document.getElementById('scan-result');
  const help = document.getElementById('camera-help');
  let scanner, busy = false, decoding = false;
  function show(message, success) {
    output.className = `alert alert-${success ? 'success' : 'danger'} mt-3`;
    output.textContent = message;
  }
  async function stopCamera() {
    if (scanner?.isScanning) await scanner.stop();
    start.disabled = false; stop.hidden = true;
  }
  async function submit(token) {
    if (busy) return;
    busy = true;
    try {
      const response = await fetch('/student/scan', {method:'POST', headers:{'Content-Type':'application/json', 'X-CSRF-Token':document.querySelector('meta[name="csrf-token"]').content}, body:JSON.stringify({token})});
      if (!response.headers.get('content-type')?.includes('application/json')) throw new Error('Your session has changed. Reload this page and sign in again.');
      const result = await response.json(); show(result.message,result.ok);
    } catch (error) { show(error.message,false); }
    finally { busy = false; }
  }
  start.addEventListener('click', async () => {
    if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) { show('Camera access needs localhost or HTTPS. Use the token field or open a secure URL.',false); return; }
    start.disabled = true;
    try {
      scanner = scanner || new Html5Qrcode('reader', {formatsToSupport:[Html5QrcodeSupportedFormats.QR_CODE]});
      await scanner.start({facingMode:'environment'},{fps:10,qrbox:{width:240,height:240}}, async text => {
        if (busy || decoding) return;
        decoding = true;
        try {
          await stopCamera();
          document.getElementById('token').value = text;
          await submit(text);
        } catch { show('Camera error. Use the token field or reload the page.',false); }
        finally { decoding = false; }
      }, () => {});
      stop.hidden = false; help.textContent = 'Point your camera at the classroom QR code.';
    } catch { start.disabled = false; show('Could not open the camera. Check permission and device availability, or paste the token.',false); }
  });
  stop.addEventListener('click', () => stopCamera().catch(() => show('Camera could not stop. Reload this page.',false)));
  document.getElementById('token-form').addEventListener('submit', event => { event.preventDefault(); submit(document.getElementById('token').value.trim()); });
  window.addEventListener('pagehide', () => { if (scanner?.isScanning) scanner.stop().catch(() => {}); });
})();
