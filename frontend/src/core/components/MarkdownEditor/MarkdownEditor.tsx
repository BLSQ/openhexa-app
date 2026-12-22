import {
  addSyntaxExtension$,
  BlockTypeSelect,
  BoldItalicUnderlineToggles,
  ChangeAdmonitionType,
  ChangeCodeMirrorLanguage,
  codeBlockPlugin,
  codeMirrorPlugin,
  CodeToggle,
  ConditionalContents,
  diffSourcePlugin,
  DiffSourceToggleWrapper,
  EditorInFocus,
  headingsPlugin,
  imagePlugin,
  InsertCodeBlock,
  InsertImage,
  InsertThematicBreak,
  linkDialogPlugin,
  linkPlugin,
  listsPlugin,
  ListsToggle,
  markdownShortcutPlugin,
  MDXEditor,
  MDXEditorProps,
  quotePlugin,
  realmPlugin,
  Separator,
  StrikeThroughSupSubToggles,
  thematicBreakPlugin,
  toolbarPlugin,
  UndoRedo,
} from "@mdxeditor/editor";
import "@mdxeditor/editor/style.css";
import clsx from "clsx";
import MarkdownContent from "../MarkdownContent";
import styles from "./MarkdownEditor.module.css";
import { useMemo } from "react";

const CODE_BLOCK_LANGUAGES: Record<string, string> = {
  python: "Python",
  js: "JavaScript",
  css: "CSS",
  json: "JSON",
  txt: "text",
};

function normalizeCodeBlockLanguages(markdown: string): string {
  return markdown.replace(/```(\w+)/g, (match, lang) => {
    if (lang.toLowerCase() in CODE_BLOCK_LANGUAGES) {
      return match;
    }
    return "```txt";
  });
}

/**
 * Makes the markdown parser read HTML as plain text, as MDXEditor's own `mdxMd`
 * extension does. `suppressHtmlProcessing` alone still yields HTML nodes, which
 * the editor stops loading at and the image plugin handles on its own.
 */
const disableRawHtmlPlugin = realmPlugin({
  init: (realm) =>
    realm.pubIn({
      [addSyntaxExtension$]: { disable: { null: ["htmlFlow", "htmlText"] } },
    }),
});

export type MarkdownEditorProps = MDXEditorProps & {
  sm?: boolean;
  id?: string;
};

function whenInAdmonition(editorInFocus: EditorInFocus | null) {
  const node = editorInFocus?.rootNode;
  if (!node || node.getType() !== "directive") {
    return false;
  }

  return true;
}

const MarkdownEditor = ({
  className,
  markdown,
  id,
  sm,
  readOnly,
  ...delegated
}: MarkdownEditorProps) => {
  const normalizedMarkdown = useMemo(
    () => normalizeCodeBlockLanguages(markdown),
    [markdown],
  );

  const plugins = useMemo(() => {
    if (readOnly) return [];
    return [
      headingsPlugin(),
      quotePlugin(),
      listsPlugin(),
      codeBlockPlugin({ defaultCodeBlockLanguage: "txt" }),
      codeMirrorPlugin({
        codeBlockLanguages: CODE_BLOCK_LANGUAGES,
      }),
      diffSourcePlugin({
        diffMarkdown: normalizedMarkdown,
        viewMode: "rich-text",
        readOnlyDiff: true,
      }),
      thematicBreakPlugin(),
      linkPlugin(),
      linkDialogPlugin(),
      markdownShortcutPlugin(),
      imagePlugin({ disableImageResize: false }),
      disableRawHtmlPlugin(),
      toolbarPlugin({
        toolbarClassName: styles.toolbar,
        toolbarContents: () => (
          <DiffSourceToggleWrapper>
            <ConditionalContents
              options={[
                {
                  when: (editor) => editor?.editorType === "codeblock",
                  contents: () => <ChangeCodeMirrorLanguage />,
                },
                {
                  fallback: () => (
                    <>
                      <UndoRedo />
                      <Separator />
                      <BoldItalicUnderlineToggles />
                      <CodeToggle />
                      <Separator />
                      <StrikeThroughSupSubToggles />
                      <Separator />
                      <ListsToggle options={["bullet", "number"]} />
                      <Separator />
                      <ConditionalContents
                        options={[
                          {
                            when: whenInAdmonition,
                            contents: () => <ChangeAdmonitionType />,
                          },
                          { fallback: () => <BlockTypeSelect /> },
                        ]}
                      />
                      <Separator />
                      <InsertThematicBreak />
                      <Separator />
                      <InsertCodeBlock />
                      <InsertImage />
                    </>
                  ),
                },
              ]}
            />
          </DiffSourceToggleWrapper>
        ),
      }),
    ];
  }, [readOnly, normalizedMarkdown]);

  if (readOnly) {
    return (
      <div id={id} className={className}>
        <MarkdownContent sm={sm}>{markdown}</MarkdownContent>
      </div>
    );
  }

  return (
    <div
      id={id}
      className={clsx("rounded-md overflow-y-auto border border-gray-300", className)}
    >
      <MDXEditor
        data-testid="markdown-editor"
        markdown={normalizedMarkdown}
        contentEditableClassName={clsx(
          "max-w-none ring-none outline-none p-2",
          // Standard styles
          "prose prose-headings:font-medium prose-h1:font-medium",
          // Small styles
          sm && "prose-sm prose-h1:text-xl prose-h2:text-lg prose-h3:text-md prose-h2:mt-0",
          styles.editor,
        )}
        plugins={plugins}
        readOnly={readOnly}
        {...delegated}
        // Raw HTML in stored markdown would otherwise become live DOM (stored XSS).
        // Kept after the spread so callers cannot turn it back on.
        suppressHtmlProcessing
      />
    </div>
  );
};

export default MarkdownEditor;
