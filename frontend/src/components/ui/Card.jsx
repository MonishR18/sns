import clsx from 'clsx';

export const Card = ({ children, className = '', ...props }) => (
  <div
    className={clsx(
      'rounded-xl border p-4',
      className
    )}
    style={{ background: '#111827', borderColor: '#374151', ...props.style }}
    {...props}
  >
    {children}
  </div>
);

export default Card;
