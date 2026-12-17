from hexa.assistant.instructions import (
    _PIPELINE_DOCS,
    _SQL_WIDGETS_DOC,
    _WEBAPP_DESIGN,
    _WEBAPP_FILES_DOC,
    PIPELINE_DOC_TOPICS,
    InstructionSet,
    get_instructions,
)
from hexa.core.test import TestCase
from hexa.mcp.docs import read_doc


class PipelineDocsInstructionsTest(TestCase):
    def test_required_topics_resolve_to_content(self):
        for name in PIPELINE_DOC_TOPICS:
            doc = read_doc(name)
            self.assertIsNotNone(doc, f"missing doc topic '{name}'")
            self.assertTrue(doc["content"].strip(), f"doc topic '{name}' is empty")

    def test_pipeline_docs_block_includes_each_topic(self):
        for name in PIPELINE_DOC_TOPICS:
            self.assertIn(read_doc(name)["content"], _PIPELINE_DOCS)

    def test_create_pipeline_instructions_include_docs(self):
        self.assertIn(_PIPELINE_DOCS, get_instructions(InstructionSet.CREATE_PIPELINE))

    def test_edit_pipeline_instructions_include_docs(self):
        self.assertIn(_PIPELINE_DOCS, get_instructions(InstructionSet.EDIT_PIPELINE))


class WebappDocsInstructionsTest(TestCase):
    def test_create_webapp_instructions_include_docs(self):
        self.assertIn(
            _WEBAPP_FILES_DOC, get_instructions(InstructionSet.CREATE_WEBAPPS)
        )

    def test_edit_webapp_instructions_include_docs(self):
        self.assertIn(_WEBAPP_FILES_DOC, get_instructions(InstructionSet.EDIT_WEBAPP))


class WebappDesignInstructionsTest(TestCase):
    def test_webapp_instructions_include_the_design_guidance(self):
        for instruction_set in (
            InstructionSet.CREATE_WEBAPPS,
            InstructionSet.EDIT_WEBAPP,
        ):
            self.assertIn(_WEBAPP_DESIGN, get_instructions(instruction_set))

    def test_only_webapp_instruction_sets_carry_the_design_guidance(self):
        for instruction_set in (
            InstructionSet.GENERAL,
            InstructionSet.CREATE_PIPELINE,
            InstructionSet.EDIT_PIPELINE,
            InstructionSet.GENERATE_SQL,
        ):
            self.assertNotIn(_WEBAPP_DESIGN, get_instructions(instruction_set))

    def test_edit_webapp_instructions_keep_the_existing_styles(self):
        self.assertIn(
            "Follow the app's existing styles",
            get_instructions(InstructionSet.EDIT_WEBAPP),
        )


class SqlWidgetsInstructionsTest(TestCase):
    def test_sql_widgets_doc_resolves_to_content(self):
        doc = read_doc("sql-widgets")
        self.assertIsNotNone(doc, "missing doc topic 'sql-widgets'")
        self.assertTrue(doc["content"].strip(), "doc topic 'sql-widgets' is empty")

    def test_generate_sql_instructions_include_the_conventions(self):
        instructions = get_instructions(InstructionSet.GENERATE_SQL)
        self.assertIn(_SQL_WIDGETS_DOC, instructions)
        for column in ("bar_label", "bar_quantity", "line_x", "pie_quantity"):
            self.assertIn(column, instructions)

    def test_only_generate_sql_carries_the_conventions(self):
        self.assertNotIn("bar_label", get_instructions(InstructionSet.GENERAL))


class WebappMapsInstructionsTest(TestCase):
    def test_webapp_instructions_point_at_the_tile_server(self):
        for instruction_set in (
            InstructionSet.CREATE_WEBAPPS,
            InstructionSet.EDIT_WEBAPP,
        ):
            instructions = get_instructions(instruction_set)
            self.assertIn("MapLibre", instructions)
            self.assertIn("https://martin.bluesquare.org/osm", instructions)
            self.assertIn("@protomaps/basemaps", instructions)
            self.assertIn('cache: "force-cache"', instructions)

    def test_only_webapp_instruction_sets_carry_the_map_guidance(self):
        for instruction_set in (
            InstructionSet.GENERAL,
            InstructionSet.CREATE_PIPELINE,
            InstructionSet.GENERATE_SQL,
        ):
            self.assertNotIn("martin.bluesquare.org", get_instructions(instruction_set))
