# Offer model

`offer_model.yaml` holds the values. This file explains the two decisions in it
that needed a real argument: which price becomes the offer, and where the buyer's
margin is measured.

## The rule

    MAO = (ARV × discount_factor) − estimated_repair_costs − desired_wholesale_fee

An acquisitions rep can compute this on a call. That is its entire advantage,
and it is a large one: an offer made in the conversation converts at a rate a
correct offer made three days later does not.

The `discount_factor` is the end investor's margin. At 0.70 the buyer keeps 30%
of ARV to absorb holding costs, debt service, closing costs, and profit. It moves
with the market — 0.65 where holding periods stretch and retail values fall, 0.75
to 0.80 where resale is fast and buyers accept thinner yields.

## Why the fee changes role

In the rule, the fee is an **input**. It is deducted from the buyer's price to
produce what the seller is offered. In `exit_models.yaml` the fee is a
**residual** — what is left after the buyer's full cost stack is satisfied.

Both are correct because they are answering different questions:

- *"What do I offer this seller?"* — subtract the fee you intend to earn.
- *"Is this contract assignable at all?"* — see what remains after the buyer's
  arithmetic, and if it is not enough, there is no deal at any offer.

The realized fee is what survives once the pressure test has had its say.

## The boundary that is easy to get wrong

`ARV × factor − repairs` is what the **end buyer** pays. Subtracting the fee
gives what the **seller** receives. The buyer pressure test must be evaluated at
the buyer's price, not the seller's.

Evaluating it at the seller's price credits the buyer with the assignment fee as
though it were their margin. On a $15,000 fee that is $15,000 of imaginary buyer
profit, which is half the $30,000 floor — enough that a deal failing the test by
a wide margin appears to pass it comfortably. The engine computes the buyer's
price explicitly and records it in the artifact so this stays visible.

## Three prices, and which one is the offer

`exit_models.yaml` produces two numbers and the rule produces a third:

| Price | Question it answers |
|---|---|
| `base_case_ceiling` | What buyer economics support on today's estimate |
| `stress_ceiling` | What survives low ARV against high rehab over eight months |
| `offer_ceiling` | What may actually be offered |

**The rule controls the offer. The exit model controls the gate.**

The first instinct is to take the lowest of the three, and it is wrong. The
stressed blend is far below the rule by construction — it pairs the low ARV case
with the high rehab case and a long hold, then weights that 60/40 against base.
Capping the rule with it means the rule never binds and the method is decorative.

What the stressed number is genuinely for is rejection, and it already does that
job through `approval_gates`: a deal whose conservative-case fee is below the
minimum, or whose combined downside is negative, is refused outright. Changing
the ceiling policy does not change that.

## The divergence warning

Where the offer sits materially above `base_case_ceiling` — like against like,
both at base assumptions — the artifact records
`ECONOMICS.OFFER_ABOVE_STRESS_CEILING` and the percentage.

It is measured against the base case and not the stressed one for a practical
reason: against the stressed blend it fires at triple digits on essentially every
sound deal, and a warning that always fires carries no information.

What it means is concrete. This offer works if the repair estimate holds and
stops working if it does not, which makes the inspection period load-bearing on
this particular deal rather than routine.

## When the rule is the stricter one

Often. At 0.70 on a normally-priced property the rule already sits below what a
buyer could pay at base assumptions. The pressure test earns its keep on cheap
properties, where the fixed parts of the cost stack are large relative to ARV,
and in hot markets, where the factor loosens toward 0.80 faster than the cost
stack shrinks. That is exactly where a practitioner would want a second opinion.

The failure it prevents is not hypothetical: an automated MAO outrunning real
cash bids in a hyper-local submarket is a known failure of every underwriting
tool that ships a single number.

## Running it conservatively instead

`reconciliation_with_exit_model.mode: LOWER_OF_BOTH` takes the lower of the rule
and the stressed blend. Fewer deals clear, each with more room to be wrong. It is
a policy choice in one line, not a code change.

## What the pressure test does when it fails

It lowers the price. It does not reject the deal.

The buyer's ceiling comes down to the price that yields the floor, and the offer
comes down with it one for one, because the fee sits between them. The deal dies
only when the reduced price leaves the seller nothing — which happens when
repairs have eaten the whole discount, and is a real answer rather than a
technicality.

## Creative finance

When a seller rejects the cash number on price, the practitioner pivot is to
change the terms rather than the price: subject-to, seller financing, or a hybrid
of seller equity and existing debt.

This system **detects and routes** those candidates and does not structure,
price, paper, or execute them. Each carries licensing, lending, and disclosure
exposure the cash assignment lane does not, and `exit_models.yaml` keeps them in
`prohibited_structures` until a state pack ships a counsel-certified lane.

Detection is still worth having. A seller who says no to $180,000 cash but yes to
$215,000 on terms is information, and the alternative to routing it is an
operator quietly improvising the structure with no record.

## Related

- Comp discipline and what ARV is measured against: `comp_policy.md`
- Repair bases and what each one may support: `repair_model.md`
- Buyer cost stack and exit equations: `exit_models.md`
- Full mapping from the source strategy to these files: `docs/STRATEGY_ALIGNMENT.md`
