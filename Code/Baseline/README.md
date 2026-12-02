# VCF on VxRail Validation Toolkit

## Purpose

This is a read-only, menu-driven PowerCLI validation framework for five VCF on VxRail domains:

- Management: `abc21-m01-cl01`
- Workload 01: `abc21-w01-cl01`
- Workload 02: `abc21-w02-cl01`
- Workload 03: `abc21-w03-cl01`
- Workload 04: `abc21-w04-cl01`

The real vCenter names should be entered in the **Environment Configuration** section near the top of the PowerShell script.

## Authentication

The script prompts once:

```powershell
$Credential = Get-Credential -Message 'Enter vCenter credentials'
```

The same credential is reused for each selected vCenter.

A credential can also be supplied when launching the script:

```powershell
$Credential = Get-Credential

.\Test-VcfVxRailValidation.ps1 `
  -Credential $Credential `
  -OutputRoot C:\VCF-Validation
```

## Run the script

```powershell
.\Test-VcfVxRailValidation.ps1
```

Optional:

```powershell
.\Test-VcfVxRailValidation.ps1 `
  -OutputRoot C:\VCF-Validation `
  -SkipCertificateCheck
```

## Operation menu

```text
1. Standard sanity check
2. Create baseline
3. Validate relocated host
4. Post-migration validation
5. Exit
```

## Cluster selection

The script shows all configured clusters:

```text
1. abc21-m01-cl01
2. abc21-w01-cl01
3. abc21-w02-cl01
4. abc21-w03-cl01
5. abc21-w04-cl01
A. All clusters
```

Examples:

- `1` checks Management only.
- `3` checks Workload 02 only.
- `1,3,5` checks three selected clusters.
- `A` checks all five clusters.

## Host scope

### Standard sanity check

Validates every ESXi host in every selected cluster.

### Create baseline

Captures every ESXi host in every selected cluster.

### Validate relocated host

Connects to the selected cluster, displays the hosts in that cluster, and asks the operator to choose one host. Only that host is validated against its baseline.

### Post-migration validation

Validates every ESXi host in every selected cluster and compares each host with its baseline.

## Evidence collected

Per cluster:

- distributed port groups
- recent warning and error events
- vSAN health
- vSAN resynchronisation state: `Get-VsanResyncingComponent`, then `Get-VsanResyncingOverview`, then `esxcli vsan debug resync summary get` on one host, using the first that works

Per host:

- host summary
- physical NIC state
- physical NIC speed and MAC
- LLDP/CDP neighbour data
- VMkernel interfaces
- vSAN, vMotion and management VMkernel roles
- distributed switch uplink mappings
- virtual machine network mappings
- vSAN VMkernel ping checks
- datastores (vSAN, VMFS, NFS): mount and access state, backing LUN or export
- datastore count, and shared datastores compared with the other hosts in the cluster
- Fibre Channel HBAs: status, speed, WWNs
- Fibre Channel LUN paths: LUN number, path policy, total, active, standby and dead paths, HBAs used, and each path (HBA -> array target port, state)
- APD, PDL, lost-path and lost-redundancy storage events
- baseline differences
- readiness checks
- HTML report per host, including before/after **Storage adapters** and **Storage devices** tables

## Output structure

```text
C:\VCF-Validation
├── Sanity-Checks
│   └── vcenter-name
│       └── cluster-name
│           └── YYYYMMDD-HHMMSS
│               ├── Cluster
│               └── Hosts
│                   ├── esx01
│                   ├── esx02
│                   └── esx03
├── Baselines
│   └── vcenter-name
│       └── cluster-name
│           └── YYYYMMDD-HHMMSS
├── Migration
│   └── vcenter-name
│       └── cluster-name
│           ├── Hosts
│           └── Post-Migration
└── Run-Summaries
    └── <Mode>-<yyyyMMdd-HHmmss>-<clusters>[-<host>]
        ├── index.html
        └── Validation-Summary.csv
```

Run-summary folders are named after what was run, for example `SanityCheck-<timestamp>-All` or `ValidateHostMove-<timestamp>-w03-<host>`. The `index.html` lists each cluster by display name and every host by name, coloured by result, with a link to that host's report.

## Baseline path

Relocated-host and post-migration validation require the complete baseline folder for the relevant vCenter and cluster: the **timestamp folder** that contains `Hosts\`.

Example:

```text
C:\VCF-Validation\Baselines\test-w02-vc.test.test\abc21-w02-cl01\20260717-140000
```

Do not use:

- a `Run-Summaries` folder (no `Hosts\` folder, so every comparison reports `Baseline file was not found`)
- the `Baselines`, vCenter or cluster folder above the timestamp folder
- another cluster's baseline

A baseline taken for **All** clusters still writes one timestamp folder per cluster, and each cluster has its own timestamp. Use the folder for the cluster being validated. The `Output` column of that run's `Run-Summaries\...\Validation-Summary.csv` lists every cluster's baseline path.

**Post-migration with All selected** asks for a baseline once per cluster, as each cluster starts. Stay at the console and paste the matching cluster's folder at each prompt.

The script only checks that the path exists. It does not check that the folder belongs to the right cluster.

## SAN (Fibre Channel) checks

Each host writes `Datastores.csv`, `FC-HBAs.csv` and `FC-LUN-Paths.csv`.

| Check | Result |
|---|---|
| Datastore not mounted or not accessible on the host | FAIL |
| Shared datastore that most peer hosts see is missing on this host | FAIL |
| FC HBA not `online` and still has LUN paths (was in use) | FAIL |
| FC HBA not `online` with no LUN paths (left off on purpose) | INFO |
| FC LUN with a dead path or no active path | FAIL |
| FC LUN below `$ExpectedFcPathsPerLun` (when set above 0) | WARN |
| FC LUN with only one path (no redundancy) | WARN |
| FC LUN with every path on one HBA (host has 2+ online HBAs) | WARN |
| Online FC HBAs present but no FC LUNs visible | WARN |
| APD / PDL / lost-redundancy event in the last `$StorageEventHours` hours | WARN |

Baseline comparison (relocated-host and post-migration modes) FAILs when a datastore, HBA or LUN from the baseline is missing, or when a LUN's path count, dead paths, path policy or HBAs have changed, or an HBA's WWN, status or speed has changed.

Baselines taken before this version have no SAN files, so the SAN comparison reports `Baseline file was not found`. Take a new baseline before the server move.

Rescan storage on a moved host before validating it, so path counts are current.

The **Storage devices** table shows `(no VMFS datastore)` for LUNs that hold no VMFS datastore (vCenter shows these as **Not Consumed**), usually RDMs or unused LUNs.

On Emulex `lpfc` HBAs, extra vmhbas that share a WWN with another vmhba are usually the NVMe-over-FC function of the same port; they show `Usage=no LUN paths` for SCSI LUNs.

## Tunables

Edit these near the top of the script, in the **OPTIONAL CHECK TUNABLES** block.

| Variable | Default | Purpose |
|---|---|---|
| `$JumboFrameSize` | `8972` | Payload for the don't-fragment jumbo vmkping (9000 MTU - 28). |
| `$CertExpiryWarnDays` | `60` | WARN when the ESXi host certificate expires within this many days. |
| `$VsanN1SafetyFactor` | `1.25` | vSAN free space must exceed one host's raw share x this factor. Use `2.5` for an N-2 estimate (2 hosts x 1.25). |
| `$ExpectedFcPathsPerLun` | `0` | Expected FC paths per LUN. `0` turns the fixed check off; the baseline comparison still flags changes. |
| `$StorageEventHours` | `24` | How far back to look for APD / PDL / lost-redundancy events. |
| `$HostOnlyDatastorePattern` | `'service-datastore'` | Regex for per-host datastores (VxRail service datastore) left out of the peer comparison. `''` includes everything. |

### vSAN N-1 headroom estimate

`one host's share = vSAN raw capacity / hosts in cluster`, and free space must be at least `share x $VsanN1SafetyFactor`. Capacity, free space and host count are read live from vCenter on every run. The result is INFO or WARN, never FAIL.

It is an estimate: it ignores dedupe/compression, storage policy, component layout and the vSAN reserves, and it counts hosts in maintenance mode. For a real answer, use vSAN's **Data Migration Pre-check** for the host. vSAN's own N-1 reservation is **Host Rebuild Reserve** (Cluster > Configure > vSAN > Services > Reservations and Alerts), which covers a single host only.

## Results and errors

- **Maintenance mode** is not a failure. `vCenter connection` passes for `Connected` and `Maintenance`, and a separate `Maintenance mode` INFO row reminds you to exit it.
- **Could not read** something (vSAN resync, a vmkping that could not be run) is reported as **WARN** with the reason and what to check by hand. **FAIL** is kept for real problems: a lost path, a missing datastore, packet loss, a baseline difference.
- **A script error on one host** marks that host `NOT READY`, prints the error with the function and line number, and carries on with the next host. The cluster summary shows the error against that host.
- **A cluster-level failure** (vCenter connection, cluster not found) prints a `VALIDATION FAILED` block with the stage, message and position, shows the cluster as `FAILED` in the run summary, and carries on with the next cluster.
- Evidence that could not be collected (LLDP/CDP, VDS uplinks, port groups, events, resync CSV) prints a yellow warning; the checks still run.

## Important limitations

- The script is read-only.
- It does not place hosts into maintenance mode.
- It does not remove hosts from maintenance mode.
- It does not change networking or vSAN configuration.
- A missing LLDP/CDP neighbour is reported as `WARN`, because LLDP/CDP may be disabled.
- PowerCLI vSAN cmdlet availability varies by installed version.
- Review the baseline before treating it as authoritative.
- Test the toolkit against the exact production versions before relying on it during a migration.
