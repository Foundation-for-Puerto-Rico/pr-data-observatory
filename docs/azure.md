# Hosting on Azure

The observatory is served by Azure Static Web Apps at `https://observatory.foundationpr.org/`. It moved from GitHub Pages in three phases:

1. **The site (this document, done 2026-11-11).** Azure serves the `site/` folder, and the old GitHub Pages address redirects to it.
2. **Large data in Blob Storage.** Static Web Apps holds at most 500 MB for each environment on the Standard plan, and the site grows about 9 MB a week (45 MB on 2026-10-01, 82 MB on 2026-10-28). The six largest layers (`soils.geojson`, `landuse.geojson`, `places.json`, `catchments.geojson`, `flood.geojson`, `roads.bin`, about 73 MB) are served from Azure Blob Storage, as planned in `docs/proposal-2026-10.md`, section E, item 6. See [Large layers in Blob Storage (phase 2)](#large-layers-in-blob-storage-phase-2).
3. **Simulations.** A Container App that runs scenarios, linked to the site as its backend.

## Resources

| Resource | Name | Notes |
|---|---|---|
| Resource group | `rg-observatory-prod` (East US 2) | Separate from `rg-viewpr-prod`: VIEWPR is internal and on a compliance hold; the observatory is public. |
| Static Web App | `swa-observatory-prod` | Standard plan (SLA, 500 MB for each environment). Not connected to the repository: GitHub Actions deploys it with a token. |
| Storage account | `stobservatoryprod`, container `data` | Serves the large layers. Anonymous read of single files, no listing. Standard LRS, Hot tier. |

Tags on both: `Workload=Observatory`, `env=prod`, `CostCenter=RBDG-CIH`, and `Program=RBDG-CIH`. The resource group also lists its owners in `Owner`.

## Set up the site (phase 1)

These steps record how the site was set up, for a rebuild or a second environment. IT creates the resource group and the DNS record. You need the Contributor role on the resource group.

1. **Ask IT** to create `rg-observatory-prod` in East US 2 with the tags, and to give you Contributor on it.
2. **Create the Static Web App** without a repository, so that Azure does not commit a workflow to `main` or create a preview environment for every pull request:

   ```bash
   az staticwebapp create -n swa-observatory-prod -g rg-observatory-prod -l eastus2 --sku Standard --tags Workload=Observatory env=prod CostCenter=RBDG-CIH Program=RBDG-CIH
   ```

3. **Give the repository the deployment token.** The pipe sends the token straight into the secret, so no person sees it:

   ```bash
   az staticwebapp secrets list -n swa-observatory-prod -g rg-observatory-prod --query properties.apiKey -o tsv | gh secret set AZURE_STATIC_WEB_APPS_API_TOKEN -R Foundation-for-Puerto-Rico/pr-data-observatory
   ```

4. **Publish.** Run **Actions > Publish site > Run workflow**.
5. **Check the Azure address.** Get it with `az staticwebapp show -n swa-observatory-prod -g rg-observatory-prod --query defaultHostname -o tsv`. Open the map, 3D, a knowledge area, the dictionary, and a missing page (the 404 page must show its styles and working links).
6. **Ask IT for the DNS record:** a CNAME from `observatory.foundationpr.org` to the default hostname from step 5.
7. **Add the domain** once the record resolves. Azure issues the TLS certificate:

   ```bash
   az staticwebapp hostname set -n swa-observatory-prod -g rg-observatory-prod --hostname observatory.foundationpr.org
   ```

   The command registers the domain, then fails with `AuthorizationFailed` while it waits, because reading the operation's status needs a role on the subscription. Follow the domain with `az staticwebapp hostname list -n swa-observatory-prod -g rg-observatory-prod` instead: it goes from `Validating` to `Adding` to `Ready` in about 15 minutes. For a few more minutes after `Ready`, some requests still get Azure's default certificate.

## Large layers in Blob Storage (phase 2)

The large layers stay in the repository, and the scripts that build them do not change. At publish time, each redirect to `blob.core.windows.net` in `site/staticwebapp.config.json` names one layer. The **Move large layers to Blob Storage** step uploads that file gzip-compressed and leaves it out of the Static Web App upload. A visitor's request for `/data/<file>` gets a 302 redirect to the copy in Blob Storage.

To move another layer, add a redirect for it. To bring one back, remove its redirect.

The **Size check** step warns at 400 MB and stops publishing at 480 MB.

### Set up the storage account

You need the Contributor role on the resource group.

1. Create the account and the container:

   ```bash
   az storage account create -n stobservatoryprod -g rg-observatory-prod -l eastus2 --sku Standard_LRS --kind StorageV2 --access-tier Hot --min-tls-version TLS1_2 --allow-blob-public-access true --tags Workload=Observatory env=prod CostCenter=RBDG-CIH Program=RBDG-CIH
   az storage container create -n data --account-name stobservatoryprod --public-access blob --auth-mode key
   az storage cors add --services b --methods GET HEAD OPTIONS --origins '*' --allowed-headers '*' --max-age 3600 --account-name stobservatoryprod
   ```

2. Give the repository a write-only SAS for the container. The pipe sends it straight into the secret. It expires in one year: repeat this step before then.

   ```bash
   az storage container generate-sas -n data --account-name stobservatoryprod --permissions cw --expiry $(date -u -v+1y +%Y-%m-%d) --https-only -o tsv | gh secret set LARGE_LAYERS_SAS -R Foundation-for-Puerto-Rico/pr-data-observatory
   ```

3. Publish: run **Actions > Publish site > Run workflow**.

## How publishing works

`.github/workflows/pages.yml` runs on every push to `main` that touches `site/`, `connector/`, a source of the generated files (`dictionary_src/`, `i18n_src/`, the Python scripts) or the workflow itself. Its one job:

- **`azure`** runs the privacy checks on `places.json`, builds the [generated files](generated-files.md), checks the data contract, the Spanish and the page weights, and then uploads `site/` to the Static Web App with the `AZURE_STATIC_WEB_APPS_API_TOKEN` secret. Nothing reaches the site when a check fails.

## Security headers

Azure Static Web Apps adds four headers to every response by itself: `Strict-Transport-Security` (HTTPS only, with subdomains), `X-Content-Type-Options: nosniff`, `Referrer-Policy: same-origin` and `X-XSS-Protection`. `globalHeaders` in `site/staticwebapp.config.json` adds two more (checked 2026-12-18 against the live site; `tests/test_security_headers.py` keeps them):

- `Content-Security-Policy: object-src 'none'; base-uri 'self'; form-action 'self'`: no plugins, no `<base>` from another site, no form sent to another site. It does not list script, style or image sources: the pages load fonts, libraries, tiles and live feeds from the servers that `about.html` ("Privacy") names, and a full allow list needs its own testing on every page.
- `Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=()`: the pages use none of these. The test fails if a page starts to, so the policy is changed on purpose.

Framing stays open on purpose: `SHARE.md` tells partners how to embed a page with an `<iframe>`. To limit embedding to FPR's sites, add `frame-ancestors 'self' https://foundationforpuertorico.org https://*.foundationforpuertorico.org` to the policy (an FPR decision).

The site has no analytics. Adding a tool is an FPR decision (which tool, who owns the account, what it records); when one is added, update the Privacy section of `site/about.html` and its Spanish in `i18n_src/es/map.json` in the same PR.
