"""List models available through the configured API without printing credentials."""
from admetrics.llm import Client
import json
from urllib.error import HTTPError,URLError

def main():
    client=Client()
    try:
        models=client.list_models()
    except HTTPError as exc:
        raise SystemExit("Model listing HTTP status "+str(exc.code)) from None
    except URLError:
        raise SystemExit("Model listing network failure") from None
    print(json.dumps({"configured_model":client.model,"configured_model_listed":client.model in models,"available_models":models},indent=2))
if __name__=="__main__": main()
