"""python -m unittest discover tests     No network, no model calls, no private pages needed."""
import contextlib
import gzip
import json
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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


class Scope(unittest.TestCase):
    def test_product_cards_are_marked_and_left_out(self):
        from trace_labs.cards import PRODUCT
        for slug in ("chatgpt-images-2-6", "sound", "gpt-live-1-2", "csam-image-classifier", "expanding-dots-to-chatgpt-plus"):
            self.assertTrue(PRODUCT.search(slug), slug)
        for slug in ("gpt-6-astra", "gpt-ada", "gpt-6-2-cyber", "claude-opus-5-6", "gemini-4-neon"):
            self.assertFalse(PRODUCT.search(slug), slug)

    def test_a_card_we_already_have_is_not_added_again(self):
        """A link that differs only by http/https, www or a -system-card ending is the same card."""
        from trace_labs.cards import as_date, same_page, slug_of
        self.assertEqual(same_page("http://anthropic.com/x"), same_page("https://www.anthropic.com/x/"))
        self.assertEqual(slug_of("https://www.anthropic.com/claude-opus-9-system-card"), "claude-opus-9")
        self.assertEqual((as_date("September 2026"), as_date("2026-09-03")), ("2026-09", "2026-09-03"))

    def test_cards_filter_by_scope_and_lab(self):
        import json
        import tempfile
        from pathlib import Path

        from trace_labs import findings as F
        rows = [{"id": "a", "lab": "OpenAI", "date": "2026-09-01", "url": "u", "scope": "frontier"},
                {"id": "b", "lab": "OpenAI", "date": "2026-09-01", "url": "u", "scope": "product"},
                {"id": "c", "lab": "Meta", "date": "2026-09-01", "url": "u", "scope": "frontier"},
                {"id": "d", "lab": "OpenAI", "date": "2026-01-01", "url": "u"}]  # no scope: counted as frontier
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "cards.json"
            p.write_text(json.dumps(rows))
            old, F.CARDS = F.CARDS, p
            try:
                self.assertEqual([c["id"] for c in F.cards()], ["a", "c", "d"])
                self.assertEqual([c["id"] for c in F.cards("2026-08-29", "OpenAI")], ["a"])
            finally:
                F.CARDS = old

    def test_a_card_dated_by_month_alone_is_not_dropped(self):
        """Anthropic dates its cards "January 2026". Against the full cutoff that reads as older than 2026."""
        from trace_labs import cards as C
        page = b'<p>Test Model</p><p>January 2026</p><a href="https://x.test/test-model-system-card">'
        with patch.object(C, "get", lambda u, t: ("ok", 200, page)), contextlib.redirect_stdout(io.StringIO()):
            got = C.find("Anthropic", write=False)
        self.assertEqual([(c["id"], c["date"]) for c in got], [("test-model", "2026-01")])

    def test_compute_line_never_guesses(self):
        from trace_labs.models import over_line
        self.assertIs(over_line("9.4e+26"), True)
        self.assertIs(over_line("5e24"), False)
        self.assertEqual(over_line(""), "unknown")

    def test_human_tier(self):
        from trace_labs.backtest import human_tier
        self.assertEqual(human_tier({"Action Trackable?": "yes", "Eval? (trackable)": "yes"}), "A")
        self.assertEqual(human_tier({"Action Trackable?": "no", "Eval? (trackable)": "yes"}), "B")
        self.assertEqual(human_tier({"Action Trackable?": "", "Eval? (trackable)": "no"}), "C")


class Pipeline(unittest.TestCase):
    def test_each_step_labels_the_findings_its_file_is_named_for(self):
        """The outside steps must get outside findings and the own steps own ones: mixing them is silent and wrong."""
        from trace_labs import pipeline
        rows = [{"id": "1", "lab": "OpenAI", "own": False}, {"id": "2", "lab": "OpenAI", "own": True}, {"id": "3", "lab": "Meta", "own": False}]
        with patch("trace_labs.findings.load", lambda since="": rows):
            self.assertEqual(len(pipeline.LABEL), 4)
            for name, who, out, _, _ in pipeline.LABEL:
                self.assertTrue(out.endswith("_" + who) and who in name, name)
                self.assertEqual([f["id"] for f in pipeline.to_label("OpenAI", "", who)], ["2"] if who == "own" else ["1"], name)

    def run_with(self, find, errors=0, since=None):
        """One run with every outside call replaced. Returns what each step was given, and the number of problems."""
        from trace_labs import pipeline
        cards, seen = [], {}
        finding = {"id": "1", "lab": "OpenAI", "own": False}
        with tempfile.TemporaryDirectory() as d, patch.dict("os.environ", {"TRACE_LLM_KEY": "x"}), \
                patch("trace_labs.findings.OUT", Path(d)), patch("trace_labs.findings.cards", lambda since="", lab="": list(cards)), \
                patch("trace_labs.findings.load", lambda since="": [finding] if "read" in seen else []), \
                patch("trace_labs.findings.extract", lambda since, r, w, lab: seen.update(read=(len(cards), lab))), \
                patch("trace_labs.findings.build_free", lambda since: seen.update(build=since)), \
                patch.object(pipeline, "missing_text", lambda c: []), patch.object(pipeline, "find", lambda lab: find(cards)), \
                patch.object(pipeline, "download", lambda c: seen.update(download=len(c)) or []), \
                patch.object(pipeline, "later", lambda lab: seen.update(later=lab) or 0), \
                patch.object(pipeline, "later_build", lambda: seen.update(later_build=True)), \
                patch.object(pipeline, "run_free", lambda j, n, fs, out, w, s: seen.update({out.name: len(fs)}) or errors), \
                contextlib.redirect_stdout(io.StringIO()):
            return seen, pipeline.run("OpenAI", since or pipeline.CUTOFF)

    def test_a_new_card_is_read_and_labelled_in_the_same_run(self):
        seen, problems = self.run_with(lambda cards: cards.append({"id": "new"}))
        self.assertEqual((seen["download"], seen["read"], seen["fsev_outside"], seen["fresp_outside"], problems), (1, (1, "OpenAI"), 1, 1, 0))

    def test_failures_are_counted_and_do_not_stop_the_run(self):
        def broken(cards):
            raise SystemExit("index not readable")
        seen, problems = self.run_with(broken, errors=3)
        self.assertEqual(problems, 5)  # the find step and the four labelling steps
        self.assertIn("read", seen)

    def test_the_records_cover_the_whole_scope_whatever_date_the_run_is_given(self):
        """A later date must only narrow which cards are read. The record is shared with every other lab,
        so building it from that date would drop their findings out of the file and off the dashboard."""
        from trace_labs import pipeline
        seen, _ = self.run_with(lambda cards: None, since="2026-08-29")
        self.assertEqual(seen["build"], pipeline.CUTOFF)

    def test_later_documents_are_searched_in_the_same_run(self):
        """Left as a separate command it never ran, so a lab's later answer never reached the records."""
        seen, _ = self.run_with(lambda cards: None)
        self.assertEqual((seen.get("later"), seen.get("later_build")), ("OpenAI", True))


class Review(unittest.TestCase):
    """The human review step: a person's call sticks, and two people disagreeing keeps the finding open."""

    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        out = Path(self.d.name)
        rows = [{"id": "A", "card": "c", "lab": "OpenAI", "url": "u", "institution": "UK AISI", "own": False, "access": "", "domains": [],
                 "models": ["M"], "finding": "f", "quote": "q", "date": "2026-09-01", "area": "Cyber",
                 "codes": {"severity": "C1", "tier": "A", "action_level": "split", "fix_tested": "not_stated"},
                 "severity_split": True, "votes": {"severity": {"a:free": "C1", "b:free": "C2"},
                                                   "action_level": {"a:free": "None", "b:free": "Partial"}},
                 "provisional": True, "human_reviewed": False}]
        (out / "card_findings.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
        self.patches = [patch("trace_labs.review.OUT", out), patch("trace_labs.review.RECORDS", out / "card_findings.jsonl"),
                        patch("trace_labs.review.DECISIONS", out / "human_review.jsonl")]
        for p in self.patches:
            p.start()
            self.addCleanup(p.stop)
        self.out = out

    def file(self, who, **fields):
        p = self.out / f"{who}.json"
        p.write_text(json.dumps({"by": who, "decisions": [{"id": "A", "field": k, "value": v, "by": who} for k, v in fields.items()]}))
        return str(p)

    def test_both_fields_of_a_finding_are_flagged(self):
        from trace_labs import review
        self.assertEqual([(r["id"], r["field"]) for r in review.pending()], [("A", "severity"), ("A", "action_level")])

    def test_one_person_is_used_but_two_must_agree_to_settle(self):
        from trace_labs import review
        with contextlib.redirect_stdout(io.StringIO()):
            review.apply([self.file("ana", severity="C2", action_level="Partial")])
            r = review.load()[0]
            self.assertEqual((r["codes"]["severity"], r["codes"]["action_level"], r["human_reviewed"]), ("C2", "Partial", False))
            self.assertEqual(len(review.pending()), 2)  # still waiting for the second person
            review.apply([self.file("bo", severity="C2", action_level="Partial")])
        self.assertTrue(review.load()[0]["human_reviewed"])
        self.assertEqual(review.pending(), [])

    def test_two_people_disagreeing_keeps_it_open(self):
        from trace_labs import review
        with contextlib.redirect_stdout(io.StringIO()):
            review.apply([self.file("ana", severity="C2"), self.file("bo", severity="C1")])
        r = review.load()[0]
        self.assertFalse(r["human_reviewed"])
        self.assertEqual(r["human"]["severity"]["by"], ["ana", "bo"])
        self.assertFalse(r["human"]["severity"]["agreed"])
        self.assertEqual(r["codes"]["severity"], "C1")  # the model label is left as it was, not overwritten

    def test_a_decision_on_a_finding_we_do_not_have_is_refused(self):
        from trace_labs import review
        p = self.out / "bad.json"
        p.write_text(json.dumps({"by": "ana", "decisions": [{"id": "NOPE", "field": "severity", "value": "C1", "by": "ana"}]}))
        with self.assertRaises(SystemExit), contextlib.redirect_stdout(io.StringIO()):
            review.apply([str(p)])


class LaterResponses(unittest.TestCase):
    def test_a_finding_is_searched_again_when_a_newer_card_appears(self):
        """A run resumes by skipping ids it has already answered, so the id has to change when the lab
        publishes another document; otherwise the first search is the only one a finding ever gets."""
        from trace_labs import trace as T
        row = {"id": "CARD-1", "lab": "OpenAI", "own": False, "institution": "UK AISI", "models": ["M"], "url": "u",
               "date": "2026-03-01", "finding": "f", "quote": "q", "area": "Cyber", "codes": {"severity": "C1"}}

        def searched(docs):
            class Fake:  # stands in for the BM25 index: every document counts as a match
                def __init__(s, lab, since=""):
                    s.date_of = docs

                def top(s, *a, **k):
                    return [(f"{c}:0", "text") for c in docs]
            with tempfile.TemporaryDirectory() as d:
                (Path(d) / "data/records").mkdir(parents=True)
                (Path(d) / "data/records/card_findings.jsonl").write_text(json.dumps(row) + "\n")
                with patch.object(T, "ROOT", Path(d)), patch.object(T, "Index", Fake), contextlib.redirect_stdout(io.StringIO()):
                    return [i["id"] for i in T.card_items("OpenAI")]

        self.assertEqual(searched({"sep": "2026-09-01"}), ["CARD-1@2026-09-01"])
        self.assertEqual(searched({"sep": "2026-09-01", "nov": "2026-11-01"}), ["CARD-1@2026-11-01"])

    def runs(self, *jobs):
        """Run the last pipeline step once per job, as GitHub does: a clean machine holding one lab's card text.
        A job is (lab, cards, passage the judges cite); passage None means the judges fail."""
        from trace_labs import trace as T
        cards = [{"id": "oa", "lab": "OpenAI", "date": "2026-05-01"}, {"id": "oa-2", "lab": "OpenAI", "date": "2026-09-01"},
                 {"id": "an", "lab": "Anthropic", "date": "2026-06"}]
        rows = [{"id": i, "lab": lab, "own": False, "institution": "Tester", "models": "M", "date": "2026-02-01", "finding": "alpha beta",
                 "quote": "alpha", "area": "Cyber", "url": "u", "codes": {"severity": "C1"}} for i, lab in (("A", "OpenAI"), ("B", "Anthropic"))]
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "data/records").mkdir(parents=True)
            (root / "runs").mkdir()
            (root / "data/records/card_findings.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
            for n, (lab, here, passage) in enumerate(jobs):
                (root / f"cards{n}").mkdir()
                for c in here:
                    (root / f"cards{n}/{c}.txt").write_text("alpha beta gamma")

                def judge(model, f):
                    if passage is None:
                        raise ValueError("no answer")
                    return {"id": f["id"], "judge": model, "action_level": "Partial", "passage": passage, "quote": "q", "reason": "r", "attribution": "a"}
                with patch.object(T, "ROOT", root), patch.object(T, "RUNS", root / "runs"), patch.object(T, "DIR", root / f"cards{n}"), \
                        patch.object(T, "cards", lambda since="": cards), patch.object(T, "check", judge), contextlib.redirect_stdout(io.StringIO()):
                    T.later(lab)
                    T.later_build()
            return {r["id"]: r["response_date"] for r in json.loads((root / "data/records/later_responses.json").read_text())}

    def test_one_labs_run_keeps_what_was_found_for_another(self):
        self.assertEqual(self.runs(("OpenAI", ["oa", "oa-2"], "oa:0"), ("Anthropic", ["an"], "an:0")), {"A": "2026-05-01", "B": "2026-06"})

    def test_a_failed_search_leaves_the_last_answer_standing(self):
        self.assertEqual(self.runs(("OpenAI", ["oa"], "oa:0"), ("OpenAI", ["oa", "oa-2"], None)), {"A": "2026-05-01"})

    def test_a_response_is_dated_however_the_judge_writes_the_passage(self):
        for passage, date in (("oa:0", "2026-05-01"), ("[oa:0]", "2026-05-01"), (["oa:0"], "2026-05-01"), ("oa-2:250", "2026-09-01"),
                              (3, "2026-09-01"), ("made-up:0", "2026-09-01")):  # no usable citation: the newest document searched
            self.assertEqual(self.runs(("OpenAI", ["oa", "oa-2"], passage)), {"A": date}, passage)

    def test_a_response_can_only_come_from_a_later_document(self):
        """Without the date filter a finding matches its own card and looks answered by itself."""
        from trace_labs.trace import Index
        ix = Index.__new__(Index)
        ix.docs = [("old:0", "jailbreak safeguard failed"), ("new:0", "jailbreak safeguard fixed")]
        ix.when = ["2026-03-01", "2026-09-01"]
        from collections import Counter
        from trace_labs.trace import words
        ix.tf = [Counter(words(t)) for _, t in ix.docs]
        ix.df = Counter(x for t in ix.tf for x in t)
        ix.avg = sum(sum(t.values()) for t in ix.tf) / 2
        self.assertEqual([d[0] for d in ix.top("jailbreak safeguard", "")], ["old:0", "new:0"])
        self.assertEqual([d[0] for d in ix.top("jailbreak safeguard", "", after="2026-03-01")], ["new:0"])
        self.assertEqual(ix.top("jailbreak safeguard", "", after="2026-12-01"), [])

