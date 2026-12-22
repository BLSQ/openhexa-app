import dotenv from "dotenv";
import path from "node:path";

// Loaded here rather than in playwright.config.ts: imports are hoisted, so the
// constants below would otherwise be evaluated before the .env file was read.
dotenv.config({ path: path.join(__dirname, "..", ".env") });

export const STORAGE_STATE = path.join(__dirname, "..", ".auth", "user.json");
export const OUTSIDER_STORAGE_STATE = path.join(
  __dirname,
  "..",
  ".auth",
  "outsider.json",
);

export const BASE_URL =
  process.env.E2E_BASE_URL ?? "https://app.demo.openhexa.org";

function required(name: string): string {
  const value = process.env[name];
  if (!value) {
    throw new Error(
      `Missing ${name}. Copy e2e/.env.example to e2e/.env and fill it in, or export it in your shell.`,
    );
  }
  return value;
}

function flag(name: string): boolean {
  const value = process.env[name];
  if (value === undefined || value === "" || value === "true") {
    return true;
  }
  if (value === "false") {
    return false;
  }
  throw new Error(`${name} must be true or false, not "${value}".`);
}

/**
 * What the environment under test is set up with. Everything defaults to true,
 * which is the demo environment; a deployment without one of these says so,
 * and the tests that need it are skipped. They are declared rather than
 * detected so that a feature going missing where it is expected fails.
 */
export const features = {
  /** `ALLOW_SELF_REGISTRATION`: the login page links to sign-up. */
  selfRegistration: flag("E2E_SERVER_CONFIGURATION_SELF_REGISTRATION_ENABLED"),
  /** The assistant is enabled in the organization's settings. */
  ai: flag("E2E_SERVER_CONFIGURATION_AI_ENABLED"),
  /** The frontend has a `CONSOLE_URL` for Usage & Limits to link to. */
  subscription: flag("E2E_SERVER_CONFIGURATION_SUBSCRIPTION_CONSOLE_ENABLED"),
};

export const credentials = {
  get email() {
    return required("E2E_EMAIL");
  },
  get password() {
    return required("E2E_PASSWORD");
  },
};

/**
 * An optional second account that is signed in but has no access to the test
 * workspace: not a member of it, and not an admin or owner of its organization,
 * which would grant access to every workspace in it. The tests that need it
 * are skipped when it is not configured.
 */
export const outsiderCredentials =
  process.env.E2E_OUTSIDER_EMAIL && process.env.E2E_OUTSIDER_PASSWORD
    ? {
        email: process.env.E2E_OUTSIDER_EMAIL,
        password: process.env.E2E_OUTSIDER_PASSWORD,
      }
    : null;

/**
 * A mailbox the suite can read: a Mailgun receiving domain that stores every
 * message sent to it, queried with a read-only account key. Only the key is
 * secret; the domain and API host are the ones set up for the suite. Tests
 * that read email are skipped when the key is not set.
 */
/**
 * The domain of the mailboxes the suite owns. Addresses on it can be invited even
 * where the environment only lets in some email domains (SIGNUP_ALLOWED_EMAIL_DOMAINS),
 * and reading what they receive needs the Mailgun key below.
 */
export const mailDomain = process.env.E2E_MAIL_DOMAIN ?? "e2e-testing.openhexa.org";

export const mailgun = process.env.E2E_MAILGUN_API_KEY
  ? {
      apiKey: process.env.E2E_MAILGUN_API_KEY,
      apiBase: process.env.E2E_MAILGUN_API_BASE ?? "https://api.eu.mailgun.net",
      domain: mailDomain,
      /**
       * A permanent account on the mailbox domain, member of the test workspace,
       * that pipeline run reports are sent to. The suite never signs in as it,
       * and picks it as a recipient by the display name it registered with.
       */
      reportRecipient:
        process.env.E2E_RECIPIENT_EMAIL ??
        `pipeline-reports@${mailDomain}`,
      reportRecipientName: process.env.E2E_RECIPIENT_NAME ?? "Pipeline Reports",
    }
  : null;

/**
 * Whether the outsider's address is on the mailbox domain, so that the mail
 * the app sends that account can be read back. The checks on it are left out
 * otherwise.
 */
export const outsiderInboxIsReadable =
  !!mailgun &&
  !!outsiderCredentials?.email
    .toLowerCase()
    .endsWith(`@${mailgun.domain.toLowerCase()}`);

/**
 * The organization the suite navigates. It is a dedicated, otherwise-unused
 * organization on the target environment, so its name and short name are stable
 * enough to assert on.
 */
export const organization = {
  id: process.env.E2E_ORGANIZATION_ID ?? "9c0eda6f-5450-4167-be64-e4decbf4da46",
  name: process.env.E2E_ORGANIZATION_NAME ?? "Playwright Integration Testing",
  shortName: process.env.E2E_ORGANIZATION_SHORT_NAME ?? "PIT",
};

/**
 * A dedicated, otherwise-empty workspace. The feature tests create and remove
 * their own resources inside it, so it is expected to be left empty.
 */
export const workspace = {
  slug: process.env.E2E_WORKSPACE_SLUG ?? "playwright-ws",
  name: process.env.E2E_WORKSPACE_NAME ?? "Playwright WS",
};

export const workspacePaths = {
  home: `/workspaces/${workspace.slug}/`,
  files: `/workspaces/${workspace.slug}/files/`,
  datasets: `/workspaces/${workspace.slug}/datasets/`,
  connections: `/workspaces/${workspace.slug}/connections/`,
  pipelines: `/workspaces/${workspace.slug}/pipelines/`,
  webapps: `/workspaces/${workspace.slug}/webapps/`,
  dataStudio: `/workspaces/${workspace.slug}/data-studio/`,
  savedQueries: `/workspaces/${workspace.slug}/data-studio/queries/`,
  settings: `/workspaces/${workspace.slug}/settings/`,
};

export const organizationPaths = {
  workspaces: `/organizations/${organization.id}/`,
  members: `/organizations/${organization.id}/members/`,
  externalCollaborators: `/organizations/${organization.id}/external-collaborators/`,
  datasets: `/organizations/${organization.id}/datasets/`,
  settings: `/organizations/${organization.id}/settings/`,
};
