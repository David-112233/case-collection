"""Select the declared compiler protocol; never infer it from a model output."""
from .policy import read_json

def compile_plan(case, directory, spec_path):
    bundle = read_json(directory / "compiled_eval_rules.json")
    if bundle.get("compiler_adapter_version") == "explicit-source-shapes/1.0":
        from .multi_case.plan import compile_plan as implementation
    else:
        from .acquisition_plan import compile_plan as implementation
    return implementation(case, directory, spec_path)
