interface SubmitButtonProps {
  loading: boolean;
  loadingText: string;
  children: React.ReactNode;
}

export default function SubmitButton({
  loading,
  loadingText,
  children,
}: SubmitButtonProps) {
  return (
    <button
      type="submit"
      disabled={loading}
      className="btn-primary w-full"
    >
      {loading ? loadingText : children}
    </button>
  );
}
