import clsx from 'clsx';

interface TabNavProps {
  tabs: string[];
  activeTab: string;
  onTabChange: (tab: string) => void;
  className?: string;
}

export function TabNav({ tabs, activeTab, onTabChange, className }: TabNavProps) {
  return (
    <div
      role="tablist"
      className={clsx(
        'flex space-x-1 border-b border-gray-200 mb-6',
        className
      )}
    >
      {tabs.map((tab) => (
        <button
          key={tab}
          role="tab"
          aria-selected={tab === activeTab}
          onClick={() => onTabChange(tab)}
          className={clsx(
            'px-4 py-2 text-sm font-medium focus:outline-none transition-colors',
            tab === activeTab
              ? 'border-b-2 border-blue-600 text-blue-600'
              : 'text-gray-500 hover:text-gray-700'
          )}
        >
          {tab}
        </button>
      ))}
    </div>
  );
}

export default TabNav;
