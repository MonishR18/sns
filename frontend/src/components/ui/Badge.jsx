import clsx from 'clsx';

const variantStyles = {
  primary: { background: '#6366f120', color: '#6366f1', border: '1px solid #6366f140' },
  secondary: { background: '#8b5cf620', color: '#8b5cf6', border: '1px solid #8b5cf640' },
  success: { background: '#10b98120', color: '#10b981', border: '1px solid #10b98140' },
  warning: { background: '#f59e0b20', color: '#f59e0b', border: '1px solid #f59e0b40' },
  danger: { background: '#ef444420', color: '#ef4444', border: '1px solid #ef444440' },
  neutral: { background: '#37415120', color: '#9ca3af', border: '1px solid #37415140' },
};

export const Badge = ({ children, variant = 'primary', className = '' }) => (
  <span
    className={clsx('inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium', className)}
    style={variantStyles[variant] || variantStyles.primary}
  >
    {children}
  </span>
);

export default Badge;
