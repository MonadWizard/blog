"""Run: python3 .claude/skills/topic/test_journey_tool.py"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import journey_tool as jt  # noqa: E402

GOOD = "## রিয়েল-লাইফ উদাহরণ\n\n" + "ক" * 3000


def step(path, label="Module 1 · What", text=GOOD):
    return {"levelPath": path, "levelTitle": label, "title": "t", "description": text, "markers": []}


def tree(*extra):
    return [step("0"), step("1.0"), step("2.0.0"), step("3.0.0.0"), *extra]


def errors(steps, tags=()):
    return jt.check({"tags": list(tags), "steps": steps}, {"Redis"})


class Paths(unittest.TestCase):
    def test_complete_tree_has_no_errors(self):
        self.assertEqual(errors(tree()), [])

    def test_step_whose_parent_is_missing(self):
        self.assertEqual(errors(tree(step("3.0.1.0"))), ["3.0.1.0: parent 2.0.1 is missing"])

    def test_path_whose_first_number_is_not_its_depth(self):
        self.assertEqual(errors(tree(step("3.0.1"), step("x"))),
                         ["3.0.1: malformed levelPath", "x: malformed levelPath"])

    def test_same_path_twice(self):
        self.assertEqual(errors(tree(step("3.0.0.0"))), ["3.0.0.0: used 2 times"])

    def test_page_order_differs_from_menu_order(self):
        self.assertEqual(errors([step("0"), step("1.1"), step("1.0")]),
                         ["1.0: out of order, must come before 1.1"])

    def test_ten_sorts_after_nine(self):
        self.assertEqual(errors([step("0"), *(step(f"1.{i}") for i in range(11))]), [])

class Content(unittest.TestCase):
    def test_empty_step(self):
        self.assertIn("2.0.1: empty", errors(tree(step("2.0.1", text=" "))))

    def test_short_lesson(self):
        text = "## রিয়েল-লাইফ উদাহরণ\n\nছোট"
        self.assertEqual(errors(tree(step("3.0.0.1", text=text))),
                         [f"3.0.0.1: lesson has {len(text)} characters, needs 3000"])

    def test_phase_intro_lab_exam_and_corner_case_may_be_short(self):
        lab = step("3.0.0.1", "Module 1 · Do (ল্যাব)", "```bash\nls\n```")
        exam = step("3.0.0.2", "Module 1 · পরীক্ষা", "ছোট")
        corner = step("3.0.0.3", "Module 1 · কর্নার কেস", "ছোট")
        gate = step("3.0.0.4", "Module 1 · চেকপয়েন্ট", "ছোট")
        self.assertEqual(errors(tree(lab, exam, corner, gate, step("1.1", text="ছোট"))), [])

    def test_lesson_without_real_life_heading(self):
        text = "রিয়েল-লাইফ কথাটা শুধু লেখায় আছে, heading নেই " + "ক" * 3000
        self.assertEqual(errors(tree(step("3.0.0.1", text=text))),
                         ["3.0.0.1: lesson has no রিয়েল-লাইফ heading"])

    def test_both_unicode_spellings_of_yya_are_accepted(self):
        one, two = "\u09df", "\u09af\u09bc"  # same letter on screen
        for yya in (one, two):
            lesson = step("3.0.0.1", text=f"## রি{yya}েল-লাইফ উদাহরণ\n\n" + "ক" * 3000)
            gate = step("3.0.0.2", f"Module 1 · চেকপ{yya}েন্ট", "ছোট")
            self.assertEqual(errors(tree(lesson, gate)), [])

    def test_lab_without_code(self):
        lab = step("3.0.0.1", "Module 1 · Do (ল্যাব)", "নিজে চালিয়ে দেখুন")
        self.assertEqual(errors(tree(lab)), ["3.0.0.1: lab has no code block"])

    def test_unclosed_code_block(self):
        self.assertEqual(errors(tree(step("2.0.1", text="```bash\nls\n"))),
                         ["2.0.1: unclosed code block"])

    def test_shorter_fence_inside_a_longer_one_does_not_close_it(self):
        self.assertEqual(errors(tree(step("2.0.1", text="````md\n```bash\nls\n```\n````\n"))), [])

    def test_raw_html_outside_code(self):
        self.assertEqual(errors(tree(step("2.0.1", text="দেখুন <script> ট্যাগ"))),
                         ["2.0.1: raw HTML outside code: <script>"])

    def test_generic_type_in_prose_would_vanish_from_the_page(self):
        self.assertEqual(errors(tree(step("2.0.1", text="একটা List<String> নিন"))),
                         ["2.0.1: raw HTML outside code: <String>"])

    def test_html_in_code_comparisons_and_links_are_fine(self):
        text = "`<script>` আর a < b, b > a, <https://redis.io>\n\n```html\n<b>x</b>\n```\n"
        self.assertEqual(errors(tree(step("2.0.1", text=text))), [])

    def test_mermaid_block(self):
        self.assertEqual(errors(tree(step("2.0.1", text="```mermaid\ngraph TD\n```\n"))),
                         ["2.0.1: Mermaid is not drawn on this site, use a text diagram"])

class Tags(unittest.TestCase):
    def test_unknown_tag(self):
        self.assertEqual(errors(tree(), tags=["Redis", "redis"]), ["tag 'redis' is not in src/content/tags"])

class Fill(unittest.TestCase):
    def outline(self):
        return {"steps": [step("0", text="আগের লেখা"), step("1.0", text=""), step("1.1", text="")]}

    def test_each_section_goes_to_its_step(self):
        j = self.outline()
        jt.fill(j, "@@ 1.0\n\nএক\n\n@@ -1,3 +1,3 @@\n\n@@ 1.1\nদুই\n")
        self.assertEqual([s["description"] for s in j["steps"]],
                         ["আগের লেখা", "এক\n\n@@ -1,3 +1,3 @@", "দুই"])

    def test_refuses_to_overwrite_and_changes_nothing(self):
        j = self.outline()
        with self.assertRaisesRegex(ValueError, "already written: 0"):
            jt.fill(j, "@@ 1.0\nএক\n@@ 0\nনতুন\n")
        self.assertEqual(j, self.outline())

    def test_refuses_a_path_the_outline_does_not_have(self):
        j = self.outline()
        with self.assertRaisesRegex(ValueError, "not in the outline: 1.9"):
            jt.fill(j, "@@ 1.0\nএক\n@@ 1.9\nনেই\n")
        self.assertEqual(j, self.outline())

    def test_refuses_the_same_path_twice(self):
        with self.assertRaisesRegex(ValueError, "given twice: 1.0"):
            jt.fill(self.outline(), "@@ 1.0\nএক\n@@ 1.0\nদুই\n")

    def test_refuses_a_file_with_no_sections(self):
        with self.assertRaisesRegex(ValueError, "no '@@ <levelPath>' sections"):
            jt.fill(self.outline(), "শুধু লেখা")

    def test_replace_allows_overwriting(self):
        j = self.outline()
        jt.fill(j, "@@ 0\nনতুন\n", replace=True)
        self.assertEqual(j["steps"][0]["description"], "নতুন")

class CommandLine(unittest.TestCase):
    def run_tool(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = jt.main([str(a) for a in args])
        return code, out.getvalue()

    def test_fill_then_todo_then_check(self):
        with tempfile.TemporaryDirectory() as d:
            journey, module = Path(d, "x.json"), Path(d, "m.md")
            journey.write_text(json.dumps({"tags": [], "steps": [step("0", text=""), step("1.0", text="")]}))
            module.write_text("@@ 0\nশুরু\n")

            self.assertEqual(self.run_tool("fill", journey, module), (0, "filled 1, still empty 1 of 2\n"))
            saved = journey.read_text()
            self.assertIn('"description": "শুরু"', saved)  # readable Bangla, like the other journeys
            self.assertTrue(saved.endswith("}\n"))
            self.assertEqual(self.run_tool("todo", journey),
                             (0, "still empty 1 of 2\n1.0 | Module 1 · What | t\n"))
            self.assertEqual(self.run_tool("check", journey), (1, "1.0: empty\n"))

            module.write_text("@@ 1.0\nশেষ\n")
            self.run_tool("fill", journey, module)
            self.assertEqual(self.run_tool("check", journey), (0, "OK: 2 steps\n"))

    def test_refused_fill_leaves_the_file_alone(self):
        with tempfile.TemporaryDirectory() as d:
            journey, module = Path(d, "x.json"), Path(d, "m.md")
            journey.write_text(json.dumps({"tags": [], "steps": [step("0", text="আছে")]}))
            module.write_text("@@ 0\nনতুন\n")
            before = journey.read_text()
            self.assertEqual(self.run_tool("fill", journey, module),
                             (1, "refused, nothing saved: already written: 0\n"))
            self.assertEqual(journey.read_text(), before)


if __name__ == "__main__":
    unittest.main()
