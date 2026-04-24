import { render, screen } from '@testing-library/react';
import { ConfidenceDisplay } from '@/presentation/components/analysis/ConfidenceDisplay';

describe('ConfidenceDisplay', () => {
  it('renders the percentage value', () => {
    render(<ConfidenceDisplay confidence={0.82} />);
    expect(screen.getByText('82.0%')).toBeInTheDocument();
  });

  it('renders "High Confidence" label when score >= 0.75', () => {
    render(<ConfidenceDisplay confidence={0.80} />);
    expect(screen.getByText('High Confidence')).toBeInTheDocument();
  });

  it('renders "Medium Confidence" label when score is 0.5–0.74', () => {
    render(<ConfidenceDisplay confidence={0.60} />);
    expect(screen.getByText('Medium Confidence')).toBeInTheDocument();
  });

  it('renders "Low Confidence" label when score < 0.5', () => {
    render(<ConfidenceDisplay confidence={0.30} />);
    expect(screen.getByText('Low Confidence')).toBeInTheDocument();
  });

  it('renders 5 rating segments', () => {
    render(<ConfidenceDisplay confidence={0.70} />);
    expect(screen.getAllByLabelText('confidence-segment')).toHaveLength(5);
  });

  it('colours the correct number of segments filled', () => {
    render(<ConfidenceDisplay confidence={0.70} />);
    // 70% of 5 segments = 3.5 → 4 filled (rounded)
    const segments = screen.getAllByLabelText('confidence-segment');
    const filled = segments.filter((s) => s.classList.contains('bg-blue-500'));
    expect(filled.length).toBe(4);
  });
});
