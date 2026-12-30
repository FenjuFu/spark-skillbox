# Spark SkillBox offline deployment

## 1. Online preparation only

Use the official AMD competition SGLang image that actually supports the Spark model and `spark25`.
Record the exact image repo digest and model commit (not a moving branch). Staging requires sufficient
disk for a second copy of the checkpoint. No image, model weights, private credentials or registry tokens
are uploaded to this GitHub repository.

Fetch your chosen released XHToken model from an authorized source before unplugging, preserving
`config.json`, `chat_template.jinja`, tokenizer files, safetensors and all index-listed shards. The model
asset check validates structure and checksums, not actual architecture or loadability. Store the image
for offline use with `docker save`; on the target import with `docker load` and verify its digest reference
is available. If the supplied image only has a local tag, ask the organizer to provide an immutable identity;
do not invent a digest or substitute an NVIDIA image.

### Real SkillHub distribution

Install the official CLI from the npm registry on an online preparation machine:

```bash
npm install -g @astron-team/skillhub@0.3.2
skillhub version
# Log in using the CLI's supported device login flow; do not paste tokens into source or logs.
skillhub login --registry https://skill.xfyun.cn
export SKILLHUB_NAMESPACE="<your personal namespace slug>"
```

Publish each package to the confirmed personal namespace, subject to the registry's review process.
Only publish to that namespace, never Global or enterprise namespaces without authorization.
Example (private visibility first; confirm the appropriate registry permission and visibility):

```bash
for skill in action-items csv-summary document-search text-stats; do
  skillhub publish "skills/$skill" --namespace "$SKILLHUB_NAMESPACE" \
    --visibility private --registry https://skill.xfyun.cn --changelog "Pre-competition v0.2.0"
done
```

Check the CLI help and actual review state; if the registry rewrites versions or slug names, do not bypass the
pinned-package check. Wait until the exact four 0.2.0 packages are installable. For judging, copy
installed assets, not a token or login session. The four private 0.2.0 packages were published and successfully reinstalled on 2026-12-30;
see the [actual verification run](https://github.com/FenjuFu/spark-skillbox/actions/runs/52706223475).
Keep the installed target private until authorized to distribute.

```bash
python3 -m skillbox.bundle install-skills --namespace "$SKILLHUB_NAMESPACE" \
    --registry https://skill.xfyun.cn --dest ./installed-skills
```

The staging command calls the official CLI for each exact coordinate and version, checks the registry
and namespace in installer-generated metadata, verifies package bytes against reviewed files and rejects
unrecognized files. It does not invent provenance, create a token, publish automatically or overwrite files.

### Create portable bundle

```bash
# Values come from the actual image/model staging process, not guessed identifiers.
export MODEL_PATH=/absolute/path/to/Spark-X2.6-4B
export IMAGE_DIGEST=sha256:<actual-64-hex-digest>
export MODEL_REVISION=<actual-model-commit>
python3 -m skillbox.bundle stage --dest ./offline-bundle \
    --model "$MODEL_PATH" --model-id XHToken/Spark-X2.6-4B --model-revision "$MODEL_REVISION" \
    --skills ./installed-skills --require-registry --image-digest "$IMAGE_DIGEST"
python3 -m skillbox.bundle verify --bundle ./offline-bundle --real --require-registry
```

If registry approval is pending, you can stage reviewed repo packages by omitting both
`--skills` and `--require-registry`: the lock explicitly labels them bundled, not registry sourced.
The bundle includes every staged byte's SHA-256 and size, source identity, and recorded image digest.
This is an integrity inventory, not a signed attestation of publisher identity.
Transfer the **repo at the intended commit**, the entire offline-bundle directory, and the preloaded AMD image.
Never put weights, credentials, or bundle into Git.

## 2. At the disconnected machine, on the supplied image

No download or package install is performed by either command below. The harness only requires Python
3.10+ standard library, the image must already contain SGLang and the AMD software stack.

```bash
bash scripts/start.sh --bundle ./offline-bundle --require-registry --check
bash scripts/start.sh --bundle ./offline-bundle --require-registry
# http://127.0.0.1:8080
```

The first command must return a successful end-to-end tool trace and the exact known CSV answer.
The second serves the web app locally. On-host mode assumes the host is actually disconnected; environment
flags and loopback checks alone do not sandbox every native dependency. For an explicit network-independent
GPU acceptance test use the container check:

```bash
export SGLANG_IMAGE='your/amd-image@sha256:<actual-64-hex-digest>'
export BUNDLE_PATH="$PWD/offline-bundle"
bash scripts/container-check.sh --require-registry
```

This runs Docker with `--pull never --network none`, read-only repo and bundle mounts, and AMD
`/dev/kfd`, `/dev/dri` devices. It runs the CLI check, not an externally exposed web server.
The target host must have matching drivers, Docker GPU permissions, an already-imported digest-pinned image,
and sufficient disk/memory. If AMD platform requirements differ, record the exact changes and re-test.
The GPU container path is implemented but has **not** been run in the current environment.

## 3. Acceptance evidence

- Local stdlib unit/integration tests: 25/25 passed.
- Native Spark API round trip: loopback HTTP test double, genuine local CSV execution, tool IDs and usage.
- Installed-package provenance: simulated CLI boundary fixture plus actual official CLI download of four private
  v0.2.0 packages, verified source bytes and metadata, registry-staged offline mock check (connected CI runner).
  [Registry evidence](../results/precompetition-registry-checks.json).
- Isolated namespace mock check: only loopback interface present, answer `revenue sum = 400`; no model.
- Real W7900D SGLang + Spark checkpoint + registry-installed bundle: pending. Run the check, save the real
  trace and record exact image, model revision, device and CLI installation metadata.
- `--mock` is opt-in; a missing or incompatible model causes failure rather than falling back.

## 4. Registry release from a connected CI runner (optional)

The [SkillHub registry release workflow](../.github/workflows/skillhub-release.yml)
packages the four exact versioned skills on every matching push; the preflight
installs the pinned official CLI but does not access account credentials.
Registry operations run **only** through an explicit manual dispatch on `main`.
Set repository Actions secrets `SKILLHUB_TOKEN` (short-lived, user-authorized) and
`SKILLHUB_NAMESPACE` (personal `usr-...` namespace). Never paste the token into
a commit, a public log, or the competition bundle. Remove the secret/revoke the
token after the intended operation.

Select `publish` with `all` (or select one package on recovery). Submissions are
private, no overwrite/retry is attempted, and a successful CLI exit indicates only
acceptance, not approval. Check the actual registry review state before retrying
or invoking `verify`; `verify` downloads all four exact packages, verifies their
CLI-generated provenance and executes the offline mock check using those installed bytes.
No registry artifacts or identity details are publicly uploaded as CI artifacts.
This path is distinct from actual GPU inference.
