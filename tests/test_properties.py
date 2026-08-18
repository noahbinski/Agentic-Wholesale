"""Property-based tests over the engine's calculation surface.

Every bug this audit found shared one shape: a confident output derived from
absent or assumed data. Example-based tests do not find those, because writing an
example means already suspecting the case. These state the invariant instead and
let Hypothesis look for the counterexample.

The invariants, in the workspace's own words:

  * "Absence is never permission."      more unknown must never score better
  * "Stops are successes."              a refusal is a valid, complete output
  * "One fact, one home."               same inputs, same artifact identity
  * "Evidence travels with values."     a hypothesis is never an input

A failure here is a real defect, not a flaky test: every strategy below produces
values the engine is contractually required to handle.
"""
from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone

import pytest

hypothesis = pytest.importorskip("hypothesis", reason="property-based tests need Hypothesis")
from hypothesis import HealthCheck, assume, given, settings  # noqa: E402
from hypothesis import strategies as st  # noqa: E402

from engine import config  # noqa: E402
from engine.compliance.eligibility import ContactContext, evaluate_eligibility  # noqa: E402
from engine.errors import R, is_valid_reason_code  # noqa: E402
from engine.policy import idempotency  # noqa: E402
from engine.provenance import EvidenceTier, Fact, Status  # noqa: E402
from engine.resolution.address import address_key, normalize_address, street_block_key  # noqa: E402
from engine.resolution.entity_resolution import _numeric_similarity, score_pair, Candidate  # noqa: E402
from engine.scoring.deal_score import score_deal  # noqa: E402
from engine.underwriting.comps import CompCandidate, Subject, select_comps  # noqa: E402
from engine.underwriting.cost_model import build_cost_model  # noqa: E402
from engine.underwriting.exits import ExitInputs, analyze_exits  # noqa: E402
from engine.underwriting.repair import ScopeItem, estimate_repair  # noqa: E402

# Deterministic and reasonably quick. These run on every commit.
SETTINGS = settings(
    max_examples=200,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)

AS_OF = date(2026, 8, 15)
NOW = datetime(2026, 8, 15, 14, 0, tzinfo=timezone.utc)

money = st.floats(min_value=1_000, max_value=2_000_000, allow_nan=False, allow_infinity=False)
small_money = st.floats(min_value=0, max_value=400_000, allow_nan=False, allow_infinity=False)
ratio = st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False)
sqft = st.floats(min_value=200, max_value=10_000, allow_nan=False, allow_infinity=False)


# --- Numeric similarity -----------------------------------------------------

@given(a=money, step=st.floats(min_value=0, max_value=500_000),
       extra=st.floats(min_value=0, max_value=500_000),
       tol=st.floats(min_value=1, max_value=50))
@SETTINGS
def test_similarity_never_rewards_a_larger_gap(a, step, extra, tol):
    """Moving further from `a` in one direction must not score better.

    Stated per-side on purpose. The function normalizes by `max(|a|, |b|)`, so it
    is monotonic in *relative* difference rather than absolute: 1120 vs 1000 is a
    10.7% gap while 1120 vs 1250 is 10.4%, and the second is genuinely the closer
    pair by the measure the function uses. A two-sided formulation compares
    different denominators and fails for a reason that is not a defect.
    """
    for direction in (1, -1):
        closer = _numeric_similarity(a, a + direction * step, tol)
        farther = _numeric_similarity(a, a + direction * (step + extra), tol)
        assert closer >= farther - 1e-9


@given(a=money, b=money, tol=st.floats(min_value=1, max_value=50))
@SETTINGS
def test_similarity_is_symmetric_and_bounded(a, b, tol):
    forward = _numeric_similarity(a, b, tol)
    backward = _numeric_similarity(b, a, tol)
    assert forward == backward
    assert 0.0 <= forward <= 1.0


@given(a=money, tol=st.floats(min_value=1, max_value=50))
@SETTINGS
def test_a_value_is_maximally_similar_to_itself(a, tol):
    assert _numeric_similarity(a, a, tol) == 1.0


# --- Address keys -----------------------------------------------------------

text = st.text(alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd", "Zs")), max_size=20)


@given(line=text, city=text, state=text, postal=text)
@SETTINGS
def test_a_key_is_never_built_on_a_partial_anchor(line, city, state, postal):
    """A key containing "None" would collide across every record missing that part."""
    address = normalize_address(line, city=city, state_code=state, postal_code=postal)
    for key in (address_key(address), street_block_key(address)):
        if key is not None:
            assert "None" not in key


@given(line=text, city=text, state=text, postal=text)
@SETTINGS
def test_block_key_is_never_more_permissive_than_the_exact_key(line, city, state, postal):
    """street_block_key drops the unit, never the anchor requirement."""
    address = normalize_address(line, city=city, state_code=state, postal_code=postal)
    if address_key(address) is not None:
        assert street_block_key(address) is not None


@given(line=text, city=text, state=text, postal=text)
@SETTINGS
def test_normalization_is_idempotent(line, city, state, postal):
    """Normalizing an already-normalized address must not move it again."""
    once = normalize_address(line, city=city, state_code=state, postal_code=postal)
    twice = normalize_address(once.line_1, city=once.city, state_code=once.state_code,
                              postal_code=once.postal_code)
    assert twice.line_1 == once.line_1
    assert twice.postal_code == once.postal_code


# --- Entity resolution ------------------------------------------------------

def candidate_for(record_id: str, unit: str | None, sqft_value: float) -> Candidate:
    return Candidate.from_record({
        "source_record_id": record_id, "source_id": "s", "address_line_1": "123 Main St",
        "city": "Dallas", "state_code": "TX", "postal_code": "75201", "unit": unit,
        "living_area_sqft": sqft_value, "year_built": 1975, "bedrooms": 3,
    })


@given(left_unit=st.text(alphabet="0123456789AB", min_size=1, max_size=3),
       right_unit=st.text(alphabet="0123456789AB", min_size=1, max_size=3),
       area=sqft)
@SETTINGS
def test_differing_units_are_never_auto_merged(left_unit, right_unit, area):
    """Two apartments are two properties, whatever else agrees."""
    assume(left_unit.upper() != right_unit.upper())
    decision = score_pair(candidate_for("a", left_unit, area), candidate_for("b", right_unit, area))
    assert decision.decision != "AUTO_MERGED"


@given(area=sqft)
@SETTINGS
def test_pair_scoring_is_symmetric(area):
    left, right = candidate_for("a", None, area), candidate_for("b", None, area * 1.05)
    assert score_pair(left, right).match_score == score_pair(right, left).match_score


# --- Provenance -------------------------------------------------------------

statuses = st.sampled_from([Status.FACT, Status.ESTIMATE, Status.HYPOTHESIS, Status.UNKNOWN])


def fact_of(status: Status) -> Fact:
    if status is Status.HYPOTHESIS:
        return Fact.hypothesis(1, transformation_version="t@1", model_version="m@1",
                               confidence=0.5, alternative_explanation="other")
    if status is Status.UNKNOWN:
        return Fact.unknown("COMPS.INSUFFICIENT_COUNT", transformation_version="t@1")
    if status is Status.ESTIMATE:
        return Fact.computed(1, transformation_version="t@1")
    return Fact.observed(1, transformation_version="t@1", source_record_ids=["s1"])


@given(kinds=st.lists(statuses, min_size=1, max_size=4))
@SETTINGS
def test_an_estimate_cannot_be_built_from_unusable_inputs(kinds):
    """The invariant the whole provenance model exists to hold: a hypothesis
    never becomes a calculation input, including by composition."""
    inputs = [fact_of(k) for k in kinds]
    if all(f.is_usable_as_fact for f in inputs):
        assert Fact.computed(1, transformation_version="t@1", inputs=inputs).is_usable_as_fact
    else:
        with pytest.raises(ValueError):
            Fact.computed(1, transformation_version="t@1", inputs=inputs)


@given(confidences=st.lists(ratio, min_size=1, max_size=5))
@SETTINGS
def test_a_computed_confidence_never_exceeds_its_weakest_input(confidences):
    inputs = [
        Fact.observed(1, transformation_version="t@1", source_record_ids=["s"],
                      confidence=c, evidence_tier=EvidenceTier.T1_PRIMARY_RECORD)
        for c in confidences
    ]
    result = Fact.computed(1, transformation_version="t@1", inputs=inputs)
    assert result.confidence <= min(confidences) + 1e-9


# --- Idempotency ------------------------------------------------------------

ident = st.text(alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd")), min_size=1, max_size=12)


@given(org=ident, market=ident, task=ident, purpose=ident, window=ident,
       payload=st.dictionaries(ident, st.integers(), max_size=5))
@SETTINGS
def test_source_run_keys_are_deterministic(org, market, task, purpose, window, payload):
    args = dict(organization_id=org, market_id=market, task_id=task,
                purpose=purpose, actor_input=payload, window=window)
    assert idempotency.source_run_key(**args) == idempotency.source_run_key(**args)


@given(org=ident, market=ident, task=ident, purpose=ident, window=ident,
       a=st.dictionaries(ident, st.integers(), max_size=4),
       b=st.dictionaries(ident, st.integers(), max_size=4))
@SETTINGS
def test_a_changed_payload_changes_the_key(org, market, task, purpose, window, a, b):
    """Same key for different content would let one run stand in for another."""
    assume(a != b)
    base = dict(organization_id=org, market_id=market, task_id=task,
                purpose=purpose, window=window)
    assert (idempotency.source_run_key(**base, actor_input=a)
            != idempotency.source_run_key(**base, actor_input=b))


@given(org=ident, entity=ident, channel=st.sampled_from(["CALL", "EMAIL", "SMS"]),
       draft=st.text(alphabet="abcdef0123456789", min_size=64, max_size=64))
@SETTINGS
def test_outreach_keys_are_stable_across_case(org, entity, channel, draft):
    upper = idempotency.outreach_send_key(organization_id=org, entity_id=entity,
                                          channel=channel.upper(), draft_sha256=draft)
    lower = idempotency.outreach_send_key(organization_id=org, entity_id=entity,
                                          channel=channel.lower(), draft_sha256=draft)
    assert upper == lower


# --- Eligibility ------------------------------------------------------------

optional_bool = st.one_of(st.none(), st.booleans())


@given(
    market_active=optional_bool, config_matches=optional_bool, credentials=optional_bool,
    channel_ok=optional_bool, source_ok=optional_bool,
    confidence=st.one_of(st.none(), ratio),
    suppressed=optional_bool, opted_out=optional_bool,
    national=optional_bool, state_listed=optional_bool,
    disclosures=optional_bool,
    consent_expires=st.one_of(st.none(), st.dates(min_value=date(2020, 1, 1),
                                                  max_value=date(2030, 1, 1))),
    distress=st.booleans(), distress_policy=optional_bool,
)
@SETTINGS
def test_eligibility_only_permits_contact_when_every_gate_is_affirmatively_satisfied(
    market_active, config_matches, credentials, channel_ok, source_ok, confidence,
    suppressed, opted_out, national, state_listed, disclosures, consent_expires,
    distress, distress_policy,
):
    """The central compliance invariant. `eligible` requires every one of these to
    be a recorded yes — never an absent or unknown value."""
    ctx = ContactContext(
        contact_id="c", entity_id="e", channel="CALL", market_id="m",
        market_active=market_active, market_configuration_matches=config_matches,
        policy_pack_review_by=date(2027, 1, 1), credentials_current=credentials,
        channel_permitted_by_market=channel_ok, contact_source_permits_contact=source_ok,
        right_party_confidence=confidence,
        internally_suppressed=suppressed, prior_opt_out=opted_out,
        national_dnc_listed=national, state_dnc_listed=state_listed,
        dnc_checked_at=AS_OF, consent_basis="EXPRESS_WRITTEN",
        consent_expires_at=consent_expires,
        recipient_local_time=time(14, 0),
        quiet_hours_start=time(21, 0), quiet_hours_end=time(8, 0),
        contacts_in_frequency_window=0, frequency_cap=3,
        distress_overlay_active=distress, distress_policy_present=distress_policy,
        required_disclosure_blocks_resolved=disclosures,
    )
    decision = evaluate_eligibility(ctx, as_of=NOW)

    if decision.eligible:
        assert market_active is True and config_matches is not False
        assert credentials is True and channel_ok is True and source_ok is True
        assert confidence is not None and confidence >= 0.70
        assert suppressed is False and opted_out is False
        assert national is not None and state_listed is not None
        assert disclosures is True
        assert not distress
        # Registry listings require consent that is both recorded and current.
        if national or state_listed:
            assert consent_expires is not None and consent_expires >= AS_OF


@given(opted_out=st.just(True), distress=st.booleans(), distress_policy=optional_bool)
@SETTINGS
def test_an_opt_out_is_never_presented_as_reviewable(opted_out, distress, distress_policy):
    """`needs_human` invites approval. An opt-out is not a judgment call."""
    decision = evaluate_eligibility(
        ContactContext(
            contact_id="c", entity_id="e", channel="CALL", market_id="m",
            market_active=True, market_configuration_matches=True,
            policy_pack_review_by=date(2027, 1, 1), credentials_current=True,
            channel_permitted_by_market=True, contact_source_permits_contact=True,
            right_party_confidence=0.9, internally_suppressed=False, prior_opt_out=opted_out,
            national_dnc_listed=False, state_dnc_listed=False, dnc_checked_at=AS_OF,
            recipient_local_time=time(14, 0),
            quiet_hours_start=time(21, 0), quiet_hours_end=time(8, 0),
            contacts_in_frequency_window=0, frequency_cap=3,
            distress_overlay_active=distress, distress_policy_present=distress_policy,
            required_disclosure_blocks_resolved=True,
        ),
        as_of=NOW,
    )
    assert decision.status == "blocked"


@given(codes=st.data())
@SETTINGS
def test_every_emitted_reason_code_is_in_the_taxonomy(codes):
    """A code outside the list cannot be explained to a regulator."""
    decision = evaluate_eligibility(
        ContactContext(contact_id="c", entity_id="e", channel="CALL", market_id="m"),
        as_of=NOW,
    )
    for code in decision.reason_codes:
        assert is_valid_reason_code(code), code


# --- Exit economics ---------------------------------------------------------

@given(arv=money, rehab=small_money, spread=st.floats(min_value=0.0, max_value=0.2))
@SETTINGS
def test_more_rehab_never_raises_the_offer_ceiling(arv, rehab, spread):
    """Monotonicity in the direction that matters: cost up, offer down."""
    assume(arv > rehab * 2)
    low, high = arv * (1 - spread), arv * (1 + spread)

    def ceiling(rehab_base: float) -> float:
        return analyze_exits(ExitInputs(
            property_id="p", arv_low=low, arv_base=arv, arv_high=high,
            rehab_low=rehab_base * 0.9, rehab_base=rehab_base, rehab_high=rehab_base * 1.2,
            verified_buyer_in_band=True, comp_confidence=0.8,
        )).offer_ceiling

    assert ceiling(rehab * 1.5) <= ceiling(rehab) + 1e-6


@given(arv=money, rehab=small_money)
@SETTINGS
def test_the_offer_ceiling_is_never_negative(arv, rehab):
    """A stop is a valid output; a negative price is not."""
    analysis = analyze_exits(ExitInputs(
        property_id="p", arv_low=arv * 0.95, arv_base=arv, arv_high=arv * 1.05,
        rehab_low=rehab * 0.9, rehab_base=rehab, rehab_high=rehab * 1.2,
        verified_buyer_in_band=True, comp_confidence=0.8,
    ))
    assert analysis.offer_ceiling >= 0
    if not analysis.gates_passed:
        assert analysis.reason_codes and analysis.stop is not None


@given(arv=money, rehab=small_money)
@SETTINGS
def test_the_wholesaler_never_prices_above_the_buyer(arv, rehab):
    """The residual-fee rule. The operator's price sits under the buyer's MAO."""
    analysis = analyze_exits(ExitInputs(
        property_id="p", arv_low=arv * 0.95, arv_base=arv, arv_high=arv * 1.05,
        rehab_low=rehab * 0.9, rehab_base=rehab, rehab_high=rehab * 1.2,
        verified_buyer_in_band=True, comp_confidence=0.8,
    ))
    for scenario in analysis.scenarios:
        assert scenario.max_contract_price < scenario.buyer_mao


# --- Repair -----------------------------------------------------------------

known_components = st.sampled_from(sorted(config.repair_model()["components"]))
tiers = st.sampled_from(["NO_EVIDENCE", "LISTING_REMARKS_ONLY", "EXTERIOR_PHOTOS_ONLY",
                         "INTERIOR_PHOTOS_RECENT", "INSPECTION_REPORT", "CONTRACTOR_WRITTEN_BID"])


@given(component=known_components, quantity=st.floats(min_value=1, max_value=500), tier=tiers)
@SETTINGS
def test_repair_totals_are_ordered_and_non_negative(component, quantity, tier):
    estimate = estimate_repair("p", "MODERATE", [ScopeItem(component, quantity, tier)])
    assert 0 <= estimate.total_low <= estimate.total_base <= estimate.total_high


@given(component=known_components, quantity=st.floats(min_value=1, max_value=500))
@SETTINGS
def test_weaker_evidence_never_lowers_the_reserve(component, quantity):
    """Contingency is inversely proportional to evidence, always."""
    strong = estimate_repair("p", "MODERATE",
                             [ScopeItem(component, quantity, "CONTRACTOR_WRITTEN_BID")])
    weak = estimate_repair("p", "MODERATE", [ScopeItem(component, quantity, "NO_EVIDENCE")])
    assert weak.total_base >= strong.total_base
    assert weak.confidence <= strong.confidence


@given(component=known_components, quantity=st.floats(min_value=1, max_value=500), tier=tiers)
@SETTINGS
def test_an_unpriceable_item_never_lowers_the_total_or_clears_the_gate(component, quantity, tier):
    """Unknown scope must not be free."""
    clean = estimate_repair("p", "MODERATE", [ScopeItem(component, quantity, tier)])
    dirty = estimate_repair("p", "MODERATE",
                            [ScopeItem(component, quantity, tier),
                             ScopeItem("NOT_A_REAL_COMPONENT", 1, tier)])
    assert not dirty.binding_offer_eligible
    assert R.COMPONENT_NOT_IN_CATALOG in dirty.reason_codes
    assert dirty.total_base >= clean.total_base


# --- Comps ------------------------------------------------------------------

def comp_of(cid: str, **overrides) -> CompCandidate:
    base = dict(candidate_id=cid, source_record_ids=[cid], sold_price=300_000,
                sold_date=date(2026, 6, 1), property_type="SFR_DETACHED",
                living_area_sqft=1500, lot_area_sqft=7000, bedrooms=3, bathrooms=2,
                year_built=1975, distance_miles=0.5, arms_length=True,
                verification_state="CORROBORATED")
    base.update(overrides)
    return CompCandidate(**base)


SUBJECT = Subject(property_id="s", property_type="SFR_DETACHED", living_area_sqft=1500,
                  lot_area_sqft=7000, bedrooms=3, bathrooms=2, year_built=1975)


@given(drop=st.lists(st.sampled_from(["lot_area_sqft", "bedrooms", "bathrooms", "year_built",
                                      "distance_miles"]), unique=True, max_size=4))
@SETTINGS
def test_removing_known_attributes_never_raises_similarity(drop):
    """Absence is never permission, expressed as a ranking rule."""
    full = comp_of("full")
    thin = comp_of("thin", **{name: None for name in drop})
    result = select_comps(SUBJECT, [full, thin] + [comp_of(f"f{i}") for i in range(4)],
                          as_of=AS_OF)
    scores = {c.candidate_id: c.similarity_score for c in result.candidates}
    if drop:
        assert scores["thin"] <= scores["full"] + 1e-9


@given(offset_days=st.integers(min_value=0, max_value=300))
@SETTINGS
def test_comp_selection_is_reproducible_for_a_given_as_of(offset_days):
    """Same as-of date, same answer — regardless of when it is run."""
    as_of = AS_OF + timedelta(days=offset_days)
    first = select_comps(SUBJECT, [comp_of(f"c{i}") for i in range(5)], as_of=as_of).to_dict()
    second = select_comps(SUBJECT, [comp_of(f"c{i}") for i in range(5)], as_of=as_of).to_dict()
    assert first["comp_set_id"] == second["comp_set_id"]
    assert ([c["similarity_score"] for c in first["candidates"]]
            == [c["similarity_score"] for c in second["candidates"]])


# --- Deal score -------------------------------------------------------------

@given(
    net=st.floats(min_value=-50_000, max_value=100_000),
    price=money, survival=ratio, comp_conf=ratio, repair_conf=ratio,
    buyers=st.integers(min_value=0, max_value=20), close=ratio, motivation=ratio,
    risk_flags=st.integers(min_value=0, max_value=10),
    age_days=st.integers(min_value=0, max_value=365),
    frictions=st.integers(min_value=0, max_value=10),
    minutes=st.integers(min_value=1, max_value=600),
)
@SETTINGS
def test_a_score_is_only_produced_when_every_gate_passes(
    net, price, survival, comp_conf, repair_conf, buyers, close, motivation,
    risk_flags, age_days, frictions, minutes,
):
    """A gate failure yields no score at all, not a low one."""
    result = score_deal("p", dict(
        market_active=True, configuration_hash_matches=True,
        source_permitted_use_decisions=["ALLOW"], property_type_in_scope=True,
        in_approved_footprint=True, identity_confidence=0.9, comp_evidence_passed=True,
        exit_gates_passed=True, verified_buyer_count=buyers, intended_exit_supported=True,
        any_channel_eligible=True, disclosures_resolved=True, distress_overlay_active=False,
        expected_net_contribution=net, contract_price=price,
        downside_survival_ratio=survival, comp_confidence=comp_conf,
        repair_confidence=repair_conf, buyer_close_performance=close,
        motivation_evidence_quality=motivation, open_risk_flag_count=risk_flags,
        evidence_age_days=age_days, extra_review_condition_count=frictions,
        required_human_minutes=minutes,
    ))
    if not result.gates_passed:
        assert result.score is None and result.band is None
        assert result.reason_codes
    else:
        assert 0 <= result.score <= config.deal_score_model()["weights_total"]
        assert result.band is not None and result.queue_action is not None
    for code in result.reason_codes:
        assert is_valid_reason_code(code), code


@given(buyers=st.integers(min_value=0, max_value=20))
@SETTINGS
def test_scoring_the_same_deal_twice_yields_one_artifact(buyers):
    context = dict(
        market_active=True, configuration_hash_matches=True,
        source_permitted_use_decisions=["ALLOW"], property_type_in_scope=True,
        in_approved_footprint=True, identity_confidence=0.9, comp_evidence_passed=True,
        exit_gates_passed=True, verified_buyer_count=buyers, intended_exit_supported=True,
        any_channel_eligible=True, disclosures_resolved=True, distress_overlay_active=False,
        expected_net_contribution=20_000, contract_price=200_000,
        downside_survival_ratio=0.8, comp_confidence=0.8, repair_confidence=0.8,
        buyer_close_performance=0.7, motivation_evidence_quality=0.6,
        open_risk_flag_count=1, evidence_age_days=5,
        extra_review_condition_count=1, required_human_minutes=30,
    )
    assert score_deal("p", context).score_id == score_deal("p", context).score_id


# --- Cost model -------------------------------------------------------------

@given(itemized=st.floats(min_value=0, max_value=5), declared=st.floats(min_value=0, max_value=5))
@SETTINGS
def test_cost_reconciliation_always_takes_the_more_conservative_figure(itemized, declared):
    """An unconfirmed cost book must never produce a more aggressive offer than
    either of its own sources."""
    models = dict(config.exit_models())
    models["flip_buyer"] = {**models["flip_buyer"],
                            "buyer_resale_cost_percent_of_arv": declared}
    costs = {**config.transaction_costs(),
             "buyer_resale": {"listing_commission_percent": itemized}}
    model = build_cost_model(models, costs)
    assert model.resale_percent_of_arv >= max(itemized, declared) - 1e-9
