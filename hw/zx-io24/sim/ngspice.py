"""Minimal ctypes wrapper of the ngspice shared library (libngspice).

The flatpak KiCad ships it in /app/lib64; run the scripts of this folder
with the KiCad Python:  flatpak run --command=python3 org.kicad.kicad ...
run(netlist, vectors) loads the netlist, runs it and returns
{vector name: [values]} of the last plot.
"""
import ctypes
import os

LIB = os.environ.get('NGSPICE_LIB', '/app/lib64/libngspice.so.0')
_ng = ctypes.CDLL(LIB)

SendChar = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
SendStat = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
ControlledExit = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_bool, ctypes.c_bool,
                                  ctypes.c_int, ctypes.c_void_p)
SendData = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                            ctypes.c_void_p)
SendInitData = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p)
BGRunning = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)


class VecInfo(ctypes.Structure):
    _fields_ = [('name', ctypes.c_char_p), ('type', ctypes.c_int),
                ('flags', ctypes.c_short), ('realdata', ctypes.POINTER(ctypes.c_double)),
                ('compdata', ctypes.c_void_p), ('length', ctypes.c_int)]


_ng.ngGet_Vec_Info.restype = ctypes.POINTER(VecInfo)
LOG = []


def _printf(s, ident, user):
    LOG.append(s.decode(errors='replace'))
    return 0


def _stat(s, ident, user):
    return 0


def _exit(status, unload, quit_, ident, user):
    return 0


_cb = (SendChar(_printf), SendStat(_stat), ControlledExit(_exit))
_ng.ngSpice_Init(_cb[0], _cb[1], _cb[2], None, None, None, None)


def run(netlist, vectors):
    del LOG[:]
    lines = [l for l in netlist.strip().splitlines()] + ['.end']
    arr = (ctypes.c_char_p * (len(lines) + 1))()
    for i, l in enumerate(lines):
        arr[i] = l.encode()
    arr[len(lines)] = None
    _ng.ngSpice_Command(b'remcirc')
    if _ng.ngSpice_Circ(arr):
        raise RuntimeError('netlist error:\n' + '\n'.join(LOG[-20:]))
    _ng.ngSpice_Command(b'run')
    if any('rror' in l for l in LOG):
        raise RuntimeError('\n'.join(l for l in LOG if 'rror' in l))
    out = {}
    for v in vectors:
        p = _ng.ngGet_Vec_Info(v.encode())
        if not p:
            raise KeyError(v)
        info = p.contents
        out[v] = [info.realdata[i] for i in range(info.length)]
    return out
