export default function FormError({ message }: { message: string }) {
  if (!message) return null;
  return (
    <p className="text-troy-red text-sm text-center mb-4 bg-troy-red/10 p-2 rounded-sm">
      {message}
    </p>
  );
}
