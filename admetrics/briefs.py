"""Retrieve campaign briefs by explicit ID, without guessing from brand names."""
import re
from pathlib import Path

ID = re.compile(r"^\s*-\s*\*\*Campaign ID\*\*\s+`(campaign_\d+)`\s*$", re.MULTILINE)

def index_briefs(dataset):
    root=Path(dataset)/"campaign_briefs"
    if not root.is_dir():
        raise FileNotFoundError(root)
    result={}
    for path in sorted(root.glob("*.md")):
        if path.is_symlink():
            raise ValueError("Unexpected symlink: "+path.name)
        content=path.read_text(encoding="utf-8-sig")
        ids=ID.findall(content)
        if len(ids)!=1:
            raise ValueError("Expected one campaign ID in "+path.name)
        cid=ids[0]
        if cid in result:
            raise ValueError("Duplicate campaign brief: "+cid)
        result[cid]={"campaign_id":cid,"source_path":"campaign_briefs/"+path.name,"text":content}
    return result

def retrieve_brief(dataset, campaign_id):
    briefs=index_briefs(dataset)
    if campaign_id not in briefs:
        raise ValueError("Missing campaign brief: "+campaign_id)
    return briefs[campaign_id]

def ground_request(dataset, request):
    brief=retrieve_brief(dataset,request["campaign_id"])
    return {"request":dict(request),"brief":brief,
            "precedence":"Request-specific budget and deadline govern this case; brief provides campaign context."}
