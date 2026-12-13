"""Configurable JSON chat client; no credentials in source or traces."""
import os,json,time
from pathlib import Path
from dotenv import load_dotenv
from urllib.request import Request,urlopen
from urllib.error import HTTPError,URLError

class Client:
    def __init__(self):
        load_dotenv(Path(__file__).resolve().parents[1]/".env", override=False, interpolate=False)
        missing=[name for name in ("ADMETRICS_API_BASE","ADMETRICS_MODEL","ADMETRICS_API_KEY") if not os.getenv(name,"").strip()]
        if missing: raise ValueError("Missing configuration: "+", ".join(missing)+"; copy .env.example to .env and configure it")
        self.base=os.environ["ADMETRICS_API_BASE"].strip().rstrip("/")
        self.model=os.environ["ADMETRICS_MODEL"]
        self.key=os.environ["ADMETRICS_API_KEY"]
        if not self.base.startswith("https://"): raise ValueError("HTTPS endpoint required")
        self.calls=[]
        self.min_interval=float(os.getenv("ADMETRICS_MIN_REQUEST_INTERVAL","5"))
        if not 0<=self.min_interval<3600: raise ValueError("Invalid request interval")
        self.next_request=0.0
        self.native=os.getenv("ADMETRICS_API_MODE","openai").lower()=="gemini"
        if self.native: self.model=self.model.removeprefix("models/")
    def list_models(self):
        req=Request(self.base+"/models",headers={"x-goog-api-key":self.key} if self.native else {"Authorization":"Bearer "+self.key})
        with urlopen(req,timeout=30) as response:
            result=json.load(response)
        return sorted(row["name"].removeprefix("models/") for row in result.get("models",[]) if "generateContent" in row.get("supportedGenerationMethods",[])) if self.native else sorted(row["id"].removeprefix("models/") for row in result.get("data",[]) if isinstance(row.get("id"),str))
    def complete(self,system,payload,schema=None):
        body=json.dumps({"model":self.model,"messages":[{"role":"system","content":system},{"role":"user","content":json.dumps(payload,allow_nan=False)}],"temperature":0,"response_format":{"type":"json_object"}}).encode()
        if self.native:
            body=json.dumps({"systemInstruction":{"parts":[{"text":system}]},"contents":[{"role":"user","parts":[{"text":json.dumps(payload,allow_nan=False)}]}],"generationConfig":{"temperature":0,"responseMimeType":"application/json"}}).encode()
        if self.native and schema is not None:
            config=json.loads(body)
            config["generationConfig"]["responseSchema"]=schema
            body=json.dumps(config).encode()
        for attempt in range(3):
            time.sleep(max(0,self.next_request-time.monotonic()))
            start=time.monotonic()
            self.next_request=start+self.min_interval
            record={"model":self.model,"attempt":attempt+1,"usage":None}
            self.calls.append(record)
            try:
                req=Request(self.base+"/chat/completions",data=body,headers={"Authorization":"Bearer "+self.key,"Content-Type":"application/json"})
                if self.native:
                    req=Request(self.base+"/models/"+self.model+":generateContent",data=body,headers={"x-goog-api-key":self.key,"Content-Type":"application/json"})
                with urlopen(req,timeout=90) as response: result=json.load(response)
                record["usage"]=result.get("usage")
                if self.native:
                    usage=result.get("usageMetadata",{})
                    record["usage"]={"prompt_tokens":usage.get("promptTokenCount"),"completion_tokens":usage.get("candidatesTokenCount"),"total_tokens":usage.get("totalTokenCount")}
                    parsed=json.loads("".join(p.get("text","") for p in result["candidates"][0]["content"]["parts"] if not p.get("thought")))
                else: parsed=json.loads(result["choices"][0]["message"]["content"])
                if isinstance(parsed,list) and schema is not None and set(schema.get("properties",{}))=={"requirements"} and all(isinstance(item,dict) for item in parsed):
                    parsed={"requirements":parsed}
                    record["normalized_array"]=True
                if not isinstance(parsed,dict):
                    record["status"]="invalid_json_shape"
                    raise ValueError("Expected JSON object, received "+type(parsed).__name__)
                record["status"]="ok"
                return parsed
            except HTTPError as exc:
                record["status"]=exc.code
                try:
                    detail=json.loads(exc.read(8192)).get("error",{}).get("message","")
                    detail=str(detail).replace(self.key,"[REDACTED]")[:500]
                except (ValueError,AttributeError): detail=""
                if exc.code==429:
                    try: delay=float(exc.headers.get("Retry-After","60"))
                    except (ValueError,TypeError): delay=60
                    self.next_request=max(self.next_request,time.monotonic()+max(60,delay))
                if exc.code not in (429,500,502,503,504) or attempt==2: raise RuntimeError("Model HTTP status "+str(exc.code)+": "+detail) from None
            except URLError:
                record["status"]="network_error"
                if attempt==2: raise RuntimeError("Model network failure") from None
            finally: record["seconds"]=round(time.monotonic()-start,3)
            time.sleep(2**attempt)
