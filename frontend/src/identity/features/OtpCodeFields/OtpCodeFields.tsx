import Field from "core/components/forms/Field";
import { useTranslation } from "next-i18next";
import { ChangeEventHandler, useEffect, useState } from "react";

// The backend silently ignores requests made sooner (OTP_EMAIL_COOLDOWN_DURATION).
const RESEND_DELAY_SECONDS = 60;

type OtpCodeFieldsProps = {
  value?: string;
  onChange: ChangeEventHandler<HTMLInputElement>;
  error?: string | null;
  sendFailed: boolean;
  /** Timestamp of the last request for a code, from which the resend delay runs. */
  codeRequestedAt: number;
  onSendNewCode: () => void;
};

const OtpCodeFields = ({
  value,
  onChange,
  error,
  sendFailed,
  codeRequestedAt,
  onSendNewCode,
}: OtpCodeFieldsProps) => {
  const { t } = useTranslation();
  const [secondsLeft, setSecondsLeft] = useState(RESEND_DELAY_SECONDS);

  useEffect(() => {
    // Computed from the clock, as browsers slow down timers in background tabs.
    const updateSecondsLeft = () => {
      const elapsed = (Date.now() - codeRequestedAt) / 1000;
      setSecondsLeft(Math.max(0, Math.ceil(RESEND_DELAY_SECONDS - elapsed)));
    };
    updateSecondsLeft();
    const interval = setInterval(updateSecondsLeft, 1000);
    return () => clearInterval(interval);
  }, [codeRequestedAt]);

  const errorMessage = sendFailed
    ? t("We could not send you a code. Please try again.")
    : error;

  return (
    <>
      {!sendFailed && (
        <p className="text-gray-600">
          {t("Enter the OTP code you received in your mailbox.")}
        </p>
      )}
      <Field
        fullWidth
        name="token"
        data-testid="token"
        label={t("OTP Code")}
        value={value}
        placeholder="••••••"
        onChange={onChange}
        required
      />
      <div className="my-2 flex items-center justify-between gap-2">
        {errorMessage && (
          <div data-testid="error" className="text-sm text-red-600">
            <span>{errorMessage}</span>
          </div>
        )}
        <button
          type="button"
          className="text-blue-600 disabled:cursor-not-allowed disabled:text-gray-500"
          disabled={secondsLeft > 0}
          onClick={onSendNewCode}
        >
          {secondsLeft > 0
            ? t("Send a new code in {{seconds}}s", { seconds: secondsLeft })
            : t("Send a new code")}
        </button>
      </div>
    </>
  );
};

export default OtpCodeFields;
