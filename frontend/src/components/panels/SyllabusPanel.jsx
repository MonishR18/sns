import SYLLABUS_UNITS from '../../data/syllabusMap';
import Badge from '../ui/Badge';
import { BookOpen, ChevronDown, ChevronRight, CheckCircle2, Cpu, ExternalLink, Zap } from 'lucide-react';
import { useState } from 'react';
import useSimulationStore from '../../store/simulationStore';

const ConceptCard = ({ concept, currentRun }) => {
  const liveDisplay = concept.formatValue ? concept.formatValue(null, currentRun) : null;

  return (
    <div
      className="rounded-lg p-3 mb-2.5 transition-all"
      style={{ background: '#0a0e17', border: '1px solid #374151' }}
    >
      <div className="flex items-start justify-between gap-2 mb-1.5">
        <p className="text-sm font-semibold" style={{ color: '#f9fafb' }}>
          {concept.name}
        </p>
        <span
          className="text-[10px] font-medium px-2 py-0.5 rounded-full uppercase tracking-wider shrink-0"
          style={{
            background: concept.status === 'Implemented' ? 'rgba(16, 185, 129, 0.15)' : 'rgba(139, 92, 246, 0.15)',
            color: concept.status === 'Implemented' ? '#34d399' : '#a78bfa',
            border: `1px solid ${concept.status === 'Implemented' ? 'rgba(16, 185, 129, 0.3)' : 'rgba(139, 92, 246, 0.3)'}`,
          }}
        >
          {concept.status}
        </span>
      </div>

      <p className="text-xs leading-relaxed mb-2.5" style={{ color: '#9ca3af' }}>
        {concept.explanation}
      </p>

      {/* Symbol reference */}
      <div className="flex items-center gap-1.5 mb-2 text-[11px] font-mono" style={{ color: '#60a5fa' }}>
        <Cpu size={12} className="shrink-0" />
        <span className="truncate" title={concept.implemented_in}>
          {concept.implemented_in}
        </span>
      </div>

      {/* Why Used in ViralScope */}
      <div
        className="rounded px-2.5 py-1.5 mb-2"
        style={{ background: '#111827', borderLeft: '3px solid #6366f1' }}
      >
        <span className="text-xs" style={{ color: '#c7d2fe' }}>
          <strong className="text-indigo-400">Why Used: </strong>
          {concept.why_used}
        </span>
      </div>

      {/* Live Value Indicator */}
      {liveDisplay && (
        <div
          className="rounded px-2.5 py-1.5 flex items-center gap-1.5"
          style={{ background: 'rgba(16, 185, 129, 0.08)', border: '1px solid rgba(16, 185, 129, 0.25)' }}
        >
          <Zap size={12} style={{ color: '#34d399' }} className="shrink-0" />
          <span className="text-xs font-mono font-medium" style={{ color: '#6ee7b7' }}>
            Live: {liveDisplay}
          </span>
        </div>
      )}
    </div>
  );
};

const UnitAccordion = ({ unit, index, currentRun }) => {
  const [open, setOpen] = useState(index === 0);

  return (
    <div
      className="rounded-xl mb-3 overflow-hidden transition-all"
      style={{ border: `1px solid ${unit.color}30`, background: '#111827' }}
    >
      <button
        onClick={() => setOpen((o) => !o)}
        className="w-full flex items-center justify-between p-3 text-left transition-colors hover:opacity-90 cursor-pointer"
        style={{ background: `${unit.color}10` }}
      >
        <div className="flex items-center gap-2.5">
          <span
            className="text-xs font-bold px-2 py-0.5 rounded-full"
            style={{ background: unit.color, color: '#fff' }}
          >
            U{unit.unit}
          </span>
          <span className="text-sm font-semibold" style={{ color: '#f9fafb' }}>
            {unit.title}
          </span>
        </div>
        {open ? (
          <ChevronDown size={16} style={{ color: '#9ca3af' }} />
        ) : (
          <ChevronRight size={16} style={{ color: '#9ca3af' }} />
        )}
      </button>

      {open && (
        <div className="p-3">
          {unit.concepts.map((concept) => (
            <ConceptCard key={concept.id || concept.name} concept={concept} currentRun={currentRun} />
          ))}
        </div>
      )}
    </div>
  );
};

export const SyllabusPanel = () => {
  const currentRun = useSimulationStore((s) => s.currentRun);
  const extensions = currentRun?.extensions;

  return (
    <div className="h-full overflow-y-auto pr-1">
      {/* Header */}
      <div className="flex items-center justify-between mb-3 px-1">
        <div className="flex items-center gap-2">
          <BookOpen size={16} style={{ color: '#6366f1' }} />
          <span className="text-sm font-semibold" style={{ color: '#f9fafb' }}>
            SNA Syllabus Reference
          </span>
        </div>
        <Badge variant="primary">5 Units</Badge>
      </div>

      {/* Advanced SNA Card (When extensions present) */}
      {extensions && (
        <div
          className="rounded-xl p-3 mb-4"
          style={{ background: 'rgba(99, 102, 241, 0.08)', border: '1px solid rgba(99, 102, 241, 0.3)' }}
        >
          <div className="flex items-center gap-1.5 mb-2">
            <Zap size={14} style={{ color: '#818cf8' }} />
            <span className="text-xs font-bold uppercase tracking-wider" style={{ color: '#c7d2fe' }}>
              Advanced SNA Live Metrics
            </span>
          </div>

          <div className="grid grid-cols-2 gap-2 text-xs">
            <div className="p-2 rounded bg-black/40 border border-gray-800">
              <span className="text-gray-400 block text-[10px]">Louvain Q</span>
              <span className="text-emerald-400 font-mono font-bold">
                {extensions.louvain?.louvain_modularity ?? 'N/A'}
              </span>
            </div>
            <div className="p-2 rounded bg-black/40 border border-gray-800">
              <span className="text-gray-400 block text-[10px]">HITS-PR Corr</span>
              <span className="text-indigo-400 font-mono font-bold">
                {extensions.hits?.pagerank_authority_correlation ?? 'N/A'}
              </span>
            </div>
            <div className="p-2 rounded bg-black/40 border border-gray-800">
              <span className="text-gray-400 block text-[10px]">Power-Law α</span>
              <span className="text-amber-400 font-mono font-bold">
                {extensions.power_law?.alpha ?? 'N/A'}
              </span>
            </div>
            <div className="p-2 rounded bg-black/40 border border-gray-800">
              <span className="text-gray-400 block text-[10px]">Link Pred AUC</span>
              <span className="text-purple-400 font-mono font-bold">
                {extensions.link_prediction?.held_out_auc ?? 'N/A'}
              </span>
            </div>
          </div>
        </div>
      )}

      {/* Units List */}
      <div className="space-y-1">
        {SYLLABUS_UNITS.map((unit, i) => (
          <UnitAccordion key={unit.unit} unit={unit} index={i} currentRun={currentRun} />
        ))}
      </div>
    </div>
  );
};

export default SyllabusPanel;
