import React from 'react';
import { DCFResult } from '../../../domain/entities/Financials';

interface DCFValuationProps {
  dcf: DCFResult;
}

function fmtBillions(val: number): string {
  const abs = Math.abs(val);
  if (abs >= 1e12) return `$${(val / 1e12).toFixed(1)}T`;
  if (abs >= 1e9) return `$${(val / 1e9).toFixed(1)}B`;
  return `$${val.toLocaleString()}`;
}

export function DCFValuation({ dcf }: DCFValuationProps) {
  const isUndervalued = dcf.upside_pct > 0;
  const color = isUndervalued ? '#22c55e' : '#ef4444';

  return (
    <div className="bg-gray-800 rounded-lg p-4">
      <div className="text-xs text-gray-400 uppercase tracking-wide mb-3">DCF Enterprise Valuation</div>
      <div className="flex items-center justify-between mb-3">
        <div>
          <div className="text-2xl font-bold text-white">
            {fmtBillions(dcf.intrinsic_value)}
          </div>
          <div className="text-xs text-gray-500">DCF Enterprise Value</div>
        </div>
        <div className="text-right">
          <div
            className="text-xl font-bold"
            style={{ color }}
          >
            {dcf.upside_pct > 0 ? '+' : ''}{dcf.upside_pct.toFixed(1)}%
          </div>
          <div className="text-xs text-gray-500">vs market cap {fmtBillions(dcf.current_price)}</div>
        </div>
      </div>
      <div className="flex gap-4 text-xs text-gray-500">
        <span>WACC: {(dcf.wacc * 100).toFixed(1)}%</span>
        <span>Growth: {(dcf.terminal_growth * 100).toFixed(1)}%</span>
        <span>{dcf.years_projected}yr horizon</span>
      </div>
    </div>
  );
}
