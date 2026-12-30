"""Online staging + offline verification; no registry, model or pip access at runtime."""
import argparse
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from .core import ROOT
from .packages import SCHEMAS, digest, load_contract

VERSION = "0.2.0"
SKILL_FILES = {"SKILL.md", "skillbox.json"}
META = ".skillhub/metadata.json"

def inventory(root, *, allow_source_symlinks=False):
    root = Path(root)
    if not root.is_dir() or root.is_symlink():
        raise ValueError(f"Invalid directory: {root}")
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_symlink():
            if not allow_source_symlinks or not p.resolve().is_file():
                raise ValueError(f"Unexpected symlink: {p}")
        if p.is_file():
            out[p.relative_to(root).as_posix()] = {"size": p.stat().st_size, "sha256": digest(p)}
        elif not p.is_dir():
            raise ValueError(f"Unexpected file type: {p}")
    return out

def check_model(root):
    root = Path(root)
    for name in ("config.json", "tokenizer_config.json", "chat_template.jinja"):
        if not (root/name).is_file() or not (root/name).stat().st_size:
            raise ValueError(f"Missing model asset: {name}")
    config = json.loads((root/"config.json").read_text(encoding="utf8"))
    if not isinstance(config, dict) or not config.get("architectures"):
        raise ValueError("Model config lacks architectures")
    if not any((root/name).is_file() for name in ("tokenizer.json","tokenizer.model","vocab.json")):
        raise ValueError("Missing tokenizer asset")
    idx = root/"model.safetensors.index.json"
    if idx.is_file():
        mapping = json.loads(idx.read_text(encoding="utf8"))["weight_map"]
        if not isinstance(mapping, dict) or not mapping:
            raise ValueError("Empty weight_map")
        weights = set(mapping.values())
    else:
        weights = {"model.safetensors"}
    for name in weights:
        if not isinstance(name, str) or Path(name).name != name or not name.endswith(".safetensors"):
            raise ValueError("Unsafe or invalid shard name")
        p = root/name
        if not p.is_file() or not p.stat().st_size:
            raise ValueError(f"Missing checkpoint shard: {name}")

def check_skill(folder, *, require_registry=False, namespace=None, registry=None):
    """Bind both files to the reviewed repo bytes; verify CLI-origin metadata if required."""
    folder = Path(folder)
    name = folder.name
    load_contract(folder)
    files = inventory(folder)
    if set(files) not in (SKILL_FILES, SKILL_FILES | {META}):
        raise ValueError(f"Unexpected package content: {name}")
    for rel in SKILL_FILES:
        if files[rel]["sha256"] != digest(ROOT/"skills"/name/rel):
            raise ValueError(f"Unreviewed package bytes: {name}/{rel}")
    metadata = None
    if META in files:
        raw = json.loads((folder/META).read_text(encoding="utf8"))
        if (raw.get("slug") != name or raw.get("version") != VERSION
                or raw.get("source") != "skillhub"
                or not raw.get("registry") or not raw.get("namespace") or not raw.get("fingerprint")):
            raise ValueError(f"Invalid SkillHub provenance: {name}")
        if (namespace and raw["namespace"] != namespace
                or registry and raw["registry"].rstrip("/") != registry.rstrip("/")):
            raise ValueError(f"SkillHub source mismatch: {name}")
        if not isinstance(raw.get("files"), dict):
            raise ValueError("Missing CLI file hashes")
        for rel in SKILL_FILES:
            if str(raw["files"].get(rel, "")).removeprefix("sha256:") != files[rel]["sha256"]:
                raise ValueError(f"CLI metadata digest mismatch: {name}/{rel}")
        metadata = {k: raw[k] for k in ("registry", "namespace", "slug", "version", "fingerprint")}
    elif require_registry:
        raise ValueError(f"Registry installation metadata required: {name}")
    return metadata

def verify_skill_dir(root, *, require_registry=False, namespace=None, registry=None):
    root = Path(root)
    if not root.is_dir() or root.is_symlink():
        raise ValueError("Missing skills directory")
    if {p.name for p in root.iterdir()} != set(SCHEMAS):
        raise ValueError("Skill directory must contain exactly the four reviewed packages")
    return {name: check_skill(root/name, require_registry=require_registry,
                             namespace=namespace, registry=registry) for name in sorted(SCHEMAS)}

def install_skillhub(dest, namespace, registry, cli="skillhub"):
    """Explicit online step. Uses official CLI, already configured credentials; never publishes."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", namespace):
        raise ValueError("Invalid SkillHub namespace")
    parsed = urlsplit(registry)
    if parsed.scheme not in {"https", "http"} or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("Use an explicit registry URL without credentials")
    if parsed.scheme != "https" and parsed.hostname not in {"localhost","127.0.0.1","::1"}:
        raise ValueError("Non-local registry must use HTTPS")
    if Path(dest).exists():
        raise ValueError("Install destination must not exist")
    parent = Path(dest).resolve().parent
    parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="skillbox-install-", dir=parent) as tmp:
        stage = Path(tmp)/"skills"
        stage.mkdir()
        for name in sorted(SCHEMAS):
            subprocess.run([cli, "install", f"@{namespace}/{name}", "--version", VERSION,
                            "--dir", str(stage), "--registry", registry, "--json"], check=True)
        result = verify_skill_dir(stage, require_registry=True, namespace=namespace, registry=registry)
        stage.rename(dest)
    return result

def stage_bundle(dest, model=None, skills=None, *, require_registry=False, image_digest=None, model_id=None, model_revision=None):
    """Copy actual bytes (dereference HF snapshot file symlinks), then hash every asset."""
    dest = Path(dest).resolve()
    if dest.exists():
        raise ValueError("Bundle destination must not exist")
    if model and (dest.is_relative_to(Path(model).resolve()) or Path(model).resolve().is_relative_to(dest)):
        raise ValueError("Model source and bundle must be separate directories")
    if image_digest and not re.fullmatch(r"sha256:[0-9a-f]{64}", image_digest):
        raise ValueError("Image digest must be sha256: followed by 64 hex digits")
    if (model_id or model_revision) and not model:
        raise ValueError("Model identity requires local model assets")
    if model_revision and not re.fullmatch(r"[0-9a-f]{40,64}", model_revision):
        raise ValueError("Use immutable model commit revision, not a branch name")
    if require_registry and skills is None:
        raise ValueError("Choose a real installed SkillHub skills directory")
    skills = Path(skills or ROOT/"skills").resolve()
    provenance = verify_skill_dir(skills, require_registry=require_registry)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="skillbox-stage-", dir=dest.parent) as tmp:
        stage = Path(tmp)/"bundle"
        stage.mkdir()
        shutil.copytree(skills, stage/"skills")
        if model:
            # Reject directories/special symlinks; legitimate HF cache shard links are files.
            source = Path(model).resolve()
            for p in source.rglob("*"):
                if p.is_symlink() and not p.resolve().is_file():
                    raise ValueError(f"Unexpected model symlink: {p}")
                if not p.is_file() and not p.is_dir():
                    raise ValueError(f"Unexpected model file type: {p}")
            check_model(source)
            shutil.copytree(source, stage/"model")
            check_model(stage/"model")
        lock = {"schema": 1, "mode": "real-local-model" if model else "mock-only",
                "image_digest": image_digest, "model_identity": {"id": model_id, "revision": model_revision} if model else None, "skill_source": "skillhub" if all(provenance.values()) else "bundled-or-mixed",
                "skill_provenance": provenance, "files": inventory(stage)}
        (stage/"bundle.lock.json").write_text(json.dumps(lock, indent=2, sort_keys=True)+"\n")
        stage.rename(dest)
    return lock

def verify_bundle(root, *, real=False, require_registry=False):
    root = Path(root).resolve()
    lockpath = root/"bundle.lock.json"
    if not lockpath.is_file() or lockpath.is_symlink():
        raise ValueError("Missing bundle lock")
    lock = json.loads(lockpath.read_text(encoding="utf8"))
    if lock.get("schema") != 1 or lock.get("mode") not in {"real-local-model","mock-only"}:
        raise ValueError("Unknown bundle format")
    current = inventory(root)
    current.pop("bundle.lock.json", None)
    if current != lock.get("files"):
        raise ValueError("Bundle integrity check failed (missing, modified, or extra file)")
    provenance = verify_skill_dir(root/"skills", require_registry=require_registry or lock.get("skill_source") == "skillhub")
    if provenance != lock.get("skill_provenance"):
        raise ValueError("Bundle provenance mismatch")
    if real and lock["mode"] != "real-local-model":
        raise ValueError("Mock bundle is not a real model bundle")
    if lock["mode"] == "real-local-model":
        check_model(root/"model")
    return lock

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    i = sub.add_parser("install-skills")
    i.add_argument("--dest", type=Path, required=True)
    i.add_argument("--namespace", required=True)
    i.add_argument("--registry", required=True)
    i.add_argument("--cli", default="skillhub")
    s = sub.add_parser("stage")
    s.add_argument("--dest", type=Path, required=True)
    s.add_argument("--model", type=Path)
    s.add_argument("--skills", type=Path)
    s.add_argument("--require-registry", action="store_true")
    s.add_argument("--image-digest")
    s.add_argument("--model-id")
    s.add_argument("--model-revision")
    v = sub.add_parser("verify")
    v.add_argument("--bundle", type=Path, required=True)
    v.add_argument("--real", action="store_true")
    v.add_argument("--require-registry", action="store_true")
    a = p.parse_args()
    if a.command == "install-skills":
        out = install_skillhub(a.dest, a.namespace, a.registry, a.cli)
    elif a.command == "stage":
        out = stage_bundle(a.dest, a.model, a.skills, require_registry=a.require_registry, image_digest=a.image_digest, model_id=a.model_id, model_revision=a.model_revision)
    else:
        out = verify_bundle(a.bundle, real=a.real, require_registry=a.require_registry)
    print(json.dumps({k: v for k,v in out.items() if k != "files"}, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
