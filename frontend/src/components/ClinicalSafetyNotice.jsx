import React from 'react';
import { ShieldAlert, Info } from 'lucide-react';

/**
 * Reusable clinical safety notice.
 * variant="full"    -> Medical Coding page approved wording.
 * variant="compact" -> single-line informational notice.
 */
export default function ClinicalSafetyNotice({ variant = 'compact' }) {
  if (variant === 'full') {
    return (
      <div className="card" style={{ padding: '0.85rem 1.25rem', backgroundColor: '#fffbeb', borderColor: '#fde68a' }}>
        <div style={{ display: 'flex', alignItems: 'flex-start', gap: '0.6rem' }}>
          <ShieldAlert size={18} style={{ color: '#d97706', flexShrink: 0, marginTop: '2px' }} />
          <div style={{ fontSize: '0.825rem', color: '#92400e', lineHeight: 1.5 }}>
            <strong>Clinical Review Required</strong>
            <p style={{ margin: '0.25rem 0 0.35rem' }}>
              ICD-10-CM suggestions are algorithmic decision-support recommendations based on extracted clinical documentation and the available curated code directory. They are not final billing determinations or autonomous diagnoses. A qualified coding professional must review and confirm all suggested codes before use.
            </p>
            <p style={{ margin: 0, fontSize: '0.78rem' }}>
              Directory coverage is limited to a curated subset of ICD-10-CM codes. More specific codes may require lookup in the complete official code set.
            </p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.78rem', color: '#92400e', background: '#fffbeb', border: '1px solid #fde68a', borderRadius: '6px', padding: '0.45rem 0.75rem' }}>
      <Info size={14} style={{ flexShrink: 0 }} />
      <span>All AI suggestions require qualified clinician review. Patient records are synthetic.</span>
    </div>
  );
}
