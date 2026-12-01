"""Explain closed static gates without granting compatibility or sending input."""
from __future__ import annotations

from pathlib import Path

from .profile import CompatibilityError, require


def changed_ui_files(identity: dict, contract: dict) -> list[str]:
    before, after = contract["identity"]["ui_assets"], identity["ui_assets"]
    return sorted(name for name in before.keys() | after.keys() if before.get(name) != after.get(name))


def diagnose_candidate(directory: Path, executable: Path, identity: dict, contract: dict) -> dict:
    """Collect independent checks after rejection; never constructs a profile.

    A raw fingerprint mismatch is not a claim that UI or native semantics
    changed. Unsupported normalization remains UNKNOWN, requiring review.
    """
    from .audit import NativeAudit, enum_contract, header_layouts, type_contract
    from .exports import dumper_script, dumper_types, unique

    checks = {}

    def check(name, operation):
        try:
            details = operation()
            if name not in checks:
                checks[name] = {"status": "passed", "details": details}
        except (CompatibilityError, OSError, KeyError, TypeError, ValueError) as exc:
            checks[name] = {"status": "unknown", "reason": getattr(exc, "reason", type(exc).__name__),
                            "error": str(exc)}

    changed = changed_ui_files(identity, contract)
    checks["serialized_ui"] = {"status": "unknown" if changed else "passed",
        "changed_files": changed, "comparison": "exact_file_hashes",
        "meaning": "File hashes differ; UI semantics require review." if changed else "Exact baseline files."}

    def managed():
        types = dumper_types(str(directory))
        require(type_contract(types, contract["type_keys"]) == contract["types"], "MANAGED_CONTRACT_CHANGED")
        enums = enum_contract(types)
        require(all(enums.get(k) == v for k, v in contract["enums"].items()), "ENUM_CONTRACT_CHANGED")
        return {"types": len(contract["types"]), "baseline_enums": len(contract["enums"])}

    def abi():
        header = header_layouts(directory)
        require(all(header.get(k) == v for k, v in contract["header"].items()), "CLOSED_ABI_CHANGED")
        return {"baseline_declarations": len(contract["header"])}

    def roots():
        script = dumper_script(str(directory))
        relocated = []
        for row in contract["roots"]:
            current = unique(script["ScriptMetadata"], row["name"])
            require(current["Signature"] == row["signature"], "TYPEINFO_SIGNATURE_CHANGED", row["name"])
            if current["Address"] != row["rva"]:
                relocated.append(row["name"])
        return {"checked": len(contract["roots"]), "relocated": relocated}

    def native():
        audit = NativeAudit(executable.parent / "GameAssembly.dll", dumper_script(str(directory)))
        mismatches, unknown = [], {}
        try:
            for name, expected in contract["native_methods"].items():
                try:
                    if audit.fingerprint(name) != expected:
                        mismatches.append(name)
                except CompatibilityError as exc:
                    unknown[name] = str(exc)
        finally:
            audit.close()
        checks["native_fingerprints"] = {
            "status": "unknown" if mismatches or unknown else "passed",
            "checked": len(contract["native_methods"]), "mismatches": mismatches, "errors": unknown,
            "comparison": "baseline_native_fingerprint",
            "meaning": "Mismatch may include relocation bytes in unnamed helpers; semantic equivalence is not proven."}

    check("managed_layouts_and_enums", managed)
    check("closed_abi", abi)
    check("typeinfo_symbols", roots)
    check("native_fingerprints", native)
    return {"schema": 1, "activation_allowed": False, "game_inputs": 0,
            "gameplay_qualification": "not_granted", "checks": checks}
