import { CheckCircleIcon, XCircleIcon } from "@heroicons/react/24/outline";
import Button from "core/components/Button";
import Spinner from "core/components/Spinner";
import { useTranslation } from "next-i18next";
import { useState } from "react";

export type TestResult = { success: boolean; errors?: string | null };

function TestConnectionBanner({ result }: { result: TestResult }) {
  const { t } = useTranslation();

  return (
    <div
      className={`flex items-start gap-2 rounded-md px-3 py-2 text-sm ${
        result.success ? "bg-green-50 text-green-800" : "bg-red-50 text-red-800"
      }`}
    >
      {result.success ? (
        <CheckCircleIcon className="h-5 w-5 shrink-0 text-green-500" />
      ) : (
        <XCircleIcon className="h-5 w-5 shrink-0 text-red-500" />
      )}
      <p>
        {result.success ? (
          t("Connection successful!")
        ) : result.errors ? (
          <>
            <span className="block  font-semibold">
              {t("Connection failed. The endpoint returned:")}
            </span>
            <span className="block">{result.errors}</span>
          </>
        ) : (
          t(
            "Authentication failed. Please check your endpoint and/or parameters",
          )
        )}
      </p>
    </div>
  );
}

/** Runs `onTest` and shows its result. The form around it, if any, must be valid first. */
export default function TestConnectionButton({
  onTest,
}: {
  onTest: () => Promise<TestResult | undefined>;
}) {
  const { t } = useTranslation();
  const [testing, setTesting] = useState(false);
  const [result, setResult] = useState<TestResult | null>(null);

  const handleTest = async (event: React.MouseEvent<HTMLButtonElement>) => {
    const form = event.currentTarget.closest("form");
    if (form && !form.reportValidity()) {
      return;
    }
    setTesting(true);
    setResult(null);
    try {
      setResult((await onTest()) ?? null);
    } catch {
      setResult({ success: false, errors: t("An unexpected error occurred.") });
    } finally {
      setTesting(false);
    }
  };

  return (
    <div className="flex flex-col items-start gap-2">
      <Button
        type="button"
        variant="secondary"
        size="md"
        disabled={testing}
        onClick={handleTest}
        data-testid="test-connection"
      >
        {testing && <Spinner size="xs" className="mr-1" />}
        {t("Test connection")}
      </Button>
      {result && <TestConnectionBanner result={result} />}
    </div>
  );
}
