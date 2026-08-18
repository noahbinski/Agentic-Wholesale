# Signals Reference Pack

| File | Canonical for |
|---|---|
| `signal_taxonomy.yaml` | Every permitted signal, its kind, its computation, its evidence tier |
| `prohibited_features.md` | Fair-housing and vulnerability policy binding all selection, ranking, pricing, and targeting |

## Fact, hypothesis, unknown

The taxonomy admits exactly three kinds. A `FACT` is reproducible from named inputs; re-running the computation on the same evidence gives the same value. A `HYPOTHESIS` is a model inference that must cite the evidence it rests on and carries an alternative explanation. `UNKNOWN` is a real, publishable result.

Downstream stages may consume facts as inputs. They may only *display* hypotheses, alongside their evidence. A hypothesis that silently becomes a deal fact is the failure mode this taxonomy exists to prevent — it is how "listing says as-is" turns into "property needs $60k of work" turns into a contract price nobody can support.

## Signals describe listings and properties, not people

`SELLER_FLEXIBILITY_LANGUAGE` extracts themes from the *listing text*. It does not characterize the seller's finances, family situation, health, or state of mind. The extraction is allowlist-first: a versioned keyword pass identifies candidate themes, then the model summarizes what the text actually says with a quote pointer. A theme the allowlist does not contain is not invented.

## Distress overlays gate, they do not target

A distress signal routes the deal into the market pack's distressed-seller policy and blocks outreach until that policy exists. It never becomes a reason to contact sooner, script harder, or price lower. See `prohibited_features.md`.

## Conflicts stay visible

`SOURCE_STATUS_CONFLICT` and `SOURCE_PRICE_CONFLICT` are signals in their own right. Stage 02 preserves source-specific values; Stage 04 surfaces the disagreement; nothing collapses it into a single unattributed number.
