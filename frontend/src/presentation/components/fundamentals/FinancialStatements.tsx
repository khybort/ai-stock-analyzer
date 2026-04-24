import React from 'react';
import { FinancialStatement } from '../../../domain/entities/Financials';

interface FinancialStatementsProps {
  statements: FinancialStatement[];
}

function fmt(val: number | null): string {
  if (val === null || val === undefined) return '—';
  const abs = Math.abs(val);
  if (abs >= 1e12) return `$${(val / 1e12).toFixed(1)}T`;
  if (abs >= 1e9) return `$${(val / 1e9).toFixed(1)}B`;
  if (abs >= 1e6) return `$${(val / 1e6).toFixed(1)}M`;
  return `$${val.toLocaleString()}`;
}

export function FinancialStatements({ statements }: FinancialStatementsProps) {
  if (!statements || statements.length === 0) {
    return <div className="text-sm text-gray-500 py-2">No financial data available.</div>;
  }

  const rows: { label: string; key: keyof FinancialStatement }[] = [
    { label: 'Revenue', key: 'revenue' },
    { label: 'Net Income', key: 'net_income' },
    { label: 'Operating Cash Flow', key: 'operating_cash_flow' },
    { label: 'Free Cash Flow', key: 'free_cash_flow' },
    { label: 'Total Assets', key: 'total_assets' },
    { label: 'Total Debt', key: 'total_debt' },
    { label: 'Cash & Equivalents', key: 'cash_and_equivalents' },
  ];

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-gray-700">
            <th className="text-left py-2 pr-4 text-gray-400 font-medium">Metric</th>
            {statements.map(s => (
              <th key={s.year} className="text-right py-2 px-2 text-gray-400 font-medium">
                {s.year}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map(row => (
            <tr key={row.key} className="border-b border-gray-800 hover:bg-gray-750">
              <td className="py-2 pr-4 text-gray-300">{row.label}</td>
              {statements.map(s => (
                <td key={s.year} className="py-2 px-2 text-right text-gray-200 tabular-nums">
                  {fmt(s[row.key] as number | null)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
