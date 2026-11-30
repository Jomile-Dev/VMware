Redfish BMC management pack for Aria Operations 8.10+ (one pack for Dell iDRAC9 and HPE iLO5)

FILES
  RedfishBmc_1.0.0.pak      the pack (upload via Aria Ops GUI: Integrations > Repository > Add)
  redfish-bmc-image.tar     the adapter container image the pack runs
  finalize_pak.py           points the .pak at YOUR registry (Python 3, no extra modules)

IMPORTANT: THE GUI UPLOAD ALONE IS NOT ENOUGH
  This pack is built with the Integration SDK, so its adapter is a container. The .pak only names the
  registry, repository and image digest; the Cloud Proxy pulls the image from that registry.
  As delivered, the .pak points at registry.local:5000, a throwaway build registry that exists nowhere.
  Uploaded as-is, it will likely install, but adapter instances will not start.

ONE-TIME SETUP (needs a registry the Cloud Proxy can pull from)
  1. docker load -i redfish-bmc-image.tar
  2. docker tag redfish/redfish-bmc:1.0.0 <registry>/<path>/redfish-bmc:1.0.0
  3. docker push <registry>/<path>/redfish-bmc:1.0.0          # note the "digest: sha256:..." it prints
  4. python3 finalize_pak.py RedfishBmc_1.0.0.pak --registry <registry[:port]> \
         --repository <path>/redfish-bmc --digest sha256:<digest from step 3>
  5. In the Aria GUI upload RedfishBmc_1.0.0_final.pak, then add one account per BMC:
     BMC Host (iDRAC/iLO address) + a read-only BMC account. Vendor is detected automatically.

KNOWN LIMITS
  - Never run against a real BMC or installed in Aria 8.18; tested only against a local Redfish stub
    (SDK container test + validator passed for both iDRAC and iLO data).
  - Image built on a sandbox base WITHOUT the official Debian security-update layer (apt unreachable)
    and with pip index disabled. For a compliance-sensitive site, rebuild with mp-build on a
    networked machine from the source repo.
  - Wrong BMC password: not retried within a run, but retried every cycle -> BMC account lockout risk.
