import os
import sys

path = os.path.expanduser("~/.dsh/.credentials.yaml")
key = os.environ.get("NINEROUTER_API_KEY", "").strip()
if not key:
    sys.exit("NINEROUTER_API_KEY is empty")

text = open(path).read()

# Locate (or create) the top-level refs: block and upsert one line in it.
lines = text.splitlines(keepends=True)
out, in_refs, done, has_refs = [], False, False, False
for line in lines:
    if not line.strip() or line.lstrip().startswith("#"):
        out.append(line)
        continue
    if line.startswith("refs:"):
        in_refs, has_refs = True, True
        out.append(line)
        continue
    if line[0] not in " \t" and not line.startswith("-"):
        in_refs = False
    if in_refs and ":" in line:
        name = line.split(":", 1)[0].strip()
        if name == "NINEROUTER_API_KEY":
            out.append(f"  NINEROUTER_API_KEY: {key}\n")
            done = True
            continue
    out.append(line)

if not has_refs:
    out.insert(0, "refs:\n")
if not done:
    # append inside refs: right after its header
    for i, line in enumerate(out):
        if line.startswith("refs:"):
            out.insert(i + 1, f"  NINEROUTER_API_KEY: {key}\n")
            break

tmp = path + ".tmp"
with open(tmp, "w") as f:
    f.write("".join(out))
os.chmod(tmp, 0o600)
os.replace(tmp, path)

# Verify by re-reading, without printing the value.
import re
txt = open(path).read()
m = re.search(r"^\s*NINEROUTER_API_KEY:\s*(\S+)\s*$", txt, re.M)
print("credential written:", bool(m), "| length:", len(m.group(1)) if m else 0)
print("file mode:", oct(os.stat(path).st_mode)[-3:])
print("records preserved:", "records:" in txt)
