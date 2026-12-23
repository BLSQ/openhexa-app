import { getServerSideProps } from "pages/mcp/authorize";
import { getApolloClient } from "core/helpers/apollo";
import { getMe } from "identity/helpers/auth";

jest.mock("core/helpers/apollo", () => ({
  ...jest.requireActual("core/helpers/apollo"),
  __esModule: true,
  getApolloClient: jest.fn(),
  addApolloState: jest.fn(() => ({ props: {} })),
}));

jest.mock("identity/helpers/auth", () => ({
  ...jest.requireActual("identity/helpers/auth"),
  __esModule: true,
  getMe: jest.fn(),
}));

jest.mock("next-i18next/serverSideTranslations", () => ({
  serverSideTranslations: jest.fn().mockResolvedValue({}),
}));

const buildCtx = (scope?: string | string[]) =>
  ({
    params: {},
    query: { client_id: "some-client", ...(scope !== undefined && { scope }) },
    req: { headers: {}, cookies: {} },
    res: {},
    resolvedUrl: "/mcp/authorize",
  }) as any;

describe("MCP AuthorizePage getServerSideProps", () => {
  beforeEach(() => {
    jest.clearAllMocks();
    (getMe as jest.Mock).mockResolvedValue({
      user: { id: "user-1" },
      features: [],
    });
    (getApolloClient as jest.Mock).mockReturnValue({
      query: jest.fn().mockResolvedValue({
        data: {
          mcpAuthorizationRequest: {
            clientName: "Claude",
            tools: [],
            connection: null,
          },
          organizations: [],
          workspaces: { items: [] },
        },
      }),
    });
  });

  it("shows the consent screen for the MCP scope", async () => {
    const result: any = await getServerSideProps(buildCtx("openhexa:mcp"));

    expect(result.notFound).toBeUndefined();
    expect(result.props.params.scope).toBe("openhexa:mcp");
  });

  it.each([
    ["the git scope", "openhexa:git"],
    ["the git scope next to the MCP one", "openhexa:mcp openhexa:git"],
    ["a repeated scope", ["openhexa:mcp", "openhexa:git"]],
    ["no scope", undefined],
  ])("refuses %s, which the screen does not show", async (_, scope) => {
    const result: any = await getServerSideProps(buildCtx(scope));

    expect(result.notFound).toBe(true);
  });
});
