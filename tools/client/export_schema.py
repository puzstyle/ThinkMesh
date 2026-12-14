"""Print the development OpenAPI paths without creating a store or a network listener."""
import json

from demo import ROOT, create_app, review


def schema():
    """Join the server routes to the independently tested immutable result contract."""
    spec = create_app(None, review).openapi()
    result = json.loads((ROOT / "contracts/client-result.openapi.json").read_text(encoding="utf-8"))
    spec["components"]["schemas"].update(result["components"]["schemas"])
    spec["paths"]["/api/v1/runs/{rid}/result"]["get"]["responses"].update(
        result["paths"]["/api/v1/runs/{id}/result"]["get"]["responses"])
    for path in spec["paths"].values():
        for operation in path.values():
            for code in ("422", "default"):
                operation["responses"][code] = {
                    "description": "Redacted request error",
                    "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}},
                }
    return spec


if __name__ == "__main__":
    print(json.dumps(schema(), ensure_ascii=False, indent=2))
