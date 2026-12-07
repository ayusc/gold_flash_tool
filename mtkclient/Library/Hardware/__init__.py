class HWRegister:
    def __init__(self, read32, write32, addr, name, offset):
        self.addr = addr
        self.offset = offset
        self.name = name
        self._read32 = read32
        self._write32 = write32

    def read(self):
        return self._read32(self.addr)

    def write(self, value):
        self._write32(self.addr, value)

    @property
    def value(self):
        return self.read()

    @value.setter
    def value(self, val):
        self.write(val)

    def __repr__(self):
        return f"<HWRegister {self.name} @ 0x{self.addr:08x}>"

class RegisterMap:
    def __init__(self, regs:dict, read32_func, write32_func, base_addr:int=0):
        self._regs = dict(regs)
        self._read32 = read32_func
        self._write32 = write32_func
        self._base_addr = base_addr

    def __getattr__(self, name):
        if name in self._regs:
            addr = self._regs[name] + self._base_addr
            offset = self._regs[name]
            return HWRegister(self._read32, self._write32, addr, name, offset)
        raise AttributeError(f"Register '{name}' not found in regs")

    def __setattr__(self, name, value):
        if name.startswith('_') or name in ('_regs', '_read32', '_write32', '_baseaddr'):
            super().__setattr__(name, value)
            return

        if name in self._regs:
            proxy = self.__getattr__(name)
            proxy.write(value)
            return

        super().__setattr__(name, value)

    def addr(self, name):
        if name in self._regs:
            return self._regs[name] + self._base_addr
        raise KeyError(name)

    def offset(self, name):
        if name in self._regs:
            return self._regs[name]
        raise KeyError(name)
