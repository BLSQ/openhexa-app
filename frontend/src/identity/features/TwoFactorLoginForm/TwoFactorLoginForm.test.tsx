import { useApolloClient } from "@apollo/client";
import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TestApp } from "core/helpers/testutils";
import {
  EnableTwoFactorDocument,
  GenerateChallengeDocument,
  VerifyDeviceDocument,
} from "identity/graphql/mutations.generated";
import { logout } from "identity/helpers/auth";
import mockRouter from "next-router-mock";
import TwoFactorLoginForm from "./TwoFactorLoginForm";

jest.mock("@apollo/client", () => ({
  ...jest.requireActual("@apollo/client"),
  useApolloClient: jest.fn(),
}));

jest.mock("identity/helpers/auth", () => ({
  logout: jest.fn(),
}));

describe("TwoFactorLoginForm", () => {
  it("logs out, then resets the cache so the login page stops showing the code form", async () => {
    const calls: string[] = [];
    (logout as jest.Mock).mockImplementation(async () => {
      calls.push("logout");
    });
    const resetStore = jest.fn(async () => {
      calls.push("resetStore");
    });
    (useApolloClient as jest.Mock).mockReturnValue({ resetStore });
    const user = userEvent.setup();

    render(
      <TestApp
        mocks={[
          {
            request: { query: GenerateChallengeDocument },
            result: {
              data: { generateChallenge: { success: true, errors: null } },
            },
          },
        ]}
      >
        <TwoFactorLoginForm />
      </TestApp>,
    );
    await user.click(
      screen.getByRole("button", { name: "Use another account" }),
    );

    await waitFor(() => expect(calls).toEqual(["logout", "resetStore"]));
  });

  it("enables 2FA with the emailed code when the user has to set it up", async () => {
    mockRouter.setCurrentUrl("/login?next=%2Fworkspaces");
    const user = userEvent.setup();

    render(
      <TestApp
        mocks={[
          {
            request: { query: EnableTwoFactorDocument },
            result: {
              data: {
                enableTwoFactor: { success: true, verified: false, errors: [] },
              },
            },
          },
          {
            request: {
              query: VerifyDeviceDocument,
              variables: { input: { token: "123456" } },
            },
            result: { data: { verifyDevice: { success: true, errors: [] } } },
          },
        ]}
      >
        <TwoFactorLoginForm isSetup />
      </TestApp>,
    );
    expect(
      screen.getByText(/your account requires two-factor authentication/i),
    ).toBeInTheDocument();
    await user.type(screen.getByTestId("token"), "123456");
    await user.click(screen.getByTestId("submit"));

    await waitFor(() => expect(mockRouter.asPath).toBe("/workspaces"));
  });

  it.each([
    {
      name: "setup, request failed",
      isSetup: true,
      query: EnableTwoFactorDocument,
      failure: { error: new Error("Network error") },
      success: {
        enableTwoFactor: { success: true, verified: false, errors: [] },
      },
    },
    {
      name: "login, code refused by the backend",
      isSetup: false,
      query: GenerateChallengeDocument,
      failure: {
        result: {
          data: {
            generateChallenge: { success: false, errors: ["CHALLENGE_ERROR"] },
          },
        },
      },
      success: { generateChallenge: { success: true, errors: null } },
    },
  ])(
    "shows that the code could not be sent and lets the user retry ($name)",
    async ({ isSetup, query, failure, success }) => {
      jest.useFakeTimers();
      const user = userEvent.setup({ advanceTimers: jest.advanceTimersByTime });
      render(
        <TestApp
          mocks={[
            { request: { query }, ...failure },
            { request: { query }, result: { data: success } },
          ]}
        >
          <TwoFactorLoginForm isSetup={isSetup} />
        </TestApp>,
      );

      expect(await screen.findByTestId("error")).toHaveTextContent(
        "We could not send you a code. Please try again.",
      );
      expect(
        screen.queryByText("Enter the OTP code you received in your mailbox."),
      ).not.toBeInTheDocument();
      expect(
        screen.getByRole("button", { name: /send a new code in/i }),
      ).toBeDisabled();

      act(() => jest.advanceTimersByTime(60_000));
      await user.click(screen.getByRole("button", { name: "Send a new code" }));

      await waitFor(() =>
        expect(screen.queryByTestId("error")).not.toBeInTheDocument(),
      );
      expect(
        screen.getByRole("button", { name: /send a new code in/i }),
      ).toBeDisabled();
      jest.useRealTimers();
    },
  );
});
