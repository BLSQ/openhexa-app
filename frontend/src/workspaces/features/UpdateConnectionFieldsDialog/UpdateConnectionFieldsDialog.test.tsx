import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { TestApp } from "core/helpers/testutils";
import { ConnectionType, UpdateConnectionError } from "graphql/types";
import {
  useTestConnectionMutation,
  useUpdateConnectionMutation,
} from "workspaces/graphql/mutations.generated";
import UpdateConnectionFieldsDialog from "./UpdateConnectionFieldsDialog";

jest.mock("workspaces/graphql/mutations.generated", () => ({
  __esModule: true,
  ...jest.requireActual("workspaces/graphql/mutations.generated"),
  useUpdateConnectionMutation: jest.fn(),
  useTestConnectionMutation: jest.fn(() => [jest.fn()]),
}));

const DHIS2_CONNECTION = {
  id: "1",
  name: "DHIS2",
  type: ConnectionType.Dhis2,
  fields: [
    { code: "url", value: "https://dhis2.org", secret: false },
    { code: "username", value: "admin", secret: false },
    { code: "password", value: "district", secret: true },
  ],
};

const mockUpdate = (result: { success: boolean; errors: string[] }) => {
  const updateConnection = jest
    .fn()
    .mockResolvedValue({ data: { updateConnection: result } });
  (useUpdateConnectionMutation as jest.Mock).mockReturnValue([
    updateConnection,
  ]);
  return updateConnection;
};

describe("UpdateConnectionFieldsDialog", () => {
  const onClose = jest.fn();

  afterEach(() => onClose.mockReset());

  it("keeps the stored secret when its input is left empty", async () => {
    const updateConnection = mockUpdate({ success: true, errors: [] });
    const user = userEvent.setup();
    render(
      <TestApp>
        <UpdateConnectionFieldsDialog
          open
          onClose={onClose}
          connection={DHIS2_CONNECTION}
        />
      </TestApp>,
    );

    const password = screen.getByRole("textbox", { name: "Password" });
    expect(password).toHaveValue("");
    expect(password).not.toBeRequired();

    await user.click(screen.getByRole("button", { name: "Save" }));

    expect(updateConnection).toHaveBeenCalledWith({
      variables: {
        input: {
          id: "1",
          fields: [
            { code: "url", value: "https://dhis2.org", secret: false },
            { code: "username", value: "admin", secret: false },
            { code: "password", value: null, secret: true },
          ],
        },
      },
    });
    expect(onClose).toHaveBeenCalled();
  });

  it("tests unsaved values against the stored secret", async () => {
    mockUpdate({ success: true, errors: [] });
    const testConnection = jest.fn().mockResolvedValue({
      data: { testConnection: { success: true, errors: null } },
    });
    (useTestConnectionMutation as jest.Mock).mockReturnValue([testConnection]);
    const user = userEvent.setup();
    render(
      <TestApp>
        <UpdateConnectionFieldsDialog
          open
          onClose={onClose}
          connection={DHIS2_CONNECTION}
        />
      </TestApp>,
    );

    await user.type(screen.getByRole("textbox", { name: "Username" }), "2");
    await user.click(screen.getByTestId("test-connection"));

    expect(testConnection).toHaveBeenCalledWith({
      variables: {
        input: expect.objectContaining({
          connectionId: "1",
          type: ConnectionType.Dhis2,
          fields: [
            { code: "url", value: "https://dhis2.org", secret: false },
            { code: "username", value: "admin2", secret: false },
            { code: "password", value: null, secret: true },
          ],
        }),
      },
    });
    expect(
      await screen.findByText("Connection successful!"),
    ).toBeInTheDocument();
  });

  it("asks for a value when a stored secret becomes plain", async () => {
    mockUpdate({
      success: false,
      errors: [UpdateConnectionError.SecretValueRequired],
    });
    const user = userEvent.setup();
    render(
      <TestApp>
        <UpdateConnectionFieldsDialog
          open
          onClose={onClose}
          connection={{
            ...DHIS2_CONNECTION,
            type: ConnectionType.Custom,
            fields: [{ code: "token", value: "stored-token", secret: true }],
          }}
        />
      </TestApp>,
    );

    expect(screen.getByRole("textbox", { name: "Field value" })).toHaveValue(
      "",
    );
    expect(
      screen.getByRole("textbox", { name: "Field value" }),
    ).not.toBeRequired();
    await user.click(screen.getByRole("checkbox"));
    expect(screen.getByRole("textbox", { name: "Field value" })).toBeRequired();

    await user.type(screen.getByRole("textbox", { name: "Field value" }), "x");
    await user.click(screen.getByRole("button", { name: "Save" }));

    expect(
      await screen.findByText(/^Enter the secret values again/),
    ).toBeInTheDocument();
    expect(onClose).not.toHaveBeenCalled();
  });
});
