export function Footer({ version }: { version?: string }) {
  return (
    <footer className="border-t border-ink-800 py-6 text-center text-xs text-ink-500">
      VeriClaim {version ? `v${version}` : ""} · deterministic answer verification
    </footer>
  );
}
