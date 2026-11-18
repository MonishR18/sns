import { useState } from 'react';
import ViralityScore from '../panels/ViralityScore';
import NetworkStats from '../panels/NetworkStats';
import AgeGroupChart from '../charts/AgeGroupChart';
import GeminiInsights from '../panels/GeminiInsights';
import NodeInspector from '../panels/NodeInspector';
import DegreeDistribution from '../charts/DegreeDistribution';
import PropagationTimeline from '../charts/PropagationTimeline';

const TABS = [
  { id: 'results', label: 'Results' },
  { id: 'demographics', label: 'Demographics' },
  { id: 'insights', label: 'Insights' },
  { id: 'node', label: 'Node Info' },
];

export const RightPanel = () => {
  const [activeTab, setActiveTab] = useState('results');

  return (
    <aside
      className="flex flex-col h-full overflow-hidden"
      style={{
        width: 360,
        minWidth: 320,
        background: '#111827',
        borderLeft: '1px solid #374151',
      }}
    >
      {/* Tab bar */}
      <div
        className="flex border-b shrink-0"
        style={{ borderColor: '#374151' }}
      >
        {TABS.map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className="flex-1 py-2.5 text-xs font-medium transition-all"
            style={
              activeTab === tab.id
                ? {
                    color: '#6366f1',
                    borderBottom: '2px solid #6366f1',
                    background: '#6366f108',
                  }
                : {
                    color: '#6b7280',
                    borderBottom: '2px solid transparent',
                  }
            }
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto p-3">
        {activeTab === 'results' && (
          <div className="space-y-4">
            <ViralityScore />
            <div
              style={{ height: 1, background: '#374151' }}
              className="my-3"
            />
            <NetworkStats />
            <div
              style={{ height: 1, background: '#374151' }}
              className="my-3"
            />
            <PropagationTimeline />
            <div
              style={{ height: 1, background: '#374151' }}
              className="my-3"
            />
            <DegreeDistribution />
          </div>
        )}

        {activeTab === 'demographics' && (
          <div>
            <AgeGroupChart />
          </div>
        )}

        {activeTab === 'insights' && (
          <div className="h-full" style={{ minHeight: 400 }}>
            <GeminiInsights />
          </div>
        )}

        {activeTab === 'node' && (
          <div>
            <NodeInspector />
          </div>
        )}
      </div>
    </aside>
  );
};

export default RightPanel;
