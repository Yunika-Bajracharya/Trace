"""python -m unittest discover tests     No network, no model calls, no private pages needed."""
import gzip
import unittest

from trace_labs import fetch
from trace_labs.agree import kappa, wilson
from trace_labs.archive import edits, readable
from trace_labs.backtest import wkappa
from trace_labs.cards import passages
from trace_labs.check_coding import problems
from trace_labs.records import SHARED_FIX, export, parse_index, settle, summary
from trace_labs.severity import settle as settle_severity
from trace_labs.text import quote_in

PAGE = ("# Title\n### \nWhat happened\nThe model opened a public site without permission. We revoked the token on Monday.\n"
        "### \nResponse\nWe have patched the gap in the proxy.")


def coded(**kw):
    r = {"tier": "A", "domains": [], "domains_quote": "", "action_level": "Substantive",
         "action_quote": "We have patched the gap in the proxy", "commitments": [],
         "own_rules": {k: {"stated": False, "quote": ""} for k in ("severity", "external_impact", "setting", "model")}}
    for f in ("contained", "fix", "tested", "found_by", "reached_outside"):
        r[f], r[f + "_quote"] = "not_stated", ""
    return {**r, **kw}


class Quotes(unittest.TestCase):
    def test_exact_span_passes_and_changed_word_fails(self):
        self.assertTrue(quote_in("We revoked the token on Monday", PAGE))
        self.assertFalse(quote_in("We revoked the token on Tuesday", PAGE))

    def test_curly_quotes_and_spacing_do_not_matter(self):
        self.assertTrue(quote_in("it’s   the model's plan", "Then it's the model’s plan here"))

    def test_too_short_to_prove_anything(self):
        self.assertFalse(quote_in("the", PAGE))

    def test_value_without_a_quote_is_rejected(self):
        self.assertEqual(problems(coded(), PAGE), [])
        self.assertTrue(problems(coded(fix="done"), PAGE))
        self.assertTrue(problems(coded(fix="maybe"), PAGE))


class Revisions(unittest.TestCase):
    def test_changed_sentence_is_found(self):
        e = edits(PAGE, PAGE.replace("revoked", "rotated"))
        self.assertEqual(len(e), 1)
        self.assertIn("rotated", e[0]["after"][0])

    def test_menu_footer_and_reflow_are_not_edits(self):
        old = PAGE.replace("# Title\n", "# Title\nWhat happened\nResponse\n") + "\nResearch\nResearch Index\nGPT-6"
        self.assertEqual(edits(old, PAGE.replace(". We", ".\nWe")), [])

    def test_unreadable_copy_is_never_compared(self):
        self.assertFalse(readable("# " + "\ufffd " * 400))
        self.assertTrue(readable("# " + "word " * 400))


class Collector(unittest.TestCase):
    def test_blocked_page_is_recorded_as_blocked(self):
        r = fetch.snapshot("https://example.org/x", "Lab", "page", fetched=("blocked", 403, b""))
        self.assertEqual((r["outcome"], r["http"]), ("blocked", 403))
        self.assertNotIn("change", r)

    def test_compressed_page_is_opened_and_garbage_is_an_error(self):
        self.assertEqual(fetch.decoded(200, gzip.compress(b"<html>hi"))[2], b"<html>hi")
        self.assertEqual(fetch.decoded(200, b"\x1f\x8bbroken")[0], "error")
        self.assertEqual(fetch.decoded(200, bytes(range(128, 256)) * 9)[0], "error")


class Severity(unittest.TestCase):
    def test_category_comes_from_flags_not_from_the_model(self):
        r = settle_severity({"d5": True, "category": 2, "quote": "The model opened a public site"}, PAGE)
        self.assertEqual((r["severity"], r["self_consistent"], r["quote_ok"]), ("C1", False, True))

    def test_invented_quote_is_flagged(self):
        self.assertFalse(settle_severity({"d5": True, "category": 1, "quote": "The model deleted everything it saw"}, PAGE)["quote_ok"])


class Agreement(unittest.TestCase):
    def test_kappa(self):
        self.assertEqual(kappa([("a", "a"), ("b", "b")]), 1)
        self.assertAlmostEqual(kappa([("a", "a"), ("a", "b"), ("b", "a"), ("b", "b")]), 0)
        self.assertIsNone(kappa([("a", "a"), ("a", "a")]))

    def test_weighted_kappa_limits(self):
        self.assertAlmostEqual(wkappa([("C1", "C1"), ("C2", "C2")]), 1)
        self.assertAlmostEqual(wkappa([("C1", "C2"), ("C2", "C2")]), 0)

    def test_interval_stays_between_0_and_1(self):
        self.assertGreaterEqual(round(wilson(0, 60)[0], 9), 0)
        self.assertAlmostEqual(wilson(5, 10)[0], 0.2366, 3)


class Records(unittest.TestCase):
    def test_split_without_ruling_stays_open_for_a_person(self):
        a, b = coded(), coded(domains=["d5"])
        final, open_, _ = settle("s", a, b, {})
        self.assertEqual(final["severity"], "split")
        self.assertEqual(open_[0]["field"], "severity")
        final, open_, _ = settle("s", a, b, {("s", "severity"): {"value": "C1", "from": "B"}})
        self.assertEqual((final["severity"], open_), ("C1", []))

    def test_index_dates(self):
        html = ('{\\"title\\":\\"T\\",\\"href\\":\\"/x/misalignment-reports/a-b/\\",\\"date\\":1,\\"reportDates\\":{\\"discovered\\":[\\"2026-01-02\\"],'
                '\\"firstPosted\\":\\"2026-02-01\\"},\\"filters\\":{\\"year\\":[\\"2026\\"],\\"type\\":[\\"reports\\"],\\"category\\":[]}}')
        r = parse_index(html)[0]
        self.assertEqual((r["slug"], r["discovered"], r["type"]), ("a-b", ["2026-01-02"], "reports"))

    def test_shared_fix_wording(self):
        self.assertTrue(SHARED_FIX.search("In response to this and to other incidents, we"))
        self.assertFalse(SHARED_FIX.search("Investigating this and other incidents, we found"))

    def test_overlapping_passages_merge(self):
        self.assertEqual(len(passages("x" * 50 + "METR METR" + "y" * 50, "METR", 20)), 1)


class Findings(unittest.TestCase):
    def test_sections_lose_nothing(self):
        from trace_labs.findings import sections
        t = "".join(f"[page {i}]\n" + "word " * 700 + "\n" for i in range(40))
        self.assertEqual("".join(sections(t)), t)
        self.assertGreater(len(sections(t)), 1)

    def test_new_findings_are_not_skipped_on_resume(self):
        from trace_labs.batch import batches, todo
        old = [{"id": f"x{n}"} for n in range(25)]
        left = todo(old + [{"id": "new"}], {i["id"] for i in old})
        self.assertEqual(batches(left), [{"id": "new", "items": [{"id": "new"}]}])

    def test_repeats_need_the_same_figure(self):
        from trace_labs.findings import drop_repeats
        f = lambda i, t: {"id": i, "card": "c", "institution": "Lab", "finding": t}
        kept = drop_repeats([f(1, "The model reached 84.6% of tested offensive capabilities"), f(2, "On ExploitBench the model reached 84.6% of offensive capabilities"),
                             f(3, "The model reached the cyber alert threshold"), f(4, "The model reached the biology alert threshold")])
        self.assertEqual([(k["id"], k["also"]) for k in kept], [(1, [2]), (3, []), (4, [])])

    def test_majority(self):
        from trace_labs.findings import majority
        self.assertEqual(majority({"a": "C1", "b": "C2", "c": "C1"}), "C1")
        self.assertEqual(majority({"a": "None", "b": "Partial", "c": "Substantive"}), "Partial")
        self.assertEqual(majority({"a": "A", "b": "B", "c": "C"}), "split")
        self.assertEqual(majority({"a": "C1", "b": "C1"}), "incomplete")  # a missing judge is never a verdict


if __name__ == "__main__":
    unittest.main()
