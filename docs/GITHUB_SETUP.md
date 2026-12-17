# Private GitHub setup

Create an empty **private** repository in GitHub named `sdn-network-automation-lab`, without initializing README/license. Extract the ZIP and open a terminal inside the named directory (the directory with README.md).

```bash
git init
git add .
git status --short
git diff --cached --stat
git commit -m "Initial portfolio release candidate"
git branch -M main
git remote add origin https://github.com/edmundito012/sdn-network-automation-lab.git
git push -u origin main
```

Check Actions and read the actual run results. Do not mark the build passing unless the workflow succeeds. Run manual integration/external-data workflow if relevant. Once the publication checklist is cleared, review the entire git history before changing visibility. Consider tag v0.1.0 only after confirmation; no deployment or public publication is automated.
