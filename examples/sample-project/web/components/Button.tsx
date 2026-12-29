// A small TypeScript component to exercise symbol + export extraction.
export interface ButtonProps {
  label: string;
  onClick?: () => void;
}

export function Button({ label, onClick }: ButtonProps) {
  return { type: "button", label, onClick };
}

export const PRIMARY = "primary";
