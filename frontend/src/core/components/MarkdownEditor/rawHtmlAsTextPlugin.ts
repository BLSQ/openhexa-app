import {
  addImportVisitor$,
  MdastImportVisitor,
  realmPlugin,
} from "@mdxeditor/editor";
import {
  $createParagraphNode,
  $createTextNode,
  $isElementNode,
  $isRootNode,
} from "lexical";
import type { Html } from "mdast";

/**
 * Shows raw HTML found in markdown as literal text, so it is never turned into DOM.
 *
 * With `suppressHtmlProcessing` the editor still parses HTML into `html` nodes but
 * has nothing to display most of them with, so it stops loading the document at the
 * first tag (and saving would drop the rest). It also takes priority over the image
 * plugin's handling of `<img>` tags, so no HTML reaches the DOM.
 */
const rawHtmlAsTextVisitor: MdastImportVisitor<Html> = {
  testNode: "html",
  priority: 100,
  visitNode({ mdastNode, lexicalParent }) {
    const text = $createTextNode(mdastNode.value);
    if ($isRootNode(lexicalParent)) {
      lexicalParent.append($createParagraphNode().append(text));
    } else if ($isElementNode(lexicalParent)) {
      lexicalParent.append(text);
    }
  },
};

export const rawHtmlAsTextPlugin = realmPlugin({
  init(realm) {
    realm.pubIn({ [addImportVisitor$]: rawHtmlAsTextVisitor });
  },
});
