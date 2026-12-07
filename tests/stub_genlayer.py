"""Local stub of the GenVM `genlayer` runtime for DEPOSITDESK off-chain tests.

Reproduces the surface DepositTribunal and DepositGate use: TreeMap/u256/
Address storage, gl.message.sender_address + value, gl.message_raw
["datetime"], gl.vm.UserError/Return/run_nondet_unsafe (validator
disagreement raises, meaning "undetermined, no state change"),
gl.nondet.exec_prompt with scripted responses, cross-contract view calls via
gl.contract_interface resolved against a local registry, and GEN payouts via
gl.evm.contract_interface emit_transfer recorded in RUNTIME.transfers.
Consensus and real LLM behaviour are out of scope and verified on Studionet.
"""
import sys
import types
from datetime import datetime, timezone


class UserError(Exception):
    pass


class Return:
    def __init__(self, calldata):
        self.calldata = calldata


class _ErrorResult:
    def __init__(self, error):
        self.error = error


class Address:
    def __init__(self, value):
        if isinstance(value, Address):
            self._hex = value._hex
        elif isinstance(value, (bytes, bytearray)):
            self._hex = "0x" + bytes(value).hex()
        else:
            text = str(value).strip().lower()
            if not text.startswith("0x"):
                text = "0x" + text
            if len(text) != 42:
                raise ValueError(f"invalid address: {value!r}")
            int(text, 16)
            self._hex = text

    @property
    def as_hex(self):
        return self._hex

    def __eq__(self, other):
        return isinstance(other, Address) and self._hex == other._hex

    def __hash__(self):
        return hash(self._hex)

    def __str__(self):
        return self._hex


class u256(int):
    pass


class u32(int):
    pass


class TreeMap(dict):
    def __class_getitem__(cls, item):
        return cls


class _Message:
    def __init__(self):
        self.sender_address = Address("0x0000000000000000000000000000000000000001")
        self.value = u256(0)


class _Runtime:
    def __init__(self):
        self.reset()

    def reset(self):
        self.llm_responses = []
        self.llm_prompts = []
        self.contracts = {}
        self.transfers = []


RUNTIME = _Runtime()


class _Nondet:
    @staticmethod
    def exec_prompt(prompt, response_format=None):
        RUNTIME.llm_prompts.append(prompt)
        if not RUNTIME.llm_responses:
            raise RuntimeError("no scripted LLM response left")
        return RUNTIME.llm_responses.pop(0)


class _VM:
    UserError = UserError
    Return = Return

    @staticmethod
    def run_nondet_unsafe(leader_fn, validator_fn):
        try:
            leader_result = Return(leader_fn())
        except Exception as exc:
            leader_result = _ErrorResult(exc)
        if not validator_fn(leader_result):
            raise UserError("undetermined: validators disagreed")
        if isinstance(leader_result, _ErrorResult):
            raise leader_result.error
        return leader_result.calldata


class _WriteDecorator:
    def __call__(self, fn):
        return fn

    @staticmethod
    def payable(fn):
        return fn


class _Public:
    write = _WriteDecorator()

    @staticmethod
    def view(fn):
        return fn


class _ViewProxy:
    def __init__(self, address):
        self._address = Address(address).as_hex

    def __getattr__(self, name):
        target = RUNTIME.contracts.get(self._address)
        if target is None:
            raise UserError(f"no contract registered at {self._address}")
        return getattr(target, name)


def _contract_interface(cls):
    class _Iface:
        def __init__(self, address):
            self._address = address

        def view(self):
            return _ViewProxy(self._address)

        def write(self):
            return _ViewProxy(self._address)

    return _Iface


class _EvmIfaceBase:
    def __init__(self, address):
        self._address = Address(address).as_hex

    def emit_transfer(self, value=None):
        RUNTIME.transfers.append((self._address, int(value or 0)))


def _evm_contract_interface(cls):
    return _EvmIfaceBase


class _Evm:
    contract_interface = staticmethod(_evm_contract_interface)


class Contract:
    def __getattr__(self, name):
        annotations = getattr(type(self), "__annotations__", {})
        if name in annotations:
            ann = annotations[name]
            if ann is TreeMap or (isinstance(ann, type) and issubclass(ann, TreeMap)):
                value = TreeMap()
            elif ann in (u256, u32):
                value = ann(0)
            elif ann is Address:
                value = Address("0x0000000000000000000000000000000000000000")
            elif ann is str:
                value = ""
            else:
                raise AttributeError(name)
            object.__setattr__(self, name, value)
            return value
        raise AttributeError(name)


class _GL:
    Contract = Contract
    message = _Message()
    message_raw = {}
    nondet = _Nondet()
    vm = _VM()
    public = _Public()
    contract_interface = staticmethod(_contract_interface)
    evm = _Evm()


gl = _GL()


def install():
    module = types.ModuleType("genlayer")
    module.gl = gl
    module.Address = Address
    module.TreeMap = TreeMap
    module.u256 = u256
    module.u32 = u32
    module.UserError = UserError
    sys.modules["genlayer"] = module
    return module


def reset():
    RUNTIME.reset()
    gl.message_raw = {}
    gl.message.value = u256(0)


def set_sender(address):
    gl.message.sender_address = Address(address)


def set_value(wei):
    gl.message.value = u256(int(wei))


def set_now(unix_ts):
    gl.message_raw["datetime"] = datetime.fromtimestamp(unix_ts, tz=timezone.utc).isoformat()


def script_llm(*responses):
    RUNTIME.llm_responses.extend(responses)


def register(address, instance):
    RUNTIME.contracts[Address(address).as_hex] = instance
