import { createGetServerSideProps } from "core/helpers/page";

jest.mock("identity/helpers/auth", () => ({
  getMe: jest.fn(async () => ({ user: null, features: [] })),
}));
jest.mock("next-i18next/serverSideTranslations", () => ({
  serverSideTranslations: jest.fn(async () => ({})),
}));
jest.mock("core/helpers/apollo", () => ({
  getApolloClient: jest.fn(() => ({})),
  addApolloState: jest.fn(() => ({ props: {} })),
}));

const runWithCookies = async (cookie: string) => {
  const getServerSideProps = createGetServerSideProps({});
  const result: any = await getServerSideProps({
    req: { headers: { cookie } },
    resolvedUrl: "/workspaces",
  } as any);
  return result.props.cookieHeader as string;
};

describe("createGetServerSideProps", () => {
  it("does not expose the session or CSRF cookies to the page props", async () => {
    const cookieHeader = await runWithCookies(
      "sessionid=secret-session; csrftoken=secret-csrf; sessionid_demo=other-secret",
    );

    expect(cookieHeader).not.toContain("secret");
  });

  it("keeps the cookies the client reads while rendering", async () => {
    const cookieHeader = await runWithCookies(
      "sessionid=secret; sidebar-open=true; workspaces-view=grid; panel__workspaces_left=%7B%22size%22%3A300%7D",
    );

    expect(cookieHeader).toBe(
      "sidebar-open=true; workspaces-view=grid; panel__workspaces_left=%7B%22size%22%3A300%7D",
    );
  });

  it("returns an empty header when no cookie was sent", async () => {
    expect(await runWithCookies("")).toBe("");
  });
});
