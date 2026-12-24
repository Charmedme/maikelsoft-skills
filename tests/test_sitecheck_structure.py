"""Tests for doc-site/scripts/sitecheck_structure.py: A38 (nav names, one main), A39 (copy buttons), A40 (the
overview of a section), A41 (the step label of a track), and A42 (the banner of an old build).
Each test breaks one part of the fixture site of _sitecheck_helpers.py.
Run: python3 -m unittest tests.test_sitecheck_structure
"""
import json

from _sitecheck_helpers import SiteTest, page

NAV = {"groups": [{"label": "Werk", "href": "/werk/", "small": False,
                   "links": [{"label": "Taken beheren", "link": "/taken/"}, {"label": "Over", "link": "/over/"}]}]}
CARD = '<li><a href="{href}"><span class="ds-overview__title">{label}</span><span class="ds-overview__text">{text}</span></a></li>'
STEP = '<p class="ds-track-step" data-ds-step="{v}">Stap {n} van {m}</p>'


class Structure(SiteTest):
    def found(self, rule):
        return [f for f in self.rules()[2] if f["rule"] == rule]

    def nav_json(self, data):
        (self.tmp / "src" / "nav.json").write_text(json.dumps(data), encoding="utf-8")

    def config(self, **keys):
        f = self.tmp / "sitecheck.json"
        f.write_text(json.dumps({**json.loads(f.read_text(encoding="utf-8")), **keys}), encoding="utf-8")

    def overview(self, cards):
        body = '<div class="ds-overview not-content"><ol class="ds-overview__list">' + "".join(cards) + "</ol></div>"
        html = page("/werk/", "Werk | Planbord", "Werk", "overview", body)
        (self.dist / "werk").mkdir()
        (self.dist / "werk" / "index.html").write_text(html, encoding="utf-8")

    def test_the_fixture_site_passes(self):
        self.assertEqual([f for f in self.rules()[2] if f["rule"] in ("A38", "A39", "A40", "A41", "A42")], [])

    def test_a38_two_navs_with_one_name_fail(self):
        self.edit("dist/over/index.html", "</main>", '<nav aria-label="Hoofdmenu"><a href="/">Start</a></nav></main>')
        found = self.found("A38")
        self.assertEqual(len(found), 1, found)
        self.assertIn("Hoofdmenu", found[0]["message"])

    def test_a38_a_nav_without_a_name_fails(self):
        self.edit("dist/over/index.html", "</main>", '<nav><a href="/">Start</a></nav></main>')
        self.assertIn("no accessible name", self.found("A38")[0]["message"])

    def test_a38_a_name_from_aria_labelledby_counts(self):
        self.edit("dist/over/index.html", "</main>", '<h2 id="x">Hoofdmenu</h2><nav aria-labelledby="x"><a href="/">S</a></nav></main>')
        self.assertIn("Hoofdmenu", self.found("A38")[0]["message"])

    def test_a38_the_two_page_navigations_of_starlight_count_as_one(self):
        toc = ('<nav aria-labelledby="starlight__on-this-page--mobile"><span id="starlight__on-this-page--mobile">Op deze '
               'pagina</span></nav><nav aria-labelledby="starlight__on-this-page"><h2 id="starlight__on-this-page">Op deze '
               'pagina</h2></nav><nav class="ds-outline" aria-label="Op deze pagina"><a href="#a">A</a></nav>')
        self.edit("dist/over/index.html", "</main>", toc + "</main>")
        self.assertEqual(self.found("A38"), [])

    def test_a38_a_second_main_fails_and_has_no_exclusion(self):
        self.edit("dist/over/index.html", "</main>", "</main><main><p>Nog een deel.</p></main>")
        self.config(exclude={"A38": ["/over/"]})
        self.assertIn("2 main elements", self.found("A38")[0]["message"])

    def test_a39_a_code_block_without_a_copy_button_fails(self):
        self.edit("dist/taken/index.html", '<div class="copy"><button type="button" title="Kopieer" data-code="curl">Kopieer</button></div>', "")
        self.assertIn("0 copy buttons", self.found("A39")[0]["message"])

    def test_a39_a_pre_outside_a_frame_fails(self):
        self.edit("dist/over/index.html", "</main>", "<pre><code>npm run build</code></pre></main>")
        self.assertEqual(len(self.found("A39")), 1)

    def test_a40_each_child_page_has_a_card_with_one_sentence(self):
        self.nav_json(NAV)
        self.overview([CARD.format(href="/taken/", label="Taken beheren", text="Je maakt een taak."),
                       CARD.format(href="/over/", label="Over", text="Je leest wie de eigenaar is.")])
        self.assertEqual(self.found("A40"), [])

    def test_a40_a_missing_card_fails(self):
        self.nav_json(NAV)
        self.overview([CARD.format(href="/taken/", label="Taken beheren", text="Je maakt een taak.")])
        self.assertIn("no card for the page /over/", self.found("A40")[0]["message"])

    def test_a40_a_card_of_two_sentences_or_without_text_fails(self):
        self.nav_json(NAV)
        self.overview([CARD.format(href="/taken/", label="Taken beheren", text="Je maakt een taak. Dan sleep je hem."),
                       '<li><a href="/over/"><span class="ds-overview__title">Over</span></a></li>'])
        msgs = [f["message"] for f in self.found("A40")]
        self.assertEqual(len(msgs), 2, msgs)
        self.assertTrue(any("more than one sentence" in m for m in msgs) and any("no description" in m for m in msgs))

    def test_a41_a_track_page_with_its_label_and_next_link_passes(self):
        self.nav_json({"tracks": {"/taken/": {"n": 1, "m": 2, "next": "/over/"}, "/over/": {"n": 2, "m": 2, "next": ""}}})
        self.edit("dist/taken/index.html", '<h1 id="_top">', STEP.format(v="1/2", n=1, m=2) + '<a href="/over/" rel="next">Over</a><h1 id="_top">')
        self.edit("dist/over/index.html", '<h1 id="_top">', STEP.format(v="2/2", n=2, m=2) + '<h1 id="_top">')
        self.assertEqual(self.found("A41"), [])

    def test_a41_a_track_page_without_the_label_or_the_next_link_fails(self):
        self.nav_json({"tracks": {"/taken/": {"n": 1, "m": 2, "next": "/over/"}, "/over/": {"n": 2, "m": 2, "next": ""}}})
        self.edit("dist/taken/index.html", '<h1 id="_top">', STEP.format(v="1/2", n=1, m=2) + '<h1 id="_top">')
        msgs = [f["message"] for f in self.found("A41")]
        self.assertEqual(len(msgs), 2, msgs)  # no next link on /taken/, no label on /over/
        self.assertTrue(any("no next link" in m for m in msgs) and any("step 2 of 2" in m for m in msgs))

    def test_a41_a_label_with_the_wrong_numbers_fails(self):
        self.nav_json({"tracks": {"/over/": {"n": 2, "m": 3, "next": ""}}})
        self.edit("dist/over/index.html", '<h1 id="_top">', STEP.format(v="1/3", n=1, m=3) + '<h1 id="_top">')
        self.assertEqual(len(self.found("A41")), 1)

    def test_a42_an_old_build_without_the_banner_fails(self):
        self.config(version={"version": "3.0", "latest_url": "https://docs.planbord.nl/"})
        self.assertEqual(len(self.found("A42")), 4)  # each page and the 404 page

    def test_a42_the_banner_with_a_link_to_the_newest_version_passes(self):
        self.config(version={"version": "3.0", "latest_url": "https://docs.planbord.nl/"})
        banner = '<p data-ds-version-banner role="note">Dit is versie 3.0. <a href="https://docs.planbord.nl/">Naar de nieuwste versie</a></p>'
        for rel in ("index.html", "taken/index.html", "over/index.html", "404.html"):
            self.edit("dist/" + rel, "<main", banner + "<main")
        self.edit("dist/over/index.html", 'href="https://docs.planbord.nl/"', 'href="https://docs.planbord.nl/v3/"')
        found = self.found("A42")
        self.assertEqual([f["file"] for f in found], ["over/index.html"], found)


if __name__ == "__main__":
    import unittest
    unittest.main()
