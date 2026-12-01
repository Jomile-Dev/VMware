$h = Get-VMHost -Name <esxi-host>
$esxcli = Get-EsxCli -VMHost $h -V2

# Adapters and how PowerCLI types them
Get-VMHostHba -VMHost $h | Select-Object Device, Type, Model, Status

# Adapters as ESXi sees them
$esxcli.storage.core.adapter.list.Invoke() |
    Select-Object HBAName, Driver, LinkState, Description

# A few paths: which adapter, transport and plugin
$esxcli.storage.core.path.list.Invoke() |
    Select-Object -First 6 Device, Adapter, Transport, State, RuntimeName

# Is it NVMe? (empty or an error means no NVMe)
$esxcli.nvme.controller.list.Invoke() |
    Select-Object -First 4 Name, Adapter, TransportType, IsOnline
