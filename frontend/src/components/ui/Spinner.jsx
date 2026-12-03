import clsx from 'clsx';

export const Spinner = ({ size = 'md', className = '' }) => {
  const sizes = {
    xs: 'w-3 h-3 border-2',
    sm: 'w-4 h-4 border-2',
    md: 'w-6 h-6 border-2',
    lg: 'w-10 h-10 border-3',
    xl: 'w-16 h-16 border-4',
  };

  return (
    <div
      className={clsx(
        'rounded-full animate-spin',
        sizes[size],
        className
      )}
      style={{
        borderColor: '#374151',
        borderTopColor: '#6366f1',
      }}
    />
  );
};

export default Spinner;
