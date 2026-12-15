import Input from "core/components/forms/Input";
import Spinner from "core/components/Spinner";
import Button from "core/components/Button";
import { useLoginMutation } from "identity/graphql/mutations.generated";
import { useSignupPageQuery } from "identity/graphql/queries.generated";
import { createGetServerSideProps } from "core/helpers/page";
import OidcProviderButton from "identity/features/OidcProviderButton";
import OtpCodeFields from "identity/features/OtpCodeFields";
import TwoFactorLoginForm from "identity/features/TwoFactorLoginForm";
import { getSafeRedirectPath } from "core/helpers/redirect";
import { NextPageWithLayout } from "core/helpers/types";
import useForm from "core/hooks/useForm";
import Image from "next/legacy/image";
import logo from "public/images/logo.svg";
import Link from "core/components/Link";
import CenteredLayout from "core/layouts/centered";
import { useRouter } from "next/router";
import { ReactElement, useEffect, useState } from "react";
import Page from "core/components/Page";
import { useTranslation } from "next-i18next";
import { LoginError } from "graphql/types";
import clsx from "clsx";
import { toast } from "react-toastify";

interface LoginForm {
  email: string;
  password: string;
  token?: string;
}

const LoginPage: NextPageWithLayout = () => {
  const router = useRouter();
  const [doLogin] = useLoginMutation();
  const {
    data: configData,
    loading: configLoading,
    refetch: refetchConfig,
  } = useSignupPageQuery({
    fetchPolicy: "network-only",
  });
  const passwordLoginEnabled = configData?.config?.passwordLoginEnabled ?? true;
  const oidcProviders = configData?.config?.oidcProviders ?? [];
  const [showOTPForm, setOTPForm] = useState(false);
  const [sendFailed, setSendFailed] = useState(false);
  const [codeRequestedAt, setCodeRequestedAt] = useState(0);
  const { t } = useTranslation();
  // Lazy-initialised from the query so the banner is part of the first
  // (server-side) render instead of popping in after hydration.
  const [ssoError, setSsoError] = useState<string | undefined>(
    () => router.query.sso_error as string | undefined,
  );

  // Keep the banner in state and strip sso_error from the URL, so a reload or a
  // shared link doesn't re-show a stale error. Other params (e.g. next) are kept.
  useEffect(() => {
    if (router.query.sso_error) {
      setSsoError(router.query.sso_error as string);
      const query = { ...router.query };
      delete query.sso_error;
      router.replace({ pathname: router.pathname, query }, undefined, {
        shallow: true,
      });
    }
  }, [router]);

  const form = useForm<LoginForm>({
    onSubmit: async (values) => {
      setSendFailed(false);
      const { data } = await doLogin({
        variables: {
          input: {
            email: values.email,
            password: values.password,
            token: values.token,
          },
        },
      });
      if (!data) {
        throw new Error(t("An unexpected error occurred."));
      }
      if (data.login.success) {
        // A user who must still set up 2FA would be redirected back here. This page
        // would stay mounted, with its outdated data, and never show the setup form.
        const { data: freshData } = await refetchConfig();
        if (freshData.me.twoFactorPending) {
          return;
        }
        await router.push(getSafeRedirectPath(router.query.next));
      } else if (
        data.login.errors?.some(
          (error) => error === LoginError.InvalidCredentials,
        )
      ) {
        throw new Error(t("Wrong email address and/or password."));
      } else if (
        data.login.errors?.some((error) => error === LoginError.TooManyAttempts)
      ) {
        throw new Error(
          t("Too many failed attempts. Please try again in 15 minutes."),
        );
      } else if (
        data.login.errors?.some((error) => error === LoginError.InvalidOtp)
      ) {
        form.setFieldValue("token", "");
        throw new Error(t("Invalid token"));
      } else if (
        data.login.errors?.some((error) => error === LoginError.OtpRequired)
      ) {
        setCodeRequestedAt(Date.now());
        setOTPForm(true);
      }
    },
    initialState: {},
    validate: (values) => {
      const errors = {} as any;
      if (!values.email) {
        errors.email = t("Please enter an email address");
      }
      if (!values.password) {
        errors.password = t("Enter your password");
      }
      if (!values.token && showOTPForm) {
        errors.token = t("Enter the token");
      }
      return errors;
    },
  });

  const sendNewCode = async () => {
    form.setFieldValue("token", "");
    if (form.formData.email && form.formData.password) {
      setCodeRequestedAt(Date.now());
      let success: boolean | undefined;
      try {
        const { data } = await doLogin({
          variables: {
            input: {
              email: form.formData.email,
              password: form.formData.password,
            },
          },
        });
        success = data?.login.errors?.includes(LoginError.OtpRequired);
      } catch {
        success = false;
      }
      setSendFailed(!success);
      // Again, as the delay runs from when the backend handled the request.
      setCodeRequestedAt(Date.now());
      if (success) {
        toast.success(t("A new code has been sent to your mailbox."));
      }
    }
  };

  const onBack = () => {
    setOTPForm(false);
    setSendFailed(false);
    form.setFieldValue("token", "");
  };

  const header = (
    <div>
      <div className="relative h-16 w-auto">
        <Image
          priority
          src={logo}
          layout="fill"
          className="mx-auto block h-16 w-auto"
          alt="OpenHEXA logo"
        />
      </div>
      <h2 className="mt-6 text-center text-3xl font-extrabold text-gray-900">
        {t("Sign in")}
      </h2>
    </div>
  );

  if (configData?.me?.twoFactorPending) {
    return (
      <Page>
        <div className="max-w-xs flex-1 space-y-6">
          {header}
          <TwoFactorLoginForm isSetup={!configData.me.hasTwoFactorEnabled} />
        </div>
      </Page>
    );
  }

  return (
    <Page>
      <form
        className={clsx(
          showOTPForm ? "max-w-xs" : "max-w-md",
          "flex-1 space-y-6",
        )}
        onSubmit={form.handleSubmit}
      >
        {header}
        {ssoError && (
          <div
            data-testid="sso-error"
            className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-700"
          >
            {t(
              "You are not allowed to sign in with this account. Please contact your administrator.",
            )}
          </div>
        )}
        {configLoading ? (
          <div className="flex justify-center py-4">
            <Spinner size="sm" />
          </div>
        ) : (
          <>
            {passwordLoginEnabled && (
              <>
                {showOTPForm ? (
                  <OtpCodeFields
                    value={form.formData.token}
                    onChange={form.handleInputChange}
                    error={form.submitError}
                    sendFailed={sendFailed}
                    codeRequestedAt={codeRequestedAt}
                    onSendNewCode={sendNewCode}
                  />
                ) : (
                  <>
                    <div className="-space-y-px pt-2">
                      <label className="sr-only" htmlFor="email">
                        {t("Email address")}
                      </label>
                      <Input
                        name="email"
                        fullWidth
                        data-testid="email"
                        value={form.formData.email}
                        required
                        type="text"
                        className="rounded-b-none"
                        onChange={form.handleInputChange}
                        autoComplete="email"
                        placeholder={t("Email address")}
                        disabled={form.isSubmitting}
                        error={form.touched.email && form.errors.email}
                      />
                      <label className="sr-only" htmlFor="password">
                        {t("Password")}
                      </label>
                      <Input
                        name="password"
                        value={form.formData.password}
                        required
                        fullWidth
                        data-testid="password"
                        type="password"
                        placeholder={t("Password")}
                        onChange={form.handleInputChange}
                        autoComplete="current-password"
                        disabled={form.isSubmitting}
                        error={form.touched.password && form.errors.password}
                        className="rounded-t-none"
                      />
                      {form.submitError && (
                        <div
                          data-testid="error"
                          className={"pt-2 text-sm text-red-600"}
                        >
                          {form.submitError}
                        </div>
                      )}
                    </div>
                    <div className="flex items-center justify-end">
                      <div className="text-sm">
                        <Link
                          href="/auth/password_reset/"
                          customStyle="text-blue-600 hover:text-blue-500"
                        >
                          {t("Forgot your password?")}
                        </Link>
                      </div>
                    </div>
                  </>
                )}
                <div className="space-y-2">
                  <Button
                    data-testid="submit"
                    disabled={form.isSubmitting}
                    type="submit"
                    className="w-full"
                  >
                    {form.isSubmitting && (
                      <Spinner size="xs" className="mr-1" />
                    )}
                    {t("Sign in")}
                  </Button>
                  {showOTPForm && (
                    <Button
                      variant="secondary"
                      type="reset"
                      size="sm"
                      className="w-full"
                      onClick={onBack}
                    >
                      {t("Back")}
                    </Button>
                  )}
                </div>
              </>
            )}
            {!showOTPForm &&
              passwordLoginEnabled &&
              oidcProviders.length > 0 && (
                <div className="flex items-center gap-3">
                  <div className="flex-1 border-t border-gray-300" />
                  <span className="text-sm text-gray-500">{t("or")}</span>
                  <div className="flex-1 border-t border-gray-300" />
                </div>
              )}
            {!showOTPForm &&
              oidcProviders.map((provider) => (
                <OidcProviderButton
                  key={provider.id}
                  providerId={provider.id}
                  href={`${provider.loginUrl}?next=${encodeURIComponent(getSafeRedirectPath(router.query.next))}`}
                >
                  {t("Sign in with {{name}}", { name: provider.displayName })}
                </OidcProviderButton>
              ))}
          </>
        )}
        {configData?.config?.allowSelfRegistration && (
          <div className="mt-4 text-center text-sm">
            <span className="text-gray-600">{t("Don't have an account?")}</span>{" "}
            <Link
              href="/signup"
              customStyle="text-blue-600 hover:text-blue-500"
            >
              {t("Sign up")}
            </Link>
          </div>
        )}
      </form>
    </Page>
  );
};

LoginPage.getLayout = (page: ReactElement) => (
  <CenteredLayout>{page}</CenteredLayout>
);

export const getServerSideProps = createGetServerSideProps({
  requireAuth: false,
});

export default LoginPage;
