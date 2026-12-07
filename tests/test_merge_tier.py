"""Tests for scripts/merge_tier.py — PR merge-tier classifier (CI-GATES)."""
import json

from scripts import merge_tier as mt


class TestPathTier:
    def test_auto_paths(self):
        for p in [".session/SPRINT.md", "planning/x.md", "knowledge/a/b.md", "README.md",
                  "tests/test_x.py", "scripts/analyze_signals.py", "dashboard/app.py"]:
            assert mt.path_tier(p)[0] == "auto", p

    def test_watched_paths(self):
        for p in ["docs/index.html", "docs/sw.js", "worker/src/index.js"]:
            assert mt.path_tier(p)[0] == "watched", p

    def test_owner_paths(self):
        for p in ["CLAUDE.md", "AGENTS.md", ".claude/rules/x.md", ".github/workflows/collect.yml",
                  "data/picks/display_methodology.json", "scripts/collect_picks.py",
                  "scripts/pick_status.py", "worker-positions/src/advance.js",
                  "worker-cron/src/routing.js", "requirements.txt", "scripts/generate_ai.py",
                  "tests/fixtures/data_contract/picks_columns.json", "scripts/merge_tier.py",
                  "knowledge/alpha-study-working-agreement.md"]:
            assert mt.path_tier(p)[0] == "owner", p

    def test_specific_owner_rule_beats_broad_auto_rule(self):
        # knowledge/* is auto, but the alpha working agreement is the owner's
        assert mt.path_tier("knowledge/swing-style-rulings.md")[0] == "owner"
        # tests/* is auto, but the data contract fixture is owner
        assert mt.path_tier("tests/fixtures/data_contract/x.json")[0] == "owner"

    def test_unknown_path_is_owner(self):
        tier, reason = mt.path_tier("some/new/thing.py")
        assert tier == "owner" and "deny by default" in reason


class TestResult:
    def test_highest_tier_wins(self):
        r = mt.Result()
        r.add("a", "auto", "x")
        r.add("b", "owner", "y")
        r.add("c", "watched", "z")
        assert r.tier == "owner"


DIFF = """\
diff --git a/f b/f
--- a/f
+++ b/f
@@ -3,2 +3,3 @@
-old three
-old four
+new three
+new four
+new five
"""


def test_changed_lines():
    old, new, removed, added = mt.changed_lines(DIFF)
    assert old == [3, 4] and new == [3, 4, 5]
    assert removed == ["old three", "old four"] and added[-1] == "new five"


SRC = "\n".join([
    "const FOCUS_W_GROUP = 0.2;",      # 1
    "function renderChart(x) {",      # 2
    "  return x;",                    # 3
    "}",                              # 4
    "function computeFocusScores(r) {",  # 5
    "  return r * FOCUS_W_GROUP;",    # 6
    "}",                              # 7
])


class TestIndexHtml:
    def test_enclosing_functions(self):
        assert mt.enclosing_functions(SRC, [3]) == {"renderChart"}
        assert mt.enclosing_functions(SRC, [6]) == {"computeFocusScores"}
        assert mt.enclosing_functions(SRC, [1]) == set()

    def test_display_only_change_is_not_owner(self):
        diff = "@@ -3 +3 @@\n-  return x;\n+  return x + 1;\n"
        assert mt.classify_index_html(diff, SRC, SRC, {"FOCUS_W_GROUP"}) == []

    def test_focus_function_change_is_owner(self):
        diff = "@@ -6 +6 @@\n-  return r * FOCUS_W_GROUP;\n+  return r * 2;\n"
        out = mt.classify_index_html(diff, SRC, SRC, {"FOCUS_W_GROUP"})
        assert out and out[0][0] == "owner" and "computeFocusScores" in out[0][1]

    def test_threshold_constant_change_is_owner(self):
        diff = "@@ -1 +1 @@\n-const FOCUS_W_GROUP = 0.2;\n+const FOCUS_W_GROUP = 0.3;\n"
        out = mt.classify_index_html(diff, SRC, SRC, {"FOCUS_W_GROUP"})
        assert any("FOCUS_W_GROUP" in r for _, r in out)

    def test_non_threshold_constant_is_not_owner(self):
        diff = "@@ -1 +1 @@\n-const TV_CHART_HEIGHT = 600;\n+const TV_CHART_HEIGHT = 640;\n"
        assert mt.classify_index_html(diff, SRC, SRC, {"FOCUS_W_GROUP"}) == []

    def test_threshold_table_parse(self):
        doc = "| `A_ONE` / `B_TWO` | `0.6` | uses `NOT_THIS` |\n| other |"
        assert mt.threshold_constants(doc) == {"A_ONE", "B_TWO"}


class TestReleases:
    base = json.dumps({"releases": [{"version": "1", "tag": "feature"}]})

    def test_fix_release_ok(self):
        head = json.dumps({"releases": [{"version": "2", "tag": "fix"}, {"version": "1", "tag": "feature"}]})
        assert mt.classify_releases(self.base, head) == []

    def test_feature_release_is_owner(self):
        head = json.dumps({"releases": [{"version": "2", "tag": "improvement"}, {"version": "1"}]})
        assert mt.classify_releases(self.base, head)[0][0] == "owner"

    def test_bad_json_is_owner(self):
        assert mt.classify_releases(self.base, "{nope")[0][0] == "owner"


class TestTestDiff:
    def test_new_test_ok(self):
        diff = "@@ -0,0 +1,2 @@\n+def test_new():\n+    assert 1 == 1\n"
        assert mt.classify_test_diff("tests/t.py", diff, "A") == []

    def test_removed_assert_is_owner(self):
        diff = "@@ -1,2 +1,1 @@\n-    assert x == 1\n-    assert y == 2\n+    assert x == 1\n"
        assert ("owner", "removes assertions") in mt.classify_test_diff("tests/t.py", diff, "M")

    def test_removed_test_is_owner(self):
        diff = "@@ -1,2 +0,0 @@\n-def test_old():\n-    pass\n"
        assert ("owner", "removes tests") in mt.classify_test_diff("tests/t.py", diff, "M")

    def test_added_skip_is_owner(self):
        diff = "@@ -1 +1,2 @@\n+@pytest.mark.skip\n def test_x():\n"
        assert ("owner", "adds a test skip") in mt.classify_test_diff("tests/t.py", diff, "M")

    def test_tool_availability_skip_ok(self):
        diff = '@@ -1 +1,2 @@\n+pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="x")\n'
        assert mt.classify_test_diff("tests/t.py", diff, "M") == []

    def test_deleted_file_is_owner(self):
        assert mt.classify_test_diff("tests/t.py", "", "D")[0][0] == "owner"


def test_rules_doc_rewording_is_owner():
    diff = "@@ -1 +1 @@\n-Never run collect.py in cloud.\n+Run collect.py anywhere.\n"
    assert mt.classify_rules_doc(diff)[0][0] == "owner"
    assert mt.classify_rules_doc("@@ -1 +1 @@\n-| `X` | 1 |\n+| `X` | 2 |\n") == []


def test_markdown_lists_reasons():
    r = mt.Result()
    r.add("scripts/pick_status.py", "owner", "10:05/3:30 status rules")
    md = mt.to_markdown(r)
    assert mt.MARKER in md and "Merge tier: owner" in md and "pick_status.py" in md
