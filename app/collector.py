import time
import psutil


class SystemCollector:
    def __init__(self) -> None:
        psutil.cpu_percent(interval=None, percpu=True)
        self._last_net_per_nic = psutil.net_io_counters(pernic=True)
        self._last_net_time = time.monotonic()
        self._last_disk_io = psutil.disk_io_counters(perdisk=False)
        self._last_disk_time = time.monotonic()

    def get_cpu_tab(self) -> dict:
        try:
            freq = psutil.cpu_freq()
        except (OSError, NotImplementedError):
            freq = None
        times_pct = psutil.cpu_times_percent(interval=None)
        return {
            "total_percent": psutil.cpu_percent(interval=None, percpu=False),
            "per_cpu_percent": psutil.cpu_percent(interval=None, percpu=True),
            "logical_cores": psutil.cpu_count(logical=True),
            "physical_cores": psutil.cpu_count(logical=False),
            "load_avg": psutil.getloadavg(),
            "freq_mhz": freq.current if freq else None,
            "times_percent": times_pct._asdict(),
            "stats": psutil.cpu_stats()._asdict(),
        }

    def get_network_tab(self) -> dict:
        now = time.monotonic()
        dt = max(now - self._last_net_time, 1e-6)
        current_nic = psutil.net_io_counters(pernic=True)
        addrs = psutil.net_if_addrs()
        stats = psutil.net_if_stats()

        interfaces = []
        for nic_name, counters in current_nic.items():
            if nic_name == "lo" or nic_name.startswith(("veth", "docker", "br-")):
                continue
            prev = self._last_net_per_nic.get(nic_name)
            tx_bps = (counters.bytes_sent - prev.bytes_sent) / dt if prev else 0.0
            rx_bps = (counters.bytes_recv - prev.bytes_recv) / dt if prev else 0.0

            nic_stat = stats.get(nic_name)
            nic_addrs = [
                {
                    "family": getattr(a.family, "name", str(a.family)),
                    "address": a.address,
                    "netmask": a.netmask,
                }
                for a in addrs.get(nic_name, [])
            ]

            interfaces.append({
                "name": nic_name,
                "is_up": nic_stat.isup if nic_stat else False,
                "speed_mbps": nic_stat.speed if nic_stat else 0,
                "mtu": nic_stat.mtu if nic_stat else 0,
                "tx_bytes_per_sec": round(max(tx_bps, 0.0), 2),
                "rx_bytes_per_sec": round(max(rx_bps, 0.0), 2),
                "bytes_sent_total": counters.bytes_sent,
                "bytes_recv_total": counters.bytes_recv,
                "errin": counters.errin,
                "errout": counters.errout,
                "dropin": counters.dropin,
                "dropout": counters.dropout,
                "addresses": nic_addrs,
            })

        self._last_net_per_nic = current_nic
        self._last_net_time = now

        return {"interfaces": interfaces}

    def get_overview_tab(self) -> dict:
        vm = psutil.virtual_memory()
        root_disk = psutil.disk_usage("/")
        load_1m, load_5m, load_15m = psutil.getloadavg()
        uptime_sec = max(time.time() - psutil.boot_time(), 0)

        return {
            "cpu_percent": psutil.cpu_percent(interval=None, percpu=False),
            "ram_percent": vm.percent,
            "ram_used_bytes": vm.used,
            "ram_total_bytes": vm.total,
            "disk_root_percent": root_disk.percent,
            "disk_root_free_bytes": root_disk.free,
            "load_1m": round(load_1m, 2),
            "load_5m": round(load_5m, 2),
            "load_15m": round(load_15m, 2),
            "uptime_seconds": int(uptime_sec),
            "process_count": len(psutil.pids()),
            "users_count": len(psutil.users()),
        }

    def get_memory_disk_tab(self) -> dict:
        vm = psutil.virtual_memory()
        swap = psutil.swap_memory()

        now = time.monotonic()
        dt = max(now - self._last_disk_time, 1e-6)
        disk_io_now = psutil.disk_io_counters(perdisk=False)

        read_bps = 0.0
        write_bps = 0.0
        if disk_io_now and self._last_disk_io:
            read_bps = max((disk_io_now.read_bytes - self._last_disk_io.read_bytes) / dt, 0.0)
            write_bps = max((disk_io_now.write_bytes - self._last_disk_io.write_bytes) / dt, 0.0)

        self._last_disk_io = disk_io_now
        self._last_disk_time = now

        partitions = []
        for part in psutil.disk_partitions(all=False):
            if part.fstype == "squashfs" or part.mountpoint.startswith(("/snap", "/var/snap")):
                continue
            try:
                usage = psutil.disk_usage(part.mountpoint)
                partitions.append({
                    "device": part.device,
                    "mountpoint": part.mountpoint,
                    "fstype": part.fstype,
                    "total_bytes": usage.total,
                    "used_bytes": usage.used,
                    "free_bytes": usage.free,
                    "percent": usage.percent,
                })
            except (PermissionError, OSError):
                continue

        return {
            "ram": {
                "total_bytes": vm.total,
                "available_bytes": vm.available,
                "used_bytes": vm.used,
                "free_bytes": vm.free,
                "percent": vm.percent,
                "cached_bytes": getattr(vm, "cached", 0),
                "buffers_bytes": getattr(vm, "buffers", 0),
            },
            "swap": {
                "total_bytes": swap.total,
                "used_bytes": swap.used,
                "free_bytes": swap.free,
                "percent": swap.percent,
            },
            "disk_io": {
                "read_bytes_per_sec": round(read_bps, 2),
                "write_bytes_per_sec": round(write_bps, 2),
            },
            "partitions": partitions,
        }

    def get_processes_tab(self, limit: int = 30, sort_by: str = "cpu") -> dict:
        procs = []
        attrs = ["pid", "name", "username", "status", "cpu_percent", "memory_percent", "memory_info"]

        for proc in psutil.process_iter(attrs):
            try:
                info = proc.info
                mem_info = info.get("memory_info")
                procs.append({
                    "pid": info.get("pid"),
                    "name": info.get("name") or "inconnu",
                    "username": info.get("username") or "-",
                    "status": info.get("status") or "-",
                    "cpu_percent": round(float(info.get("cpu_percent") or 0.0), 1),
                    "memory_percent": round(float(info.get("memory_percent") or 0.0), 1),
                    "rss_bytes": mem_info.rss if mem_info else 0,
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue

        key_name = "memory_percent" if sort_by == "mem" else "cpu_percent"
        procs.sort(key=lambda p: p[key_name], reverse=True)

        return {
            "total": len(procs),
            "processes": procs[:limit],
        }

    def get_sensors_tab(self) -> dict:
        temps_out = []
        try:
            temps = psutil.sensors_temperatures() or {}
            for chip, entries in temps.items():
                for item in entries:
                    temps_out.append({
                        "chip": chip,
                        "label": item.label or chip,
                        "current_c": item.current,
                        "high_c": item.high,
                        "critical_c": item.critical,
                    })
        except (AttributeError, NotImplementedError, OSError):
            pass

        fans_out = []
        try:
            fans = psutil.sensors_fans() or {}
            for chip, entries in fans.items():
                for item in entries:
                    fans_out.append({
                        "chip": chip,
                        "label": item.label or chip,
                        "rpm": item.current,
                    })
        except (AttributeError, NotImplementedError, OSError):
            pass

        battery_out = None
        try:
            bat = psutil.sensors_battery()
            if bat is not None:
                battery_out = {
                    "percent": round(bat.percent, 1),
                    "power_plugged": bat.power_plugged,
                    "secs_left": bat.secsleft if bat.secsleft not in (psutil.POWER_TIME_UNLIMITED, psutil.POWER_TIME_UNKNOWN) else None,
                }
        except (AttributeError, NotImplementedError, OSError):
            pass

        users_out = [
            {
                "name": u.name,
                "terminal": u.terminal or "-",
                "host": u.host or "local",
                "started": u.started,
            }
            for u in psutil.users()
        ]

        return {
            "boot_time": psutil.boot_time(),
            "uptime_seconds": int(max(time.time() - psutil.boot_time(), 0)),
            "temperatures": temps_out,
            "fans": fans_out,
            "battery": battery_out,
            "users": users_out,
        }