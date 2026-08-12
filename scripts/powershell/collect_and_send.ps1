# collect_and_send.ps1
#
# Runs LOCALLY on the VBR server (not the WebPage VM). Collects
# backup job data using Veeam's own PowerShell module, converts it
# to the JSON shape the dashboard's /ingest endpoint expects, and
# sends it over HTTP.
#
# No PowerShell Remoting, no WinRM, no subprocess on the Flask side -
# this script is a plain, self-contained thing an engineer runs
# manually on the VBR server whenever they're doing the monthly
# compliance check.

# ---- CONFIG: fill these in for your environment ----
$WebPageUrl = "http://<WEBPAGE-VM-IP>:5000/ingest"   # TODO: real WebPage VM address
$IngestKey  = "<SAME-SECRET-AS-INGEST_SECRET>"        # TODO: must match config/settings.py's INGEST_SECRET
# -----------------------------------------------------

# --- Step 1: collect job info ---
# NOTE: this project's mini test environment appears to have ~1 VM
# per job (VM count: 1 in most jobs we observed), so job Name is
# used here as a stand-in for vm_name. If your real environment has
# multiple VMs per job, this needs a different approach (e.g.
# Get-VBRJobObject to list actual VM names per job) - revisit once
# that's confirmed against real data.
$jobs = Get-VBRJob

$vmInventory = $jobs | ForEach-Object {
    @{ vm_name = $_.Name }
}

# --- Step 2: collect session (run history) info ---
# CreationTime and EndTime are confirmed real properties per
# Veeam's official PowerShell reference. Result is strongly implied
# by Veeam's own docs (filtering sessions "by result", "Warning
# Status" examples) but wasn't personally verified against real
# data yet, since no sessions existed at the time this was written.
# Once real sessions exist, run:
#     Get-VBRBackupSession | Get-Member
# to confirm this is correct, and adjust if needed.
$sessions = Get-VBRBackupSession

$backupStatus = $sessions | ForEach-Object {
    $lastRunTime = if ($_.EndTime) { $_.EndTime } else { $_.CreationTime }

    @{
        vm_name         = $_.Name            # TODO: confirm this matches the job's Name above
        job_name        = $_.Name
        last_run_status = $_.Result.ToString()
        last_run_time   = $lastRunTime.ToString("yyyy-MM-ddTHH:mm:ss")
    }
}

# --- Step 3: build the payload matching the /ingest contract ---
$payload = @{
    vm_inventory  = $vmInventory
    backup_status = $backupStatus
} | ConvertTo-Json -Depth 5

# --- Step 4: send it to the dashboard ---
try {
    $response = Invoke-RestMethod `
        -Uri $WebPageUrl `
        -Method Post `
        -Headers @{ "X-Ingest-Key" = $IngestKey } `
        -ContentType "application/json" `
        -Body $payload

    Write-Host "Success: sent data for $($response.vm_count) VM(s)." -ForegroundColor Green
}
catch {
    Write-Host "Failed to send data to dashboard:" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
}
