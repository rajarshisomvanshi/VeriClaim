export const formatBytes = (n: number) =>
  n < 1024 ? `${n} B` : n < 1_048_576 ? `${(n / 1024).toFixed(1)} KB` : `${(n / 1_048_576).toFixed(1)} MB`;

export const pluralize = (count: number, word: string) => `${count} ${word}${count === 1 ? "" : "s"}`;
