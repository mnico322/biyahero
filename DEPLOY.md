# Publish Biyahero — team demo

## 1. Push the prepared project to GitHub

Keep the repository private. The ZIP has the contents of the repository at its root; do not upload the ZIP itself. Do not upload your old `sakay.db`, Python caches, or credentials. This is a clean demo and does not migrate old accounts.

Windows PowerShell, assuming the deployment ZIP is saved in Downloads and the target folder does not already exist:

```powershell
cd "$HOME\Downloads"
git clone https://github.com/mnico322/biyahero.git biyahero-deploy
cd biyahero-deploy
Expand-Archive -LiteralPath "$HOME\Downloads\biyahero-deployment.zip" -DestinationPath . -Force
git status --short
git add .
git diff --cached --stat
git commit -m "Prepare Biyahero team demo for Streamlit Cloud"
git branch -M main
git push -u origin main
```

If the repository already has project files, inspect the changes before committing. Do not force-push. If the remote rejects the push, reconcile changes first. If a database or secrets were previously committed, removing them from this new ZIP does not remove them from Git history. Rotate exposed credentials and clean the history as appropriate.

## 2. Deploy on Streamlit Community Cloud

Visit https://share.streamlit.io/ and sign in with GitHub. Select Create app / deploy from GitHub. Grant Streamlit access to the private repository if prompted.

- Repository: `mnico322/biyahero`
- Branch: `main`
- Main file path: `app.py`
- Python: `3.12` (Advanced settings)
- App URL: choose `biyahero-tgic` or another available subdomain.

In Advanced settings → Secrets, enter the following, replacing the placeholder with a strong unique password of at least 16 characters (never reuse your personal password):

```toml
[demo_reviewer]
username = "admin"
password = "REPLACE_WITH_A_LONG_UNIQUE_PASSWORD"
```

Deploy. The first app load seeds illustrative fare and fleet data and creates the reviewer from your private configuration. Normal passenger/driver accounts are created through the app. The reviewer secret is never committed to GitHub. The bootstrap does not overwrite an existing reviewer's password; to change it in an existing database use a new unique reviewer username, or reset the demo database deliberately (which loses demo records). A fresh database always uses the currently configured secrets.

## 3. Share privately

Open App settings → Sharing, restrict the app to invited viewers, and add your teammates' email addresses. Send them the actual URL shown by Streamlit. They do not need GitHub repository access. Community Cloud currently restricts private-repository deployments; if your CAPES app already uses that allowance, do not make it or Biyahero public without checking whether this is appropriate. See https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app.

## 4. Verify the demo on two devices

1. On device A, register a driver account with a unique demo password. Register a fictional plate such as `TEST 123`, route UP Campus–Katipunan, direction Shuster Gate, traditional jeep.
2. On device B, sign in as `admin` using the reviewer secret. In Fares & review, approve the fictional jeep for demo purposes. Do not claim real-world operator verification.
3. On A, enter 4 available seats and ETA 2 minutes, and save. On B, sign out of admin and select Shuster Gate → Katipunan, disable sample jeeps and tap Find my route.
4. On A, set Full na and save. On B, wait for the 30-second page refresh or manually refresh. The verified jeep should no longer be available for boarding. Reopen seats and repeat for Huling sakay.
5. Check map rendering, boarding-area photos, and mobile navigation on both devices. Actual driver positions are not GPS-tracked and do not appear as invented live map pins.

## Limitations

SQLite is shared across browser sessions connected to the same running app instance. Cloud local files can be lost when the instance is recycled, rebuilt or redeployed. Do not use real passenger data, personal passwords or actual driver records for this temporary demo. For production or long-term durable storage, migrate to a managed database and add production authentication and verified GPS/operator data.

Local run: `python -m pip install -r requirements.txt` then `python -m streamlit run app.py`. The original CLI `python core.py create-admin` still works locally. Full test suite: `python -m unittest -v tests.py`.
