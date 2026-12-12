"""Independent binary-unit experiments only; never infer denominators from clicks."""
from math import sqrt, ceil, isfinite
from statistics import NormalDist

def validate(k,n):
    if type(k) is not int or type(n) is not int or n<=0 or not 0<=k<=n:
        raise ValueError("Require integer successes between zero and positive sample size")

def wilson(k,n,alpha=.05):
    validate(k,n)
    if not 0<alpha<1: raise ValueError("Invalid alpha")
    z=NormalDist().inv_cdf(1-alpha/2)
    p=k/n
    center=(p+z*z/(2*n))/(1+z*z/n)
    half=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    return max(0,center-half),min(1,center+half)

def compare_binary(control,treatment,*,design_verified=False,alpha=.05):
    if not 0<alpha<1: raise ValueError("Invalid alpha")
    if control is None or treatment is None:
        return {"status":"unavailable"}
    a,n=control
    b,m=treatment
    validate(a,n);validate(b,m)
    p,q=a/n,b/m
    result={"status":"descriptive","control_rate":p,"treatment_rate":q,
            "absolute_uplift":q-p,"relative_uplift":(q-p)/p if p else None,
            "p_value":None,"difference_ci":None}
    if design_verified is not True:
        return result
    # Newcombe hybrid score interval for independent proportions.
    l1,u1=wilson(a,n,alpha);l2,u2=wilson(b,m,alpha)
    result["difference_ci"]=[max(-1,q-p-sqrt((q-l2)**2+(u1-p)**2)),min(1,q-p+sqrt((u2-q)**2+(p-l1)**2))]
    pooled=(a+b)/(n+m)
    expected=[n*pooled,n*(1-pooled),m*pooled,m*(1-pooled)]
    if min(expected)<5:
        result["status"]="interval_only_sparse"
        return result
    z=(q-p)/sqrt(pooled*(1-pooled)*(1/n+1/m))
    result.update(status="inference",p_value=2*NormalDist().cdf(-abs(z)))
    result["significant"]=result["p_value"]<alpha
    return result

def required_sample_size(baseline,absolute_effect,alpha=.05,power=.8):
    """Approximate equal per-arm size, two-sided independent proportions."""
    target=baseline+absolute_effect
    if not all(isfinite(x) for x in (baseline,absolute_effect,alpha,power)) or not (0<baseline<1 and 0<target<1 and absolute_effect!=0 and 0<alpha<1 and .5<power<1):
        raise ValueError("Invalid planning parameters")
    z=NormalDist().inv_cdf(1-alpha/2)
    w=NormalDist().inv_cdf(power)
    avg=(baseline+target)/2
    return ceil((z*sqrt(2*avg*(1-avg))+w*sqrt(baseline*(1-baseline)+target*(1-target)))**2/absolute_effect**2)

def guardrail(rate,operator,limit):
    if operator not in ("<=",">="): raise ValueError("Unsupported operator")
    if rate is None: return None
    if not isfinite(rate) or not isfinite(limit): raise ValueError("Nonfinite metric")
    return rate<=limit if operator=="<=" else rate>=limit
