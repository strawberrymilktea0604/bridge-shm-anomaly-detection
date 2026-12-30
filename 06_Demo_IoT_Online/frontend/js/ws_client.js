/**
 * Quan ly ket noi WebSocket tu dong reconnect & goi POST /api/control.
 */
export class ShmWsClient {
  constructor(path, onMessage, onStatusChange) {
    this.path = path;
    this.onMessage = onMessage;
    this.onStatusChange = onStatusChange;
    this.ws = null;
    this._closedByUser = false;
    this._reconnectTimer = null;
  }

  connect() {
    this._closedByUser = false;
    const proto = window.location.protocol === 'https:' ? 'wss' : 'ws';
    const url = `${proto}://${window.location.host}${this.path}`;
    try {
      this.ws = new WebSocket(url);
    } catch {
      this._scheduleReconnect();
      return;
    }

    this.ws.onopen = () => {
      this.onStatusChange?.(true);
    };

    this.ws.onmessage = (evt) => {
      try {
        const msg = JSON.parse(evt.data);
        this.onMessage?.(msg);
      } catch {
        // Ignore malformed packet
      }
    };

    this.ws.onclose = () => {
      this.onStatusChange?.(false);
      if (!this._closedByUser) this._scheduleReconnect();
    };

    this.ws.onerror = () => {
      this.ws?.close();
    };
  }

  _scheduleReconnect() {
    clearTimeout(this._reconnectTimer);
    this._reconnectTimer = setTimeout(() => this.connect(), 1000);
  }

  close() {
    this._closedByUser = true;
    clearTimeout(this._reconnectTimer);
    this.ws?.close();
  }
}

export async function postControl(payload) {
  const res = await fetch('/api/control', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API ${res.status}: ${text}`);
  }
  return res.json();
}

export async function fetchHealth() {
  const res = await fetch('/api/health');
  if (!res.ok) throw new Error(`Health ${res.status}`);
  return res.json();
}
