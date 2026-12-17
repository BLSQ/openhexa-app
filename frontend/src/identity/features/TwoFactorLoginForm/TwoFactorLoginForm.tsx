import { useApolloClient } from "@apollo/client";
import Button from "core/components/Button";
import Spinner from "core/components/Spinner";
import { getSafeRedirectPath } from "core/helpers/redirect";
import useForm from "core/hooks/useForm";
import OtpCodeFields from "identity/features/OtpCodeFields";
import {
  useEnableTwoFactorMutation,
  useGenerateChallengeMutation,
  useVerifyDeviceMutation,
  useVerifyTwoFactorLoginMutation,
} from "identity/graphql/mutations.generated";
import { logout } from "identity/helpers/auth";
import { useTranslation } from "next-i18next";
import { useRouter } from "next/router";
import { useCallback, useEffect, useRef, useState } from "react";
import { toast } from "react-toastify";

interface TwoFactorLoginFormValues {
  token: string;
}

type TwoFactorLoginFormProps = {
  /** The user has no 2FA yet but must have it: the code they enter enables it. */
  isSetup?: boolean;
};

const TwoFactorLoginForm = ({ isSetup = false }: TwoFactorLoginFormProps) => {
  const router = useRouter();
  const { t } = useTranslation();
  const [generateChallenge] = useGenerateChallengeMutation();
  const [verifyTwoFactorLogin] = useVerifyTwoFactorLoginMutation();
  const [enableTwoFactor] = useEnableTwoFactorMutation();
  const [verifyDevice] = useVerifyDeviceMutation();
  const client = useApolloClient();
  // Guards against React strict mode running the effect twice, which would
  // send two emails with different codes.
  const codeRequested = useRef(false);
  const [sendFailed, setSendFailed] = useState(false);
  const [codeRequestedAt, setCodeRequestedAt] = useState(() => Date.now());

  const requestCode = useCallback(async () => {
    setCodeRequestedAt(Date.now());
    let success: boolean | undefined;
    try {
      if (isSetup) {
        const { data } = await enableTwoFactor();
        success = data?.enableTwoFactor.success;
      } else {
        const { data } = await generateChallenge();
        success = data?.generateChallenge.success;
      }
    } catch {
      success = false;
    }
    setSendFailed(!success);
    // Again, as the delay runs from when the backend handled the request.
    setCodeRequestedAt(Date.now());
    return Boolean(success);
  }, [isSetup, enableTwoFactor, generateChallenge]);

  useEffect(() => {
    if (!codeRequested.current) {
      codeRequested.current = true;
      requestCode();
    }
  }, [requestCode]);

  const verifyToken = async (token: string) => {
    const variables = { input: { token } };
    if (isSetup) {
      const { data } = await verifyDevice({ variables });
      return data?.verifyDevice.success;
    }
    const { data } = await verifyTwoFactorLogin({ variables });
    return data?.verifyTwoFactorLogin.success;
  };

  const form = useForm<TwoFactorLoginFormValues>({
    onSubmit: async (values) => {
      setSendFailed(false);
      if (await verifyToken(values.token)) {
        await router.push(getSafeRedirectPath(router.query.next));
        return;
      }
      form.setFieldValue("token", "");
      throw new Error(t("Invalid token"));
    },
    initialState: { token: "" },
    validate: (values) => {
      const errors = {} as any;
      if (!values.token) {
        errors.token = t("Enter the token");
      }
      return errors;
    },
  });

  // Logging out sends the browser back to /login without a reload: the cached
  // "twoFactorPending" must be dropped or this form would keep showing.
  const useAnotherAccount = async () => {
    await logout();
    await client.resetStore();
  };

  const sendNewCode = async () => {
    form.setFieldValue("token", "");
    if (await requestCode()) {
      toast.success(t("A new code has been sent to your mailbox."));
    }
  };

  return (
    <form
      className="space-y-6"
      data-testid="two-factor-login-form"
      onSubmit={form.handleSubmit}
    >
      {isSetup && (
        <p className="text-gray-600">
          {t(
            "Your account requires two-factor authentication, using codes sent to your email address.",
          )}
        </p>
      )}
      <OtpCodeFields
        value={form.formData.token}
        onChange={form.handleInputChange}
        error={form.submitError}
        sendFailed={sendFailed}
        codeRequestedAt={codeRequestedAt}
        onSendNewCode={sendNewCode}
      />
      <div className="space-y-2">
        <Button
          data-testid="submit"
          disabled={form.isSubmitting}
          type="submit"
          className="w-full"
        >
          {form.isSubmitting && <Spinner size="xs" className="mr-1" />}
          {t("Sign in")}
        </Button>
        <Button
          variant="secondary"
          type="button"
          size="sm"
          className="w-full"
          onClick={useAnotherAccount}
        >
          {t("Use another account")}
        </Button>
      </div>
    </form>
  );
};

export default TwoFactorLoginForm;
