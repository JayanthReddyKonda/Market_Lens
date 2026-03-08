# MarketLens Frontend

Interactive real-time dashboard for the MarketLens causal engine.

## Tech Stack

- **React 18** with Vite
- **Tailwind CSS** for styling
- **D3.js** for candlestick charts
- **Lucide React** for icons
- **WebSocket** for real-time alerts

## Quick Start

```bash
# Install dependencies
npm install

# Start development server
npm run dev
```

The app will be available at <http://localhost:5173>

## Features

### 📈 Candlestick Chart

- High-performance D3.js rendering
- Event markers for detected anomalies
- Interactive tooltips with Gemini narratives
- Crosshair for precise price reading

### 🔔 Real-Time Alerts

- WebSocket connection to `/ws/alerts`
- Toast notifications for price shocks
- Auto-reconnection with backoff

### 📊 Event Log Sidebar

- Live stream of anomaly events
- Z-score badges with severity colors
- Detailed view with extracted entities

### 🎨 Dark Theme

- Institutional trading terminal aesthetic
- Consistent color palette
- Smooth animations

## Project Structure

```text
frontend/
├── public/
│   └── vite.svg
├── src/
│   ├── components/
│   │   ├── Dashboard.jsx      # Main layout
│   │   ├── CandleChart.jsx    # D3.js chart
│   │   ├── EventLog.jsx       # Sidebar
│   │   ├── TickerSelector.jsx # Dropdown
│   │   └── Toast.jsx          # Notifications
│   ├── hooks/
│   │   ├── useWebSocket.js    # WS connection
│   │   └── useMarketData.js   # API hooks
│   ├── utils/
│   │   └── api.js             # HTTP client
│   ├── App.jsx
│   ├── main.jsx
│   └── index.css
├── package.json
├── vite.config.js
├── tailwind.config.js
└── postcss.config.js
```

## Environment

The frontend proxies API requests to the backend:

- REST API: `http://localhost:8000/api/*`
- WebSocket: `ws://localhost:8000/ws/alerts`

Configure in `vite.config.js` if backend is on different port.

## Build

```bash
npm run build
```

Output will be in `dist/` folder.
