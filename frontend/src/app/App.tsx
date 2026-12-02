import { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Footer } from "@/components/layout/Footer";
import { Navbar, type Tab } from "@/components/layout/Navbar";
import { AboutPage } from "@/features/about/AboutPage";
import { ExamplesPage } from "@/features/examples/ExamplesPage";
import { useExamples } from "@/features/examples/hooks/useExamples";
import { VerifyPage } from "@/features/verification/VerifyPage";
import { useVerification } from "@/features/verification/hooks/useVerification";
import { useApiStatus } from "@/hooks/useApiStatus";
import { usePublicConfig } from "@/hooks/usePublicConfig";
import type { ExampleCase } from "@/types/api";

export default function App() {
  const [tab, setTab] = useState<Tab>("verify");
  const { status, health } = useApiStatus();
  const config = usePublicConfig(status);
  const examples = useExamples(status);
  const verification = useVerification(config);

  const loadExample = (example: ExampleCase) => {
    verification.loadExample(example);
    setTab("verify");
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  return (
    <div className="min-h-screen">
      <Navbar tab={tab} onTab={setTab} status={status} version={health?.version} />
      <main className="mx-auto max-w-7xl px-4 pt-8 pb-24 sm:px-6 sm:pt-10">
        <AnimatePresence mode="wait">
          <motion.div key={tab} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -6 }} transition={{ duration: 0.15 }}>
            {tab === "verify" && (
              <VerifyPage
                verification={verification}
                config={config}
                status={status}
                hasExamples={examples.examples.length > 0}
                onBrowseExamples={() => setTab("examples")}
              />
            )}
            {tab === "examples" && <ExamplesPage examples={examples.examples} loading={examples.loading} error={examples.error} onLoad={loadExample} />}
            {tab === "about" && <AboutPage />}
          </motion.div>
        </AnimatePresence>
      </main>
      <Footer version={health?.version} />
    </div>
  );
}
