import { render, screen } from '@testing-library/react';
import { LightweightChart } from '@/presentation/components/charts/LightweightChart';

// lightweight-charts uses canvas APIs not available in jsdom — mock it
jest.mock('lightweight-charts', () => ({
  createChart: jest.fn(() => ({
    addSeries: jest.fn(() => ({
      setData: jest.fn(),
      applyOptions: jest.fn(),
    })),
    applyOptions: jest.fn(),
    timeScale: jest.fn(() => ({ fitContent: jest.fn() })),
    remove: jest.fn(),
    resize: jest.fn(),
  })),
  ColorType: { Solid: 'solid' },
  AreaSeries: {},
}));

// MutationObserver is used by watchTheme — provide a no-op in jsdom
beforeAll(() => {
  if (typeof MutationObserver === 'undefined') {
    // @ts-expect-error - assigning to global
    global.MutationObserver = class {
      observe() {}
      disconnect() {}
      takeRecords() {
        return [] as MutationRecord[];
      }
    };
  }
});

const sampleData = [
  { time: '2024-01-01', value: 150.0 },
  { time: '2024-01-02', value: 152.5 },
  { time: '2024-01-03', value: 149.8 },
];

describe('LightweightChart', () => {
  it('renders the chart container div', () => {
    render(<LightweightChart data={sampleData} height={300} />);
    expect(screen.getByTestId('lightweight-chart-container')).toBeInTheDocument();
  });

  it('renders empty state when data is empty', () => {
    render(<LightweightChart data={[]} height={300} />);
    expect(screen.getByText('No historical data available')).toBeInTheDocument();
  });

  it('renders with a custom title', () => {
    render(<LightweightChart data={sampleData} height={300} title="Price History (1 Month)" />);
    expect(screen.getByText('Price History (1 Month)')).toBeInTheDocument();
  });
});
