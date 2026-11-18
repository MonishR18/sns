import { useState } from 'react';
import useSimulationStore from '../../store/simulationStore';
import Spinner from '../ui/Spinner';
import Badge from '../ui/Badge';
import { Sparkles, RefreshCw } from 'lucide-react';

const TABS = ['Summary', 'Propagation', 'Demographics', 'Communities', 'SNA Concepts'];

const SkeletonLine = ({ width = 'w-full' }) => (
  <div
    className={`h-3 rounded ${width} animate-pulse mb-2`}
    style={{ background: '#1f2937' }}
  />
);

const InsightSection = ({ content }) => {
  if (!content) return <p className="text-sm" style={{ color: '#6b7280' }}>No data available.</p>;

  // Split on double newlines for paragraphs
  const paragraphs = content.split(/\n\n+/);

  return (
    <div className="space-y-3">
      {paragraphs.map((para, i) => (
        <p key={i} className="text-sm leading-relaxed" style={{ color: '#d1d5db' }}>
          {para.trim()}
        </p>
      ))}
    </div>
  );
};

export const GeminiInsights = () => {
  const [activeTab, setActiveTab] = useState('Summary');
  const insights = useSimulationStore((s) => s.insights);
  const simulationResult = useSimulationStore((s) => s.simulationResult);
  const loadInsights = useSimulationStore((s) => s.loadInsights);
  const [loading, setLoading] = useState(false);

  const handleGenerate = async () => {
    setLoading(true);
    await loadInsights();
    setLoading(false);
  };

  const tabKey = activeTab.toLowerCase().replace(/\s+/g, '_');
  const sectionContent = insights?.sections?.[tabKey] || insights?.[tabKey];

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <Sparkles size={14} style={{ color: '#6366f1' }} />
          <span className="text-xs font-medium" style={{ color: '#9ca3af' }}>AI INSIGHTS</span>
        </div>
        {insights && (
          <Badge variant={insights.source === 'gemini' ? 'primary' : 'neutral'}>
            {insights.source === 'gemini' ? 'Powered by Gemini' : 'Rule-based'}
          </Badge>
        )}
      </div>

      {/* Generate button */}
      {!insights && simulationResult && (
        <button
          onClick={handleGenerate}
          disabled={loading}
          className="flex items-center justify-center gap-2 w-full py-2.5 rounded-lg text-sm font-medium transition-all mb-3"
          style={{
            background: loading ? '#374151' : '#6366f1',
            color: '#fff',
            border: 'none',
            cursor: loading ? 'not-allowed' : 'pointer',
          }}
        >
          {loading ? (
            <Spinner size="sm" />
          ) : (
            <Sparkles size={14} />
          )}
          {loading ? 'Generating...' : 'Generate Insights'}
        </button>
      )}

      {/* Loading skeleton */}
      {loading && (
        <div className="mt-2 space-y-2">
          <SkeletonLine />
          <SkeletonLine width="w-5/6" />
          <SkeletonLine width="w-4/6" />
          <SkeletonLine />
          <SkeletonLine width="w-3/4" />
        </div>
      )}

      {/* Insights content */}
      {insights && !loading && (
        <>
          {/* Tabs */}
          <div className="flex flex-wrap gap-1 mb-3">
            {TABS.map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className="px-2 py-1 rounded-md text-xs font-medium transition-all"
                style={
                  activeTab === tab
                    ? { background: '#6366f1', color: '#fff' }
                    : { background: '#1f2937', color: '#9ca3af', border: '1px solid #374151' }
                }
              >
                {tab}
              </button>
            ))}
          </div>

          {/* Section content */}
          <div
            className="rounded-lg p-3 flex-1 overflow-y-auto"
            style={{ background: '#1f2937', border: '1px solid #374151' }}
          >
            <InsightSection content={sectionContent} />
          </div>

          {/* Refresh */}
          <button
            onClick={handleGenerate}
            disabled={loading}
            className="flex items-center gap-1.5 mt-2 text-xs transition-colors"
            style={{ color: '#6b7280', background: 'none', border: 'none', cursor: 'pointer' }}
          >
            <RefreshCw size={11} />
            Regenerate
          </button>
        </>
      )}

      {/* No sim yet */}
      {!simulationResult && !loading && (
        <div className="flex flex-col items-center justify-center flex-1 text-center py-8">
          <Sparkles size={28} style={{ color: '#374151' }} />
          <p className="text-sm mt-2" style={{ color: '#6b7280' }}>
            Run a simulation first to generate AI insights
          </p>
        </div>
      )}
    </div>
  );
};

export default GeminiInsights;
