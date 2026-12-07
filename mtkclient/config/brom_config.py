class DAmodes:
    XFLASH = 5


class Efuse:
    efuses = []
    internal_fuses = []
    external_fuses = []

    def __init__(self, base, hwcode):
        if hwcode in [0x989]:
            self.efuses = [
                base + 0x20, base + 0x30, base + 0x38, base + 0x40, base + 0x44,
                base + 0x48, base + 0x4C, base + 0x50, base + 0x6A0, base + 0x6A4,
                0xA, 0x8000008, base + 0x140, base + 0x144, base + 0x148,
                base + 0x14C, base + 0x7A0, base + 0x7A4, base + 0x7A8, base + 0x7AC,
                0x8000000, base + 0x7B0, base + 0x7B4, base + 0x7B8, base + 0x7BC,
                base + 0x7C0, base + 0x7C4, base + 0x7C8, base + 0x7CC, 0x1D,
                0x1E, base + 0x60, base + 0x130, base + 0x11C, base + 0x120,
                base + 0x260, base + 0x264, base + 0x268, base + 0x6A8, base + 0x6AC,
                base + 0x5b4, base + 0x5b8, base + 0x5bc, base + 0x5c0, base + 0x5c4,
                base + 0x5c8, base + 0x5cc, base + 0x5d0, base + 0x5d4, base + 0x5d8,
                base + 0x5dc, base + 0x5e0, base + 0x580, base + 0x5E4, base + 0x5e8,
            ]
            self.internal_fuses = [
                (base + 0x810, 0xFFFFFFFF, 0, 1, 5, 0, base + 0x558, 0xFFFFFFFF, 0),
                (base + 0x814, 0xFFFFFFFF, 0, 1, 5, 0, base + 0x55C, 0xFFFFFFFF, 0),
                (base + 0x818, 0xFFFFFFFF, 0, 1, 5, 0, base + 0x560, 0xFFFFFFFF, 0),
                (base + 0x81C, 0xFFFFFFFF, 0, 1, 5, 0, base + 0x564, 0xFFFFFFFF, 0),
                (base + 0x820, 0xFFFFFFFF, 0, 1, 5, 0, base + 0x568, 0xFFFFFFFF, 0),
                (base + 0x824, 0xFFFFFFFF, 0, 1, 5, 0, base + 0x56C, 0xFFFFFFFF, 0),
                (base + 0x828, 0xFFFFFFFF, 0, 1, 5, 0, base + 0x570, 0xFFFFFFFF, 0),
                (base + 0x82C, 0xFFFFFFFF, 0, 1, 5, 0, base + 0x574, 0xFFFFFFFF, 0),
                (base + 0x160, 0xFFFFFFFF, 0, 3, 5, 0x1B, base + 0xA18, 0x7F, 1),
                (base + 0x164, 0xFFFFFFFF, 0, 3, 5, 0x1C, base + 0xA18, 0x3F80, 1),
                (base + 0x168, 0xFFFFFFFF, 0, 3, 5, 0x1D, base + 0xA18, 0x1FC000, 1),
                (base + 0x16C, 0xFFFFFFFF, 0, 3, 5, 0x1E, base + 0xA18, 0xFE00000, 1),
                (base + 0x170, 0xFFFFFFFF, 0, 3, 5, 0x1F, base + 0xA1C, 0x7F, 1),
                (base + 0x174, 0xFFFFFFFF, 0, 3, 5, 0x20, base + 0xA1C, 0x3F80, 1),
                (base + 0x178, 0xFFFFFFFF, 0, 3, 5, 0x21, base + 0xA1C, 0x1FC000, 1),
                (base + 0x17C, 0xFFFFFFFF, 0, 3, 5, 0x22, base + 0xA1C, 0xFE00000, 1),
                (base + 0x070, 0xFFFFFFFF, 0, 3, 0, 0, base + 0x528, 0x7F, 0),
                (base + 0x074, 0xFFFFFFFF, 0, 3, 0, 1, base + 0x528, 0x3F80, 0),
                (base + 0x078, 0xFFFFFFFF, 0, 3, 0, 2, base + 0x528, 0x1FC000, 0),
                (base + 0x07C, 0xFFFFFFFF, 0, 3, 0, 3, base + 0x528, 0xFE00000, 0),
                (base + 0x850, 0xFFFFFFFF, 0, 3, 4, 0x13, base + 0x550, 0x7F, 0),
                (base + 0x854, 0xFFFFFFFF, 0, 3, 4, 0x14, base + 0x550, 0x3F80, 0),
                (base + 0x858, 0xFFFFFFFF, 0, 3, 4, 0x15, base + 0x550, 0x1FC000, 0),
                (base + 0x85C, 0xFFFFFFFF, 0, 3, 4, 0x16, base + 0x550, 0xFE00000, 0),
                (base + 0x808, 0xFFFFFFFF, 0, 1, 5, 0, base + 0xA48, 0xFFFFFFFF, 1),
                (base + 0x80C, 0xFFFFFFFF, 0, 1, 5, 0, base + 0x554, 0xFFFFFFFF, 0),
                (base + 0x830, 0x7F, 0, 1, 5, 0x18, base + 0x52C, 0x7F000000, 0),
                (base + 0x800, 0xFFFFFFFF, 0, 1, 5, 0, base + 0xA40, 0xFFFFFFFF, 1),
                (base + 0x804, 0xFFFFFFFF, 0, 1, 5, 0, base + 0xA44, 0xFFFFFFFF, 1),
                (base + 0x870, 0xFFFFFFFF, 0, 3, 5, 0x53, base + 0xA30, 0x7F, 1),
                (base + 0x874, 0xFFFFFFFF, 0, 3, 5, 0x54, base + 0xA30, 0x3F80, 1),
            ]
            self.external_fuses = [
                base + 0x510, base + 0x514, base + 0x518, base + 0x51C,
                base + 0x520, base + 0x524, base + 0x4C4, base + 0x4C8,
            ]
        else:
            self.efuses = []


class Chipconfig:
    var1 = None
    watchdog = None
    uart = None
    brom_payload_addr = None
    da_payload_addr = None
    pl_payload_addr = None
    cqdma_base = None
    ap_dma_mem = None
    sej_base = None
    dxcc_base = None
    ssr_base = None
    ssr_clk_base = None
    name = ""
    description = ""
    dacode = None
    blacklist = None
    blacklist_count = None
    send_ptr = None
    ctrl_buffer = None
    cmd_handler = None
    brom_register_access = None
    meid_addr = None
    socid_addr = None
    prov_addr = None
    gcpu_base = None
    damode = None
    loader = None
    misc_lock = None
    efuse_addr = None
    has64bit = False
    iot = False

    def __init__(self, var1=None, watchdog=None, uart=None, brom_payload_addr=None,
                 da_payload_addr=None, pl_payload_addr=None, cqdma_base=None, sej_base=None,
                 dxcc_base=None, ssr_base=None, ssr_clk_base=None, cc_clk_base=0x10000000,
                 gcpu_base=None, ap_dma_mem=None, name="", description="", dacode=None,
                 meid_addr=None, socid_addr=None, blacklist=(), blacklist_count=None,
                 send_ptr=None, ctrl_buffer=(), cmd_handler=None, brom_register_access=None,
                 damode=DAmodes.XFLASH, loader=None, prov_addr=None, misc_lock=None,
                 efuse_addr=None, has64bit=False, iot=False):
        self.iot = iot
        self.var1 = var1
        self.watchdog = watchdog
        self.uart = uart
        self.brom_payload_addr = brom_payload_addr
        self.da_payload_addr = da_payload_addr
        self.pl_payload_addr = pl_payload_addr
        self.cqdma_base = cqdma_base
        self.ap_dma_mem = ap_dma_mem
        self.sej_base = sej_base
        self.dxcc_base = dxcc_base
        self.ssr_clk_base = ssr_clk_base
        self.ssr_base = ssr_base
        self.cc_clk_base = cc_clk_base
        self.name = name
        self.description = description
        self.dacode = dacode
        self.blacklist = blacklist
        self.blacklist_count = blacklist_count,
        self.send_ptr = send_ptr,
        self.ctrl_buffer = ctrl_buffer,
        self.cmd_handler = cmd_handler,
        self.brom_register_access = brom_register_access,
        self.meid_addr = meid_addr
        self.socid_addr = socid_addr
        self.prov_addr = prov_addr
        self.gcpu_base = gcpu_base
        self.damode = damode
        self.loader = loader
        self.misc_lock = misc_lock
        self.efuse_addr = efuse_addr
        self.has64bit = has64bit


hwconfig = {
    0x989: Chipconfig(
        var1=0x73,
        watchdog=0x10007000,
        uart=0x11002000,
        brom_payload_addr=0x100A00,
        da_payload_addr=0x201000,
        pl_payload_addr=0x40200000,
        gcpu_base=0x10050000,
        dxcc_base=0x10210000,
        sej_base=0x1000a000,
        cqdma_base=0x10212000,
        ap_dma_mem=0x10217a80 + 0x1a0,
        blacklist=[(0x00102844, 0x0), (0x00106B54, 0x0)],
        blacklist_count=0x0000000A,
        send_ptr=(0x102884, 0xdfe0),
        ctrl_buffer=0x00102AA4,
        cmd_handler=0x0000EDAD,
        brom_register_access=(0xe3e8, 0xe4a0),
        meid_addr=0x102b98,
        socid_addr=0x102ba8,
        prov_addr=0x1066B4,
        efuse_addr=0x11c10000,
        damode=DAmodes.XFLASH,
        dacode=0x6833,
        name="MT6833",
        description="Dimensity 6080 / 700 5G (gold / iron)",
        loader="MTK_AllInOne_DA_mt6833_gold.bin",
    ),
}
