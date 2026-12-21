import { expect, test } from "../fixtures/disposableWorkspace";
import { graphql, MutationResult } from "../helpers/graphql";

// HTML in a description is shown by the editor as text, not rendered.
const HTML_DESCRIPTION = [
  "Before the HTML",
  '<iframe srcdoc="<script>parent.__markdownXss = true</script>"></iframe>',
  // <img> tags go through their own path in the editor's image plugin.
  '<img src="x" onerror="window.__markdownXss = true">',
  "After the HTML",
].join("\n\n");

test.describe("Markdown editor", () => {
  // A workspace of its own: a description cannot be emptied once set, so the
  // shared one could not be put back as it was.
  test("shows raw HTML in the workspace description as text, without running it", async ({
    page,
    disposableWorkspace,
  }) => {
    const slug = await disposableWorkspace.create();
    await page.goto(`/workspaces/${slug}/`);
    const { updateWorkspace } = await graphql<{
      updateWorkspace: MutationResult;
    }>(
      page,
      `
        mutation ($input: UpdateWorkspaceInput!) {
          updateWorkspace(input: $input) {
            success
            errors
          }
        }
      `,
      { input: { slug, description: HTML_DESCRIPTION } },
    );
    expect(updateWorkspace.errors).toEqual([]);

    await page.reload();
    await page.getByRole("button", { name: "Edit", exact: true }).click();

    const editor = page.getByRole("textbox", { name: "editable markdown" });
    // The text after the HTML proves the whole description was loaded: an
    // editor that stops at the first tag would drop the rest on the next save.
    await expect(editor).toContainText("After the HTML");
    await expect(editor).toContainText("<iframe");
    await expect(editor).toContainText("<img");
    await expect(page.locator("iframe[srcdoc]")).toHaveCount(0);
    expect(
      await page.evaluate(
        () => (window as { __markdownXss?: boolean }).__markdownXss,
      ),
    ).toBeUndefined();
  });
});
