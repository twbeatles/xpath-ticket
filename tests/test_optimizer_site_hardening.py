# -*- coding: utf-8 -*-
"""Optimizer site hardening (2026-12 real-dump contracts) tests."""

from xpath_explorer.tools.optimizer import XPathOptimizer


def _generate(**kwargs):
    base = {
        "tag": "div",
        "id": "",
        "name": "",
        "class": "",
        "text": "",
        "attributes": {},
        "parent_tag": "",
        "parent_id": "",
        "parent_class": "",
        "index": 0,
        "original_xpath": "",
    }
    base.update(kwargs)
    return XPathOptimizer().generate_alternatives(base)


def test_hashed_class_uses_prefix_contains_only():
    alts = _generate(
        tag="circle",
        **{"class": "SeatMap_seatSvg__a1b2c3 js-seat"},
    )
    joined = "\n".join(a.xpath for a in alts)
    assert 'contains(@class, "SeatMap_seatSvg")' in joined
    # 해시 전체 일치는 추천하지 않는다.
    assert "SeatMap_seatSvg__a1b2c3" not in joined


def test_stable_attributes_outrank_class():
    alts = _generate(
        tag="div",
        **{"class": "s6", "attributes": {"title": "FLOOR 101", "grade": "R"}},
    )
    by_xpath = {a.xpath: a for a in alts}
    assert '//div[@title="FLOOR 101"]' in by_xpath
    assert '//div[@grade="R"]' in by_xpath
    assert (
        by_xpath['//div[@title="FLOOR 101"]'].robustness_score
        >= by_xpath['//div[@class="s6"]'].robustness_score
    )


def test_hidden_input_gets_exclusion_guard():
    alts = _generate(
        tag="input",
        **{"attributes": {"type": "hidden", "id": "captchaEncStr"}},
    )
    joined = "\n".join(a.xpath for a in alts)
    assert "//input[not(@type='hidden')]" in joined


def test_descendant_text_alternative_exists():
    alts = _generate(tag="button", text="예매하기")
    joined = "\n".join(a.xpath for a in alts)
    assert "contains(normalize-space(.), " in joined
    # 기존 계약도 유지한다.
    assert "contains(text(), " in joined
