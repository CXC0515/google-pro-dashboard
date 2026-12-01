# Setup From Scratch (`Google AI Pro Dashboard`)

This guide walks any new user from a fresh `git clone` to a fully running **Google AI Pro Dashboard** (`http://127.0.0.1:7788`) with **Antigravity 2.0**, **Agy Lens**, **Colab L4 auto-stop**, **Google Drive Shared Memory Bus**, and **GCP \$10 Credits × Vertex AI 99% Budget Guard**.

## 1. Prerequisites

- **OS**: macOS (recommended for native `launchd` service & `agent-desktop`) or Linux.
- **Python**: `>= 3.11` (macOS users can install `python3.12` via `uv` or Homebrew).
- **Antigravity 2.0**: Signed in with your Google AI Pro (or Ultra) account.

## 2. Clone & Bootstrap

```bash
git clone https://github.com/CXC0515/google-pro-dashboard.git
cd google-pro-dashboard

# Minimal (stdlib only, no third-party wheels)
./scripts/bootstrap.sh --minimal

# Recommended Pro stack (agy-lens + 5h wakeup + apprise + skills)
./scripts/bootstrap.sh --with-wheels --with-skills

# Full install + register background service
./scripts/bootstrap.sh --all --start-service
```

Start or restart the cockpit:

```bash
# Background daemon service
pro service restart
# (Or run directly without PATH setup: ./bin/fleet service restart)

# Foreground mode (if not installed as a service)
pro daemon
```

Open **http://127.0.0.1:7788** in your browser.

## 3. Connect Optional Compute Pools

1. **Colab GPU (200 CU/mo)**:
   - Run `colab usage` once in terminal to complete OAuth login.
   - Run GPU scripts safely with mandatory auto-stop:
     ```bash
     pro colab-run --gpu L4 your_script.py
     ```
2. **GCP Monthly Credits ($10/mo)**:
   - Claim your monthly credit in [Google Developer Program](https://developers.google.com/program) or [Google AI Studio](https://aistudio.google.com/) and link it to a Cloud Billing Account.
   - Run `pro gcp-login` once, then `pro sync-gcp-credits` (or click the sync button on the GCP widget).
   - Non-USD billing accounts (e.g. `JPY`) are automatically converted to USD for the main meter while preserving native currency details in the grants table.
3. **Flow Credits (optional)**:
   - Run `gflow auth login`. Once connected, the Overview widget strip automatically expands from 4 tiles to 5 tiles.
4. **Push Alerts (optional)**:
   - Open Settings (`S`) in the dashboard and fill in an Apprise URL (e.g. `tgram://BOT_TOKEN/CHAT_ID` or `bark://...`), then click **Test Alert**.
5. **macOS Desktop Automation (`agent-desktop`, optional)**:
   - Run `agent-desktop status`; if Accessibility or Screen Recording is `denied`, run `agent-desktop permissions --guide` and enable permissions for Terminal and Antigravity.

## 4. Connect the Google Drive Shared Memory Bus (AI Studio Web Reviews)

1. Install **Google Drive for Desktop** (`brew install --cask google-drive`) and sign in.
2. During onboarding, **click Skip** on the computer folder sync screen (`Documents / Desktop / Downloads`). Never sync `.git` or `node_modules` via Drive backup.
3. Create `My Drive/AI-Projects/_REGISTRY.md` and per-project folders (`00_CODEBASE_SNAPSHOT.md`, `01_ARCHITECTURE.md`, `02_HANDOFF.md`, `INBOX.md`, `04_DELIVERY/`).
4. Symlink `.ai` into your local repo and exclude it locally:
   ```bash
   ln -s ~/Library/CloudStorage/GoogleDrive-<email>/My\ Drive/AI-Projects/<project> /path/to/<project>/.ai
   echo ".ai" >> /path/to/<project>/.git/info/exclude
   ```
5. Optionally install a local `.git/hooks/post-commit` hook to refresh `.ai/00_CODEBASE_SNAPSHOT.md` and `_REGISTRY.md` automatically after every commit.

## 5. Configure Vertex AI 99% Budget Guard (Optional)

To spend your monthly `$10` credit on **Vertex AI** without ever unlinking billing manually:

```bash
brew install --cask google-cloud-sdk
gcloud auth login && gcloud auth application-default login
gcloud config set project <YOUR_PROJECT_ID>
gcloud billing projects link <YOUR_PROJECT_ID> --billing-account=<YOUR_BILLING_ACCOUNT_ID>
gcloud auth application-default set-quota-project <YOUR_PROJECT_ID>
gcloud services enable aiplatform.googleapis.com billingbudgets.googleapis.com cloudbilling.googleapis.com pubsub.googleapis.com cloudfunctions.googleapis.com run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com eventarc.googleapis.com cloudscheduler.googleapis.com serviceusage.googleapis.com --project=<YOUR_PROJECT_ID>
```

Create a monthly gross-spend budget (`--credit-types-treatment=exclude-all-credits`, matching your billing currency such as `10USD` or `1500JPY`) with 50% / 80% / 95% / 99% email + Pub/Sub notifications, deploy a minimal-privilege Cloud Function that disables `aiplatform.googleapis.com` at `>= 99%`, and schedule a Cloud Scheduler job on the 1st of each month (`5 0 1 * *`) to re-enable `aiplatform.googleapis.com`.

If triggered mid-month and you want to manually re-enable Vertex AI early:

```bash
gcloud services enable aiplatform.googleapis.com --project=<YOUR_PROJECT_ID>
```

## 6. Verification

```bash
pro doctor
python3 -m unittest discover -s tests -v
```
