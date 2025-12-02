# How to create a Google Gemini API key and update `.env` securely

Follow these steps to create an API key for Google Gemini (GenAI) and securely configure your local project.

Prerequisites
- You must have access to a Google Cloud project with billing enabled.
- You should have the `gcloud` CLI installed if you prefer command-line operations.

## 1) Open the Credentials page
- Option A (browser): Open
  `https://console.cloud.google.com/apis/credentials?project=YOUR_PROJECT_ID`
- Option B (PowerShell helper in this repo):
  ```powershell
  Set-Location 'C:\path\to\skin-disease-detector'
  .\tools\open_gcp_console.ps1 YOUR_PROJECT_ID
  ```

## 2) Create an API Key
1. Click **Create Credentials** → **API key**.
2. Copy the generated API key (you'll paste it into `.env`).

## 3) Restrict the API key (strongly recommended)
1. After creating the key, click **Edit API key**.
2. Under **Application restrictions**: set to **IP addresses (web servers, cron jobs, etc.)** if you run from a stable server, **HTTP referrers** for browser apps, or leave unrestricted for local dev (not recommended).
3. Under **API restrictions**: choose **Restrict key** and select the APIs you need. For Gemini/GenAI, allow the **Gen AI API** or the relevant `generativelanguage.googleapis.com` API.
4. Save.

## 4) Ensure the correct APIs are enabled and billing is active
- In the Cloud Console, go to **APIs & Services** → **Library** and enable:
  - `Gen AI API` (or `Generative Language API` / `generativelanguage.googleapis.com`)
- Ensure Billing is enabled for the project (Billing → Overview).

## 5) Update your local `.env` (securely)
- Create or update `.env` in the project root (do NOT commit it).
- Example `.env` contents:
  ```text
  GEMINI_API_KEY=YOUR_NEW_API_KEY_HERE
  GEMINI_USE_STUB=0
  GEMINI_AUTO_FALLBACK_STUB=1
  ```

- Add `.env` to `.gitignore` if not already present:
  ```gitignore
  .env
  ```

- PowerShell secure write (overwrites or creates `.env`):
  ```powershell
  # Replace the key value below
  $key = 'YOUR_NEW_API_KEY_HERE'
  "GEMINI_API_KEY=$key" | Out-File -Encoding utf8 -NoNewline .\.env
  "`nGEMINI_USE_STUB=0" | Out-File -Encoding utf8 -Append .\.env
  "`nGEMINI_AUTO_FALLBACK_STUB=1" | Out-File -Encoding utf8 -Append .\.env
  ```

- Alternatively, edit `.env` with your preferred editor and paste the key.

## 6) Verify the key with the included test script
- From the project root run (PowerShell):
  ```powershell
  Set-Location 'C:\path\to\skin-disease-detector\skin-disease-detector'
  python tools\check_gemini_key.py
  ```

- Exit codes from `tools/check_gemini_key.py`:
  - `0` => API call succeeded (key works)
  - `2` => No key found (Config.GEMINI_API_KEY empty)
  - `3` => Quota exhausted (429 RESOURCE_EXHAUSTED)
  - `4` => Other API error

## 7) Notes and best practices
- Rotate keys periodically and revoke old keys.
- Restrict keys by API and application whenever possible.
- For production, prefer using a service account with appropriate roles instead of an API key.

If you want, I can:
- Add a script that updates `.env` interactively (PowerShell) so you can paste the key securely.
- Walk you through enabling billing and checking quota in the Cloud Console.
