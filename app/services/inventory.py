"""Deterministic, fictional DEMO DATA. No VMware connection is made."""
from functools import lru_cache

@lru_cache
def get_inventory() -> dict[str, list[dict]]:
    vcs = ["demo-vc01.example.test", "demo-vc02.example.test"]
    layout = [("DEMO-CL-PROD", "DEMO-DC-North", vcs[0]), ("DEMO-CL-DEV", "DEMO-DC-South", vcs[0]),
              ("DEMO-CL-APPS", "DEMO-DC-West", vcs[1]), ("DEMO-CL-DR", "DEMO-DC-West", vcs[1])]
    hosts = [{"Host": f"demo-esxi{i+1:02}.example.test", "Cluster": layout[i//2][0], "Datacenter": layout[i//2][1],
              "vCenter": layout[i//2][2], "CPU Cores": 32 if i % 3 else 48, "Memory GB": 512 if i % 2 else 768,
              "Version": "8.0 (demo)", "CPU Used %": [62, 48, 35, 27, 81, 74, 91, 0][i],
              "Memory Used %": [71, 66, 42, 39, 88, 69, 77, 0][i], "State": "Maintenance" if i == 7 else "Connected"} for i in range(8)]
    caps = [(10240, 7120), (8192, 3900), (20480, 11800), (10240, 8900), (6144, 2100), (16384, 7600)]
    stores = [{"Datastore": f"DEMO-DS{i+1:02}", "vCenter": vcs[i//3], "Type": "vSAN" if i % 3 == 2 else "VMFS",
               "Capacity GB": c, "Used GB": u, "Free GB": c-u} for i, (c, u) in enumerate(caps)]
    vms = []
    for i in range(30):
        h = hosts[i % 7]  # host 8 is in maintenance, so holds no VMs
        ds = [d for d in stores if d["vCenter"] == h["vCenter"]][i % 3]
        vms.append({"VM": f"demo-{['web','app','db','file','mon','test'][i%6]}-{i+1:02}",
                    "Power": "Off" if i % 6 == 5 else "On",
                    "Guest OS": ["Ubuntu 24.04", "Windows Server 2022", "RHEL 9"][i % 3],
                    "vCPU": [2, 4, 8][i % 3], "Memory GB": [8, 16, 32, 64][i % 4],
                    "Disk GB": 80 + (i % 5)*60, "Host": h["Host"], "Cluster": h["Cluster"],
                    "Datacenter": h["Datacenter"], "vCenter": h["vCenter"], "Datastore": ds["Datastore"],
                    "Port Group": f"DEMO-PG-{['WEB','APP','DB'][i%3]}"})
    clusters = [{"Cluster": c, "Datacenter": d, "vCenter": v,
                 "Hosts": sum(h["Cluster"] == c for h in hosts),
                 "VMs": sum(m["Cluster"] == c for m in vms)} for c, d, v in layout]
    vcenters = [{"vCenter": v, "Status": "Demo (not connected)",
                 "Datacenters": len({h["Datacenter"] for h in hosts if h["vCenter"] == v}),
                 "Clusters": sum(c["vCenter"] == v for c in clusters),
                 "Hosts": sum(h["vCenter"] == v for h in hosts),
                 "VMs": sum(m["vCenter"] == v for m in vms)} for v in vcs]
    networks = [{"vCenter": v, "Network": f"DEMO-NET-{n}", "Port Group": f"DEMO-PG-{n}", "VLAN": vlan,
                 "VMs": sum(m["vCenter"] == v and m["Port Group"] == f"DEMO-PG-{n}" for m in vms)}
                for v in vcs for n, vlan in [("WEB", 110), ("APP", 120), ("DB", 130)]]
    return {"vcenters": vcenters, "vms": vms, "hosts": hosts, "clusters": clusters,
            "datastores": stores, "networks": networks}

def summary(data: dict | None = None) -> dict[str, int]:
    d = data or get_inventory()
    on = sum(v["Power"] == "On" for v in d["vms"])
    off = sum(v["Power"] == "Off" for v in d["vms"])
    total = lambda k: round(sum(s[k] or 0 for s in d["datastores"]))
    return {"vCenters": len(d["vcenters"]), "ESXi hosts": len(d["hosts"]), "Clusters": len(d["clusters"]),
            "Virtual machines": len(d["vms"]), "Powered-on VMs": on, "Powered-off VMs": off,
            "Datastores": len(d["datastores"]),
            "Datastore capacity GB": total("Capacity GB"), "Datastore used GB": total("Used GB"),
            "Datastore free GB": total("Free GB")}
