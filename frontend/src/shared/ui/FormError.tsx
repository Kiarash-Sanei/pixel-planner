export default function FormError({ children }: { children: string }) {
  return children && <p className="form-error" role="alert">{children}</p>;
}
