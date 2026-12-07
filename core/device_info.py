from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class PartitionInfo:
    index: int
    name: str
    start_sector: int
    num_sectors: int
    offset_bytes: int
    size_bytes: int
    unique_guid: str = ""
    type_guid: str = ""
    is_active_slot: bool = False

    @property
    def human_size(self) -> str:
        size = self.size_bytes
        if size < 1024:
            return f"{size} B"
        elif size < 1024 * 1024:
            return f"{size / 1024:.2f} KB"
        elif size < 1024 * 1024 * 1024:
            return f"{size / (1024 * 1024):.2f} MB"
        else:
            return f"{size / (1024 * 1024 * 1024):.2f} GB"

@dataclass
class StorageInfo:
    storage_type: str = "UFS 2.2"
    storage_interface: str = "UFS 2.2 (High-Speed Dual-Lane)"
    partition_scheme: str = "GUID Partition Table (GPT)"
    lk_boot: str = "Boot1: 4MB | Boot2: 4MB (UFS LU1/LU2)"
    vendor_id: str = "-"
    vendor_name: str = "-"
    ufs_id: str = "-"
    cid: str = ""
    serial: str = ""
    block_size: int = 4096
    boot1_size: str = "4MB"
    boot2_size: str = "4MB"
    userarea_size: str = "-"
    total_sectors: int = 0

@dataclass
class DeviceInfo:
    connected: bool = False
    port: str = ""
    mode: str = "MediaTek PreLoader USB VCOM"
    cpu: str = "Dimensity 6080"
    hw_code: str = "0x989"
    hw_sub_code: str = "0x8a00"
    hw_ver: str = "0xca00"
    sw_ver: str = "0x0"
    soc_id: str = ""
    sbc_enabled: bool = True
    sla_enabled: bool = True
    daa_enabled: bool = True
    connection_mode: str = "MediaTek PreLoader USB VCOM (V1632)"
    active_slot: str = "a"
    storage: StorageInfo = field(default_factory=StorageInfo)
    partitions: List[PartitionInfo] = field(default_factory=list)
