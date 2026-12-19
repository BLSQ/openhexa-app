import { render } from "@testing-library/react";
import { MDXEditor } from "@mdxeditor/editor";
import MarkdownEditor from "./MarkdownEditor";

jest.unmock("core/components/MarkdownEditor/MarkdownEditor");

jest.mock("@mdxeditor/editor", () => {
  const plugin = () => () => ({});
  return new Proxy(
    { __esModule: true, MDXEditor: jest.fn(() => null) },
    {
      get: (target: Record<string | symbol, unknown>, key) =>
        key in target ? target[key] : plugin,
    },
  );
});
jest.mock("@mdxeditor/editor/style.css", () => ({}));

const MDXEditorMock = MDXEditor as unknown as jest.Mock;

describe("MarkdownEditor", () => {
  it("suppresses raw HTML processing so stored HTML is never rendered as live DOM", () => {
    render(
      <MarkdownEditor
        markdown={'<iframe srcdoc="<script>alert(1)</script>"></iframe>'}
      />,
    );

    expect(MDXEditorMock).toHaveBeenCalled();
    expect(MDXEditorMock.mock.lastCall[0].suppressHtmlProcessing).toBe(true);
  });

  it("does not let callers re-enable raw HTML processing", () => {
    render(<MarkdownEditor markdown="hello" suppressHtmlProcessing={false} />);

    expect(MDXEditorMock.mock.lastCall[0].suppressHtmlProcessing).toBe(true);
  });
});
