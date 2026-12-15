import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TestApp } from "core/helpers/testutils";
import {
  EnableTwoFactorDocument,
  GenerateChallengeDocument,
  LoginDocument,
  useLoginMutation,
  VerifyTwoFactorLoginDocument,
} from "identity/graphql/mutations.generated";
import {
  SignupPageDocument,
  useSignupPageQuery,
} from "identity/graphql/queries.generated";
import mockRouter from "next-router-mock";
import router from "next/router";
import LoginPage from "pages/login";

jest.mock("identity/graphql/mutations.generated", () => {
  const actualModule = jest.requireActual(
    "identity/graphql/mutations.generated",
  );
  return {
    ...actualModule,
    __esModule: true,
    useLoginMutation: jest.fn(actualModule.useLoginMutation),
  };
});

jest.mock("identity/graphql/queries.generated", () => ({
  ...jest.requireActual("identity/graphql/queries.generated"),
  __esModule: true,
  useSignupPageQuery: jest.fn(() => ({
    data: {
      config: {
        allowSelfRegistration: false,
        passwordLoginEnabled: true,
        oidcProviders: [],
      },
    },
    loading: false,
    refetch: async () => ({ data: { me: { twoFactorPending: false } } }),
  })),
}));

const useLoginMutationMock = useLoginMutation as jest.Mock;
const useSignupPageQueryMock = useSignupPageQuery as jest.Mock;

const DEFAULT_CONFIG = {
  data: {
    config: {
      allowSelfRegistration: false,
      passwordLoginEnabled: true,
      oidcProviders: [],
    },
  },
  loading: false,
  refetch: async () => ({ data: { me: { twoFactorPending: false } } }),
};

const WHO_PROVIDER = {
  id: "who",
  displayName: "WHO",
  loginUrl: "http://localhost:8000/accounts/oidc/who/login/",
};
describe("LoginPage: No Two Factor Authentication", () => {
  beforeEach(() => {
    mockRouter.setCurrentUrl("/");
    useLoginMutationMock.mockClear();
  });

  it("renders the login page", async () => {
    const { container } = render(
      <TestApp>
        <LoginPage />
      </TestApp>,
    );

    expect(container).toMatchSnapshot();
  });

  it("calls the login action on submit", async () => {
    const doLogin = jest.fn();
    useLoginMutationMock.mockReturnValue([doLogin]);
    const user = userEvent.setup();
    const { container } = render(
      <TestApp>
        <LoginPage />
      </TestApp>,
    );

    const emailInput = screen.getByTestId("email");
    const passwordInput = screen.getByTestId("password");
    const submitBtn = screen.getByRole("button", { name: "Sign in" });

    await user.type(emailInput, "root@openhexa.org");
    await user.click(submitBtn);
    expect(doLogin).not.toHaveBeenCalled();

    await user.type(passwordInput, "pA$$W0rd");
    await user.click(submitBtn);
    expect(useLoginMutation).toHaveBeenCalled();
    expect(doLogin).toHaveBeenCalledWith({
      variables: {
        input: {
          email: "root@openhexa.org",
          password: "pA$$W0rd",
          token: undefined,
        },
      },
    });
  });

  it("redirects the user on success", async () => {
    const pushSpy = jest.spyOn(router, "push");
    const { useLoginMutation } = jest.requireActual(
      "identity/graphql/mutations.generated",
    );
    useLoginMutationMock.mockImplementation(useLoginMutation);
    const user = userEvent.setup();
    const mocks = [
      {
        request: {
          query: LoginDocument,
          variables: {
            input: {
              email: "root@openhexa.org",
              password: "pA$$W0rd",
            },
          },
        },
        result: {
          data: { login: { success: true, errors: [] } },
        },
      },
    ];
    expect(useLoginMutationMock).not.toHaveBeenCalled();
    render(
      <TestApp mocks={mocks}>
        <LoginPage />
      </TestApp>,
    );
    expect(useLoginMutationMock).toHaveBeenCalled();

    const emailInput = screen.getByTestId("email");
    const passwordInput = screen.getByTestId("password");
    const submitBtn = screen.getByRole("button", { name: "Sign in" });

    await user.type(emailInput, "root@openhexa.org");
    await user.click(submitBtn);
    expect(pushSpy).not.toHaveBeenCalled();
    await user.type(passwordInput, "pA$$W0rd");
    await user.click(submitBtn);
    await waitFor(() => {
      expect(pushSpy).toHaveBeenCalledWith("/");
    });
  });

  it.each(["javascript:alert(document.cookie)", "https://evil.com"])(
    "ignores an unsafe next param (%s) on success",
    async (next) => {
      mockRouter.setCurrentUrl(`/login?next=${encodeURIComponent(next)}`);
      const pushSpy = jest.spyOn(router, "push");
      pushSpy.mockClear();
      const { useLoginMutation } = jest.requireActual(
        "identity/graphql/mutations.generated",
      );
      useLoginMutationMock.mockImplementation(useLoginMutation);
      const user = userEvent.setup();
      const mocks = [
        {
          request: {
            query: LoginDocument,
            variables: {
              input: {
                email: "root@openhexa.org",
                password: "pA$$W0rd",
              },
            },
          },
          result: {
            data: { login: { success: true, errors: [] } },
          },
        },
      ];
      render(
        <TestApp mocks={mocks}>
          <LoginPage />
        </TestApp>,
      );

      await user.type(screen.getByTestId("email"), "root@openhexa.org");
      await user.type(screen.getByTestId("password"), "pA$$W0rd");
      await user.click(screen.getByRole("button", { name: "Sign in" }));
      await waitFor(() => {
        expect(pushSpy).toHaveBeenCalled();
      });
      expect(pushSpy).toHaveBeenCalledWith("/");
      expect(pushSpy).not.toHaveBeenCalledWith(next);
    },
  );

  it("displays a lockout message after too many failed attempts", async () => {
    const { useLoginMutation } = jest.requireActual(
      "identity/graphql/mutations.generated",
    );
    useLoginMutationMock.mockImplementation(useLoginMutation);
    const user = userEvent.setup();
    const [EMAIL, PWD] = ["root@openhexa.org", "pA$$W0rd"];
    const mocks = [
      {
        request: {
          query: LoginDocument,
          variables: { input: { email: EMAIL, password: PWD } },
        },
        result: {
          data: { login: { success: false, errors: ["TOO_MANY_ATTEMPTS"] } },
        },
      },
    ];
    render(
      <TestApp mocks={mocks}>
        <LoginPage />
      </TestApp>,
    );

    await user.type(screen.getByTestId("email"), EMAIL);
    await user.type(screen.getByTestId("password"), PWD);
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    expect(
      await screen.findByText(
        "Too many failed attempts. Please try again in 15 minutes.",
      ),
    ).toBeInTheDocument();
  });

  it("displays an error message if email/password is incorrect", async () => {
    const { useLoginMutation } = jest.requireActual(
      "identity/graphql/mutations.generated",
    );
    useLoginMutationMock.mockImplementation(useLoginMutation);
    const user = userEvent.setup();
    const [EMAIL, PWD] = ["root@openhexa.org", "pA$$W0rd"];
    const mocks = [
      {
        request: {
          query: LoginDocument,
          variables: {
            input: {
              email: EMAIL,
              password: PWD,
            },
          },
        },
        result: {
          data: { login: { success: false, errors: ["INVALID_CREDENTIALS"] } },
        },
      },
    ];
    render(
      <TestApp mocks={mocks}>
        <LoginPage />
      </TestApp>,
    );

    const emailInput = screen.getByTestId("email");
    const passwordInput = screen.getByTestId("password");
    const submitBtn = screen.getByRole("button", { name: "Sign in" });
    await user.type(emailInput, EMAIL);
    await user.type(passwordInput, PWD);
    await user.click(submitBtn);
    const errorMessage = await screen.findByText(
      "Wrong email address and/or password.",
    );

    expect(errorMessage).toBeInTheDocument();
  });
});

describe("LoginPage: Loading state", () => {
  beforeEach(() => {
    mockRouter.setCurrentUrl("/");
    useSignupPageQueryMock.mockReturnValue({ data: undefined, loading: true });
  });

  afterEach(() => {
    useSignupPageQueryMock.mockReturnValue(DEFAULT_CONFIG);
  });

  it("shows a spinner and no form while config is loading", () => {
    render(
      <TestApp>
        <LoginPage />
      </TestApp>,
    );

    expect(screen.getByTestId("spinner")).toBeInTheDocument();
    expect(screen.queryByTestId("email")).not.toBeInTheDocument();
    expect(screen.queryByTestId("password")).not.toBeInTheDocument();
  });
});

describe("LoginPage: SSO-only (password login disabled)", () => {
  beforeEach(() => {
    mockRouter.setCurrentUrl("/");
    useSignupPageQueryMock.mockReturnValue({
      data: {
        config: {
          allowSelfRegistration: false,
          passwordLoginEnabled: false,
          oidcProviders: [WHO_PROVIDER],
        },
      },
      loading: false,
    });
  });

  afterEach(() => {
    useSignupPageQueryMock.mockReturnValue(DEFAULT_CONFIG);
  });

  it("shows SSO button and hides the password form", () => {
    render(
      <TestApp>
        <LoginPage />
      </TestApp>,
    );

    expect(
      screen.getByRole("link", { name: /sign in with/i }),
    ).toBeInTheDocument();
    expect(screen.queryByTestId("email")).not.toBeInTheDocument();
    expect(screen.queryByTestId("password")).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Sign in" }),
    ).not.toBeInTheDocument();
  });

  it("SSO link points to the provider login URL with next param", () => {
    mockRouter.setCurrentUrl("/login?next=%2Fdashboard");
    render(
      <TestApp>
        <LoginPage />
      </TestApp>,
    );

    const link = screen.getByRole("link", { name: /sign in with/i });
    expect(link).toHaveAttribute(
      "href",
      `${WHO_PROVIDER.loginUrl}?next=%2Fdashboard`,
    );
  });

  it("SSO link drops an unsafe next param", () => {
    mockRouter.setCurrentUrl("/login?next=https%3A%2F%2Fevil.com");
    render(
      <TestApp>
        <LoginPage />
      </TestApp>,
    );

    const link = screen.getByRole("link", { name: /sign in with/i });
    expect(link).toHaveAttribute("href", `${WHO_PROVIDER.loginUrl}?next=%2F`);
  });
});

describe("LoginPage: Mixed mode (password + SSO)", () => {
  beforeEach(() => {
    mockRouter.setCurrentUrl("/");
    useSignupPageQueryMock.mockReturnValue({
      data: {
        config: {
          allowSelfRegistration: false,
          passwordLoginEnabled: true,
          oidcProviders: [WHO_PROVIDER],
        },
      },
      loading: false,
    });
  });

  afterEach(() => {
    useSignupPageQueryMock.mockReturnValue(DEFAULT_CONFIG);
  });

  it("shows the password form, the or divider, and the SSO button", () => {
    render(
      <TestApp>
        <LoginPage />
      </TestApp>,
    );

    expect(screen.getByTestId("email")).toBeInTheDocument();
    expect(screen.getByTestId("password")).toBeInTheDocument();
    expect(screen.getByText("or")).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: /sign in with/i }),
    ).toBeInTheDocument();
  });
});

describe("LoginPage: SSO error banner", () => {
  beforeEach(() => {
    useSignupPageQueryMock.mockReturnValue({
      data: {
        config: {
          allowSelfRegistration: false,
          passwordLoginEnabled: false,
          oidcProviders: [WHO_PROVIDER],
        },
      },
      loading: false,
    });
  });

  afterEach(() => {
    useSignupPageQueryMock.mockReturnValue(DEFAULT_CONFIG);
  });

  it("shows the banner when sso_error is in the URL", () => {
    mockRouter.setCurrentUrl("/login?sso_error=not_allowed");
    render(
      <TestApp>
        <LoginPage />
      </TestApp>,
    );

    expect(screen.getByTestId("sso-error")).toHaveTextContent(
      "You are not allowed to sign in with this account. Please contact your administrator.",
    );
  });

  it("strips sso_error from the URL but keeps the banner and other params", async () => {
    mockRouter.setCurrentUrl("/login?next=%2Fdashboard&sso_error=not_allowed");
    render(
      <TestApp>
        <LoginPage />
      </TestApp>,
    );

    await waitFor(() => {
      expect(mockRouter.query).not.toHaveProperty("sso_error");
    });
    expect(mockRouter.query).toHaveProperty("next", "/dashboard");
    expect(screen.getByTestId("sso-error")).toBeInTheDocument();
  });

  it("does not show the banner without the sso_error param", () => {
    mockRouter.setCurrentUrl("/login");
    render(
      <TestApp>
        <LoginPage />
      </TestApp>,
    );

    expect(screen.queryByTestId("sso-error")).not.toBeInTheDocument();
  });
});

describe("LoginPage: With Two Factor Authentication", () => {
  beforeEach(() => {
    mockRouter.setCurrentUrl("/");
    useLoginMutationMock.mockImplementation(useLoginMutation);
  });

  it("asks for a token after a login attempt", async () => {
    const doLogin = jest.fn(() => ({
      data: {
        login: { success: false, errors: ["OTP_REQUIRED"] },
      },
    }));
    useLoginMutationMock.mockReturnValue([doLogin]);
    expect(doLogin).not.toHaveBeenCalled();
    const user = userEvent.setup();
    const [EMAIL, PWD] = ["root@openhexa.org", "pA$$W0rd"];

    render(
      <TestApp me={{ hasTwoFactorEnabled: true }}>
        <LoginPage />
      </TestApp>,
    );

    const emailInput = screen.getByTestId("email");
    const passwordInput = screen.getByTestId("password");
    const submitBtn = screen.getByRole("button", { name: "Sign in" });
    await user.type(emailInput, EMAIL);
    await user.type(passwordInput, PWD);
    await user.click(submitBtn);
    expect(doLogin).toHaveBeenCalled();

    const message = await screen.findByText(
      "Enter the OTP code you received in your mailbox.",
    );
    expect(message).toBeInTheDocument();

    const tokenInput = screen.getByTestId("token");
    expect(tokenInput).toBeInTheDocument();
    await user.type(tokenInput, "121212");
    await user.click(submitBtn);

    expect(doLogin).toHaveBeenLastCalledWith({
      variables: {
        input: {
          email: EMAIL,
          password: PWD,
          token: "121212",
        },
      },
    });
  });

  it("tells when a new code could not be sent", async () => {
    jest.useFakeTimers();
    const doLogin = jest
      .fn()
      .mockResolvedValueOnce({
        data: { login: { success: false, errors: ["OTP_REQUIRED"] } },
      })
      .mockRejectedValueOnce(new Error("SMTP error"));
    useLoginMutationMock.mockReturnValue([doLogin]);
    const user = userEvent.setup({ advanceTimers: jest.advanceTimersByTime });
    render(
      <TestApp>
        <LoginPage />
      </TestApp>,
    );
    await user.type(screen.getByTestId("email"), "root@openhexa.org");
    await user.type(screen.getByTestId("password"), "pA$$W0rd");
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    expect(
      await screen.findByRole("button", { name: /send a new code in/i }),
    ).toBeDisabled();

    act(() => jest.advanceTimersByTime(60_000));
    await user.click(screen.getByRole("button", { name: "Send a new code" }));

    expect(await screen.findByTestId("error")).toHaveTextContent(
      "We could not send you a code. Please try again.",
    );
    jest.useRealTimers();
  });
});

const GOOGLE_PROVIDER = {
  id: "google",
  displayName: "Google",
  loginUrl: "http://localhost:8000/accounts/oidc/google/login/",
};

describe("LoginPage: Google provider", () => {
  afterEach(() => {
    useSignupPageQueryMock.mockReturnValue(DEFAULT_CONFIG);
  });

  it("shows the Google logo on the Google button only", () => {
    mockRouter.setCurrentUrl("/");
    useSignupPageQueryMock.mockReturnValue({
      data: {
        config: {
          allowSelfRegistration: false,
          passwordLoginEnabled: true,
          oidcProviders: [GOOGLE_PROVIDER, WHO_PROVIDER],
        },
      },
      loading: false,
    });
    render(
      <TestApp>
        <LoginPage />
      </TestApp>,
    );

    const [googleLink, whoLink] = screen.getAllByRole("link", {
      name: /sign in with/i,
    });
    expect(googleLink.getAttribute("href")).toContain(GOOGLE_PROVIDER.loginUrl);
    expect(whoLink.getAttribute("href")).toContain(WHO_PROVIDER.loginUrl);
    expect(
      googleLink.querySelector("[data-testid='google-icon']"),
    ).not.toBeNull();
    expect(whoLink.querySelector("[data-testid='google-icon']")).toBeNull();
  });
});

describe("LoginPage: two-factor step after an SSO login", () => {
  const challengeMock = {
    request: { query: GenerateChallengeDocument },
    result: { data: { generateChallenge: { success: true, errors: null } } },
  };

  const verifyMock = (token: string, success: boolean) => ({
    request: {
      query: VerifyTwoFactorLoginDocument,
      variables: { input: { token } },
    },
    result: {
      data: {
        verifyTwoFactorLogin: {
          success,
          errors: success ? [] : ["INVALID_OTP"],
        },
      },
    },
  });

  beforeEach(() => {
    mockRouter.setCurrentUrl("/login?next=%2Fworkspaces");
    useSignupPageQueryMock.mockReturnValue({
      data: {
        config: {
          allowSelfRegistration: true,
          passwordLoginEnabled: true,
          oidcProviders: [GOOGLE_PROVIDER],
        },
        me: { twoFactorPending: true, hasTwoFactorEnabled: true },
      },
      loading: false,
    });
  });

  afterEach(() => {
    useSignupPageQueryMock.mockReturnValue(DEFAULT_CONFIG);
  });

  it("reads the pending 2FA state from the server, never from the cache", () => {
    render(
      <TestApp mocks={[challengeMock]}>
        <LoginPage />
      </TestApp>,
    );

    expect(useSignupPageQueryMock).toHaveBeenCalledWith(
      expect.objectContaining({ fetchPolicy: "network-only" }),
    );
  });

  it("shows only the code form", () => {
    render(
      <TestApp mocks={[challengeMock]}>
        <LoginPage />
      </TestApp>,
    );

    expect(screen.getByTestId("two-factor-login-form")).toBeInTheDocument();
    expect(screen.queryByTestId("email")).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /sign in with/i })).toBeNull();
    expect(screen.queryByText("Sign up")).toBeNull();
  });

  it("redirects to next once the code is accepted", async () => {
    const pushSpy = jest.spyOn(router, "push");
    const user = userEvent.setup();
    render(
      <TestApp mocks={[challengeMock, verifyMock("123456", true)]}>
        <LoginPage />
      </TestApp>,
    );

    await user.type(screen.getByTestId("token"), "123456");
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    await waitFor(() => expect(pushSpy).toHaveBeenCalledWith("/workspaces"));
  });

  it("shows an error when the code is wrong", async () => {
    const pushSpy = jest.spyOn(router, "push");
    const user = userEvent.setup();
    render(
      <TestApp mocks={[challengeMock, verifyMock("000000", false)]}>
        <LoginPage />
      </TestApp>,
    );

    await user.type(screen.getByTestId("token"), "000000");
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByTestId("error")).toHaveTextContent(
      "Invalid token",
    );
    expect(pushSpy).not.toHaveBeenCalled();
  });
});

describe("LoginPage: password login of a user who must set up 2FA", () => {
  const signupPageMock = (twoFactorPending: boolean) => ({
    request: { query: SignupPageDocument },
    result: {
      data: {
        config: {
          allowSelfRegistration: false,
          passwordLoginEnabled: true,
          oidcProviders: [],
        },
        me: { twoFactorPending, hasTwoFactorEnabled: false },
      },
    },
  });

  afterEach(() => {
    useSignupPageQueryMock.mockReturnValue(DEFAULT_CONFIG);
  });

  it("shows the setup form instead of leaving the page", async () => {
    mockRouter.setCurrentUrl("/login?next=%2Fworkspaces");
    const pushSpy = jest.spyOn(router, "push");
    pushSpy.mockClear();
    const { useLoginMutation } = jest.requireActual(
      "identity/graphql/mutations.generated",
    );
    useLoginMutationMock.mockImplementation(useLoginMutation);
    const { useSignupPageQuery } = jest.requireActual(
      "identity/graphql/queries.generated",
    );
    useSignupPageQueryMock.mockReset();
    useSignupPageQueryMock.mockImplementation(useSignupPageQuery);
    const user = userEvent.setup();
    const [EMAIL, PWD] = ["root@openhexa.org", "pA$$W0rd"];
    render(
      <TestApp
        mocks={[
          signupPageMock(false),
          {
            request: {
              query: LoginDocument,
              variables: { input: { email: EMAIL, password: PWD } },
            },
            result: { data: { login: { success: true, errors: [] } } },
          },
          signupPageMock(true),
          {
            request: { query: EnableTwoFactorDocument },
            result: {
              data: {
                enableTwoFactor: { success: true, verified: false, errors: [] },
              },
            },
          },
        ]}
      >
        <LoginPage />
      </TestApp>,
    );

    await user.type(await screen.findByTestId("email"), EMAIL);
    await user.type(screen.getByTestId("password"), PWD);
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    expect(
      await screen.findByText(/your account requires two-factor/i),
    ).toBeInTheDocument();
    expect(pushSpy).not.toHaveBeenCalled();
  });
});
