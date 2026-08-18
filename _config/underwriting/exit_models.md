# Exit Models — Derivation and the Residual-Fee Rule

Canonical values: `exit_models.yaml`.

## There is no 70% rule here

A single percentage collapses ARV confidence, rehab uncertainty, market velocity, financing terms, holding period, closing costs, property tax, insurance, resale cost, and the buyer's own return threshold into one number that is wrong in a specific direction for every property. Each exit gets its own equation, and each equation gets calibrated against actual buyer bids and closes at Stage 18.

## Flip-buyer chain

```
Conservative ARV
  − Rehab (component scope, with contingency)
  − Holding and financing over the assumed hold
  − Buyer acquisition and closing costs
  − Buyer resale costs
  − Buyer target profit
  − Uncertainty reserve
= Buyer MAO

Buyer MAO
  − Target assignment fee
  − Wholesaler contingency reserve
= Maximum contract price
```

The reserve is separate from the buyer's profit because they absorb different risks: the buyer's profit is their compensation, the reserve is the model's admission that ARV and rehab are ranges.

### Why the MAO is solved, not iterated

Financing and acquisition costs are charged against the purchase price, which is
the value the chain solves for, so MAO appears on both sides of its own equation.
Writing the MAO-proportional terms as factors — `f` for financing on the drawn
loan, `a` for acquisition on the purchase — gives a closed form:

```
MAO = ARV − rehab − holding − (MAO + rehab)·f − (MAO·a + fixed)
          − resale − profit − reserve

MAO·(1 + f + a) = C        C = everything not proportional to MAO
MAO = C / (1 + f + a)
```

This is exact for every input. An earlier version seeded the purchase price at
0.7 × ARV and iterated, which oversized the loan on heavy-rehab properties and
understated the MAO. The same identity already governs the wholesaler's
contingency reserve, which is a percentage of the contract price it helps
determine. `tests/test_underwriting.py` pins the closed form against an
independent numeric solve across five cases, including an underwater one.

A negative MAO is returned unclamped: the property is underwater at any purchase
price, and the reported cost components stay algebraically consistent with it so
a reviewer recomputing the artifact lands on the same numbers. The approval gates
reject the deal; the arithmetic does not hide it.

## Rental-buyer chain

Three independent ceilings, and the lowest one controls:

1. **Cap-rate value** — stabilized NOI ÷ target cap rate.
2. **Debt-capacity value** — the price at which the buyer's loan still clears minimum DSCR at the assumed LTV, rate, and amortization.
3. **Target-return value** — the price at which the buyer's cash-on-cash meets their threshold after rehab, lease-up, and closing.

Taking the highest of the three is how a wholesaler contracts a property no rental buyer will actually close.

## The residual-fee rule

`assignment_fee_is_residual: true` is the most important line in the file. The fee is what remains after the buyer's economics are satisfied. It is never added on top of a price the seller agreed to, and it is never the input that determines what to offer. If the residual is below `minimum_acceptable_fee_usd`, the answer is a lower offer or no deal — not a thinner reserve.

## Conservative blend

The offer ceiling uses `conservative_blend_weights` (60% low case, 40% base, 0% high). The high case exists to describe upside in the narrative and to size the sensitivity range. It never sets a price.

## Sensitivity and the combined downside

Every final underwriting runs `sensitivity_cases`. `COMBINED_DOWNSIDE` is the gate: ARV down 8%, rehab up 25%, two extra months of holding. A deal whose fee goes negative under that case is rejected by `approval_gates.reject_if_combined_downside_negative`, regardless of how attractive the base case looks.

## Fallback exit

`require_credible_fallback_before_contract` means the fallback must be a real second path — a specific exit that clears the minimum fee under the conservative case with a buyer or funder who is currently verified. "We could always double close" is not a fallback unless transactional funding is arranged, the title partner accepts the structure, and the additional cost stack is in the model.

## Prohibited structures

`prohibited_structures` are not disabled because they are illegitimate. They are disabled because each raises distinct mortgage, due-on-sale, insurance, servicing, consumer-protection, disclosure, and licensing questions that require their own counsel certification, contract set, and regression fixtures. Enabling one is a new product lane through Stage 00, not a configuration flag.

## Calibration path

Every parameter here starts as policy. Stage 18 compares underwritten to actual on closed and failed deals and proposes a versioned change when a parameter is consistently biased. Until enough outcomes exist, the defaults stay conservative and the confidence labels stay honest. Do not fit a parameter to a handful of deals.
