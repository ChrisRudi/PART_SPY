// MicroPython in der Firmware: nur, was die Messprogramme brauchen
#pragma once
#ifndef NDEBUG
#define NDEBUG                               // schneller, und keine Dateipfade im Ergebnis
#endif
#include <stdint.h>
#include <alloca.h>
typedef long mp_off_t;
#define MP_SSIZE_MAX (0x7fffffff)

#define MICROPY_CONFIG_ROM_LEVEL (MICROPY_CONFIG_ROM_LEVEL_EXTRA_FEATURES)
#define MICROPY_ENABLE_COMPILER (1)
#define MICROPY_ENABLE_GC (1)
#define MICROPY_FLOAT_IMPL (MICROPY_FLOAT_IMPL_DOUBLE)      // rechnet damit wie der PC
#define MICROPY_LONGINT_IMPL (MICROPY_LONGINT_IMPL_MPZ)
#define MICROPY_NLR_SETJMP (1)                              // wie im ESP32-Port: Registerfenster des Xtensa
#define MICROPY_ERROR_REPORTING (MICROPY_ERROR_REPORTING_NORMAL)
#define MICROPY_PY_SYS_PLATFORM "partspy"

#define MICROPY_PY_ASYNCIO (0)
#define MICROPY_PY_BINASCII (0)
#define MICROPY_PY_BUILTINS_HELP (0)
#define MICROPY_PY_BUILTINS_INPUT (0)
#define MICROPY_PY_DEFLATE (0)
#define MICROPY_PY_ERRNO (0)
#define MICROPY_PY_FRAMEBUF (0)
#define MICROPY_PY_HASHLIB (0)
#define MICROPY_PY_HEAPQ (0)
#define MICROPY_PY_IO (1)
#define MICROPY_PY_JSON (1)
#define MICROPY_PY_MICROPYTHON_RINGIO (0)
#define MICROPY_PY_OS (0)
#define MICROPY_PY_PLATFORM (0)
#define MICROPY_PY_RANDOM (0)
#define MICROPY_PY_RE (0)                                   // eigene in python/re.py, kann mehr
#define MICROPY_PY_SELECT (0)
#define MICROPY_PY_SYS_STDFILES (0)
#define MICROPY_PY_SYS_PS1_PS2 (0)
#define MICROPY_PY_TIME (0)                                 // eigene in python/time.py
#define MICROPY_PY_UCTYPES (0)
#define MICROPY_HELPER_REPL (0)

// Während gerechnet wird, muss die Platine ihr Lebenszeichen bekommen
extern void partspy_haken(void);
#define MICROPY_VM_HOOK_COUNT (64)
#define MICROPY_VM_HOOK_INIT static uint32_t haken_zahl = MICROPY_VM_HOOK_COUNT;
#define MICROPY_VM_HOOK_LOOP if (--haken_zahl == 0) { haken_zahl = MICROPY_VM_HOOK_COUNT; partspy_haken(); }
#define MICROPY_VM_HOOK_RETURN MICROPY_VM_HOOK_LOOP

#define MICROPY_HW_BOARD_NAME "PART_SPY"
#define MICROPY_HW_MCU_NAME "ESP32-S3"
#define MP_STATE_PORT MP_STATE_VM
#define MICROPY_MPHALPORT_H "mphalport.h"
