import SYLLABUS_UNITS from '../../data/syllabusMap';
import Badge from '../ui/Badge';
import { BookOpen, ChevronDown, ChevronRight } from 'lucide-react';
import { useState } from 'react';

const badgeVariants = ['primary', 'secondary', 'neutral', 'success', 'warning'];

const ConceptCard = ({ concept }) => (
  <div
    className="rounded-lg p-3 mb-2"
    style={{ background: '#0a0e17', border: '1px solid #374151' }}
  >
    <p className="text-sm font-semibold mb-1" style={{ color: '#f9fafb' }}>
      {concept.name}
    </p>
    <p className="text-xs leading-relaxed mb-2" style={{ color: '#9ca3af' }}>
      {concept.explanation}
    </p>
    <div
      className="rounded px-2 py-1.5"
      style={{ background: '#1f2937', borderLeft: '3px solid #6366f1' }}
    >
      <span className="text-xs" style={{ color: '#818cf8' }}>
        <strong>Used in ViralScope:</strong> {concept.viralScope}
      </span>
    </div>
  </div>
);

const UnitAccordion = ({ unit, index }) => {
  const [open, setOpen] = useState(index === 0);

  return (
    <div
      className="rounded-xl mb-3 overflow-hidden"
      style={{ border: `1px solid ${unit.color}30`, background: '#111827' }}
    >
      <button
        onClick={() => setOpen((o) => !o)}
        className="w-full flex items-center justify-between p-3 text-left transition-colors hover:opacity-90"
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
            <ConceptCard key={concept.name} concept={concept} />
          ))}
        </div>
      )}
    </div>
  );
};

export const SyllabusPanel = () => (
  <div className="h-full overflow-y-auto">
    {/* Header */}
    <div className="flex items-center gap-2 mb-4 px-1">
      <BookOpen size={16} style={{ color: '#6366f1' }} />
      <span className="text-sm font-semibold" style={{ color: '#f9fafb' }}>
        SNA Syllabus Reference
      </span>
      <Badge variant="primary" className="ml-auto">5 Units</Badge>
    </div>

    <div className="space-y-1">
      {SYLLABUS_UNITS.map((unit, i) => (
        <UnitAccordion key={unit.unit} unit={unit} index={i} />
      ))}
    </div>
  </div>
);

export default SyllabusPanel;
