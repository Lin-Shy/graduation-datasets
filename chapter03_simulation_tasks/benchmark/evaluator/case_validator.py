"""Compare parsed OpenFOAM entries collected by an evaluator-owned Linux process."""
from __future__ import annotations
import re
import math
from .task_loader import safe_path


def tokens(text):
    text=re.sub(r"/\*.*?\*/|//[^\n]*", "", text, flags=re.S)
    result=[]
    for token in re.findall(r'"[^"\n]*"|[()\[\]{};]|[^\s()\[\]{};]+',text):
        if token==";":continue
        try: result.append(float(token))
        except ValueError: result.append(token.strip('"'))
    return result


def assertions_valid(assertions,observed):
    errors=[]
    for a in assertions:
        key=a["file"]+":"+a["entry"]
        row=observed.get(key)
        if not row or row.get("exit_code")!=0:
            errors.append("unparsed_entry:"+key);continue
        actual=tokens(row["stdout"])
        if any(isinstance(v,float) and not math.isfinite(v) for v in actual):
            errors.append('nonfinite_entry:'+key);continue
        if "equals" in a and actual!=tokens(str(a["equals"])):
            errors.append("condition_mismatch:"+key)
        if "minimum" in a or "maximum" in a:
            if len(actual)!=1 or not isinstance(actual[0],float):
                errors.append("nonnumeric_entry:"+key);continue
            if "minimum" in a and actual[0]<a["minimum"] or "maximum" in a and actual[0]>a["maximum"]:
                errors.append("condition_bound:"+key)
    return errors


def validate_configuration(case,contract,evidence):
    errors=[]
    for relative in contract["required_files"]:
        if not safe_path(case,relative).is_file():errors.append("missing_configuration:"+relative)
    errors+=assertions_valid(contract["configuration_assertions"],evidence.get("dictionary_entries",{}))
    return errors
