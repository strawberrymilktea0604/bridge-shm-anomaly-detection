import { useCallback, useEffect, useState } from 'react';
import { TopNav } from './components/TopNav';
import { BridgeLiveView } from './components/BridgeLiveView';
import { Wtg3ReplayView } from './components/Wtg3ReplayView';
import { AlertsDetailView } from './components/AlertsDetailView';
import { ModelConfigView } from './components/ModelConfigView';
import { SystemParityView } from './components/SystemParityView';
import { DEFAULT_MODEL_CONFIG, INITIAL_INCIDENTS } from './data/shmData';
import type {
  IncidentRecord,
  ModelConfig,
  TabId,
  TransportMode,
} from './types/shm';

const CONFIG_STORAGE_KEY = 'shm_dashboard_model_config_v1';
const TRANSPORT_STORAGE_KEY = 'shm_dashboard_transport_v1';

function loadStoredConfig(): ModelConfig {
  try {
    const raw = window.localStorage.getItem(CONFIG_STORAGE_KEY);
    if (!raw) return DEFAULT_MODEL_CONFIG;
    const parsed = JSON.parse(raw) as Partial<ModelConfig>;
    return { ...DEFAULT_MODEL_CONFIG, ...parsed };
  } catch {
    return DEFAULT_MODEL_CONFIG;
  }
}

function loadStoredTransport(): TransportMode {
  try {
    const raw = window.localStorage.getItem(TRANSPORT_STORAGE_KEY);
    return raw === 'mqtt' ? 'mqtt' : 'local';
  } catch {
    return 'local';
  }
}

export default function App() {
  const [activeTab, setActiveTab] = useState<TabId>('bridge');
  const [config, setConfig] = useState<ModelConfig>(loadStoredConfig);
  const [transport, setTransport] =
    useState<TransportMode>(loadStoredTransport);
  const [incidents, setIncidents] =
    useState<IncidentRecord[]>(INITIAL_INCIDENTS);

  useEffect(() => {
    try {
      window.localStorage.setItem(CONFIG_STORAGE_KEY, JSON.stringify(config));
    } catch {
      // Ignore storage quota errors
    }
  }, [config]);

  useEffect(() => {
    try {
      window.localStorage.setItem(TRANSPORT_STORAGE_KEY, transport);
    } catch {
      // Ignore storage quota errors
    }
  }, [transport]);

  const handleRecordIncident = useCallback((incident: IncidentRecord) => {
    setIncidents((prev) => {
      if (prev.some((item) => item.id === incident.id)) return prev;
      return [incident, ...prev].slice(0, 50);
    });
  }, []);

  return (
    <div className="bg-surface-canvas text-ink-primary font-body min-h-screen flex flex-col">
      <TopNav
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        wsConnected={true}
      />

      <main className="flex-1 flex flex-col">
        <div
          role="tabpanel"
          className={activeTab === 'bridge' ? 'flex-1 flex flex-col' : 'hidden'}
        >
          <BridgeLiveView
            isActive={activeTab === 'bridge'}
            config={config}
            onOpenAlerts={() => setActiveTab('alerts')}
            onRecordIncident={handleRecordIncident}
          />
        </div>

        <div
          role="tabpanel"
          className={activeTab === 'wtg3' ? 'flex-1 flex flex-col' : 'hidden'}
        >
          <Wtg3ReplayView
            isActive={activeTab === 'wtg3'}
            config={config}
          />
        </div>

        {activeTab === 'alerts' && (
          <div role="tabpanel" className="flex-1 flex flex-col">
            <AlertsDetailView
              incidents={incidents}
              config={config}
              onOpenConfig={() => setActiveTab('config')}
            />
          </div>
        )}

        {activeTab === 'config' && (
          <div role="tabpanel" className="flex-1 flex flex-col">
            <ModelConfigView
              config={config}
              onSaveConfig={setConfig}
              onOpenParity={() => setActiveTab('parity')}
            />
          </div>
        )}

        {activeTab === 'parity' && (
          <div role="tabpanel" className="flex-1 flex flex-col">
            <SystemParityView
              transport={transport}
              onChangeTransport={setTransport}
            />
          </div>
        )}
      </main>
    </div>
  );
}
