import { render, screen, fireEvent } from '@testing-library/react';
import { TabNav } from '@/presentation/components/common/TabNav';

const tabs = ['Overview', 'Fundamentals', 'Sentiment', 'Analysis'];

describe('TabNav', () => {
  it('renders all tab labels', () => {
    render(<TabNav tabs={tabs} activeTab="Overview" onTabChange={() => {}} />);
    tabs.forEach((t) => expect(screen.getByText(t)).toBeInTheDocument());
  });

  it('marks the active tab with aria-selected=true', () => {
    render(<TabNav tabs={tabs} activeTab="Fundamentals" onTabChange={() => {}} />);
    expect(screen.getByRole('tab', { name: 'Fundamentals' })).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByRole('tab', { name: 'Overview' })).toHaveAttribute('aria-selected', 'false');
  });

  it('calls onTabChange with the clicked tab label', () => {
    const onChange = jest.fn();
    render(<TabNav tabs={tabs} activeTab="Overview" onTabChange={onChange} />);
    fireEvent.click(screen.getByRole('tab', { name: 'Sentiment' }));
    expect(onChange).toHaveBeenCalledWith('Sentiment');
  });
});
