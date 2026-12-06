"""Optional, explicit localhost Ollama explanation. Never modifies evidence."""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler
from titan import llm_prompt, read

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("redirect rejected")

def explain_locally(report, model, timeout=60):
    if not re.fullmatch(r"[A-Za-z0-9_.:/-]{1,128}", model):
        raise ValueError("invalid model name")
    if report.get("engine_version") != "0.6.0":
        raise ValueError("unsupported report version")
    body=json.dumps({"model":model,"prompt":llm_prompt(report),"stream":False,
                     "options":{"temperature":0,"num_predict":512}}).encode()
    req=Request("http://127.0.0.1:11434/api/generate",data=body,
                headers={"Content-Type":"application/json"},method="POST")
    opener=build_opener(ProxyHandler({}),NoRedirect())
    with opener.open(req,timeout=timeout) as response:
        raw=response.read(1024*1024+1)
    if len(raw)>1024*1024:
        raise ValueError("model response too large")
    result=json.loads(raw)
    if not isinstance(result.get("response"),str) or result.get("done") is not True:
        raise ValueError("incomplete model response")
    return {"status":"unverified_model_commentary","model":model,
            "input_sha256":report["input_sha256"],"text":result["response"],
            "warning":"Human review required. Model text is not evidence or a control instruction."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("report",type=Path)
    p.add_argument("--model",required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    try:
        if a.output.resolve()==a.report.resolve():
            raise ValueError("output must differ from evidence report")
        result=explain_locally(json.loads(read(a.report)),a.model)
        with a.output.open("x",encoding="utf-8") as f:
            json.dump(result,f,indent=2)
        return 0
    except (OSError,ValueError,KeyError,TypeError,AttributeError) as e:
        print(f"Local AI unavailable: {e}",file=sys.stderr)
        return 2

if __name__=="__main__": sys.exit(main())
