"""Evaluate explicit experiment plans without inferring missing prices or timing."""
from decimal import Decimal
from datetime import date, timedelta

def money(value):
    if value is None:
        return None
    amount=Decimal(str(value))
    if not amount.is_finite() or amount<0:
        raise ValueError("Money must be finite and nonnegative")
    return amount

def assess(plan, available_for_test_usd, as_of):
    available=money(available_for_test_usd)
    if available is None:
        raise ValueError("Available budget is required")
    arms=plan["arms"]
    if len(arms)<2 or len({a["name"] for a in arms})!=len(arms):
        raise ValueError("At least two distinct arms required")
    costs=[]
    for arm in arms:
        fixed=money(arm.get("cost_usd"))
        unit=money(arm.get("unit_cost_usd"))
        n=arm.get("sample_size")
        if n is not None and (type(n) is not int or n<=0):
            raise ValueError("Sample size must be a positive integer")
        if fixed is not None and unit is not None:
            raise ValueError("Ambiguous arm pricing")
        costs.append(fixed if fixed is not None else unit*n if unit is not None and n is not None else None)
    fees=money(plan.get("fee_usd"))
    total=sum(costs,Decimal(0))+fees if fees is not None and all(c is not None for c in costs) else None
    result={"estimated_cost_usd":float(total) if total is not None else None,
            "available_for_test_usd":float(available),
            "fits_budget":total<=available if total is not None else None,
            "arm_costs_usd":[float(c) if c is not None else None for c in costs],
            "fee_usd":float(fees) if fees is not None else None}
    if plan.get("result_deadline"):
        cutoff=date.fromisoformat(as_of)
        start=date.fromisoformat(plan.get("start_date") or as_of)
        deadline=date.fromisoformat(plan["result_deadline"])
        if start<cutoff:
            raise ValueError("Proposed start precedes cutoff")
        durations=[]
        for arm in arms:
            parts=[arm.get(k) for k in ("delivery_days","settlement_days","reporting_days")]
            if any(p is not None and (type(p) is not int or p<0) for p in parts):
                raise ValueError("Durations must be nonnegative integers")
            durations.append(sum(parts) if all(p is not None for p in parts) else None)
        # Arms run concurrently; each arm's stages are sequential.
        end=start+timedelta(days=max(durations)) if all(d is not None for d in durations) else None
        result.update(earliest_result_date=end.isoformat() if end else None,
                      fits_deadline=end<=deadline if end else False if start>deadline else None)
    return result
