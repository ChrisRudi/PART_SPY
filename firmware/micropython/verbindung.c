// Modul „partspy“ für die Messprogramme und Start von MicroPython
#include <stdio.h>
#include <string.h>
#include "esp_timer.h"
#include "esp_cpu.h"
#include "py/builtin.h"
#include "py/compile.h"
#include "py/gc.h"
#include "py/lexer.h"
#include "py/mphal.h"
#include "py/runtime.h"
#include "py/stackctrl.h"
#include "partspy_python.h"

// ---- Die Programme, von firmware/programm.py umgeschrieben und hier als Text abgelegt ----
typedef struct { const char *name; const char *text; size_t laenge; } datei_t;
extern const datei_t programm_dateien[];
static const datei_t *finde(const char *name) {
  for (const datei_t *d = programm_dateien; d->name; d++) if (!strcmp(d->name, name)) return d;
  return NULL;
}
mp_import_stat_t mp_import_stat(const char *name) { return finde(name) ? MP_IMPORT_STAT_FILE : MP_IMPORT_STAT_NO_EXIST; }
mp_lexer_t *mp_lexer_new_from_file(qstr name) {
  const datei_t *d = finde(qstr_str(name));
  if (!d) mp_raise_msg(&mp_type_ImportError, MP_ERROR_TEXT("fehlt"));
  return mp_lexer_new_from_str_len(name, d->text, d->laenge, 0);
}
static mp_obj_t p_open(size_t n, const mp_obj_t *args, mp_map_t *kwargs) { mp_raise_msg(&mp_type_OSError, MP_ERROR_TEXT("keine Dateien")); }
MP_DEFINE_CONST_FUN_OBJ_KW(mp_builtin_open_obj, 1, p_open);      // Texte kommen über partspy.load

// ---- Modul partspy ----
static mp_obj_t p_do(mp_obj_t text) {
  const char *r = partspy_befehl(mp_obj_str_get_str(text));
  return mp_obj_new_str(r, strlen(r));
}
static MP_DEFINE_CONST_FUN_OBJ_1(p_do_obj, p_do);
static mp_obj_t p_load(mp_obj_t name) {
  const char *n = mp_obj_str_get_str(name);
  const datei_t *d = finde(n);
  if (d) return mp_obj_new_str(d->text, d->laenge);
  const char *r = partspy_laden(n);
  return r ? mp_obj_new_str(r, strlen(r)) : mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(p_load_obj, p_load);
static mp_obj_t p_save(mp_obj_t name, mp_obj_t text) {
  partspy_merken(mp_obj_str_get_str(name), mp_obj_str_get_str(text));
  return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_2(p_save_obj, p_save);
static mp_obj_t p_net(mp_obj_t text) {
  const char *r = partspy_netz(mp_obj_str_get_str(text));
  return mp_obj_new_str(r, strlen(r));
}
static MP_DEFINE_CONST_FUN_OBJ_1(p_net_obj, p_net);
static mp_obj_t p_publish(mp_obj_t name, mp_obj_t text) {
  size_t n;
  const char *t = mp_obj_str_get_data(text, &n);
  partspy_zeige(mp_obj_str_get_str(name), t, n);
  return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_2(p_publish_obj, p_publish);
static mp_obj_t p_ticks(void) { return mp_obj_new_int_from_ull(esp_timer_get_time() / 1000); }
static MP_DEFINE_CONST_FUN_OBJ_0(p_ticks_obj, p_ticks);
static mp_obj_t p_wait(mp_obj_t ms) {
  partspy_warten(mp_obj_get_int(ms));
  return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(p_wait_obj, p_wait);
static const mp_rom_map_elem_t p_namen[] = {
  {MP_ROM_QSTR(MP_QSTR___name__), MP_ROM_QSTR(MP_QSTR_partspy)},
  {MP_ROM_QSTR(MP_QSTR_do), MP_ROM_PTR(&p_do_obj)},
  {MP_ROM_QSTR(MP_QSTR_load), MP_ROM_PTR(&p_load_obj)},
  {MP_ROM_QSTR(MP_QSTR_save), MP_ROM_PTR(&p_save_obj)},
  {MP_ROM_QSTR(MP_QSTR_net), MP_ROM_PTR(&p_net_obj)},
  {MP_ROM_QSTR(MP_QSTR_publish), MP_ROM_PTR(&p_publish_obj)},
  {MP_ROM_QSTR(MP_QSTR_ticks), MP_ROM_PTR(&p_ticks_obj)},
  {MP_ROM_QSTR(MP_QSTR_wait), MP_ROM_PTR(&p_wait_obj)},
};
static MP_DEFINE_CONST_DICT(p_dict, p_namen);
const mp_obj_module_t mp_module_partspy = {.base = {&mp_type_module}, .globals = (mp_obj_dict_t *)&p_dict};
MP_REGISTER_MODULE(MP_QSTR_partspy, mp_module_partspy);

// ---- Speicher aufräumen, wie im ESP32-Port: tief genug verschachteln, damit alle Register am Stapel liegen ----
static void __attribute__((noinline)) sammle(volatile unsigned tiefe) {
  if (tiefe < XCHAL_NUM_AREGS / 8) sammle(tiefe + 1);
  else {
    volatile uint32_t sp = (uint32_t)esp_cpu_get_sp();
    gc_collect_root((void **)sp, ((mp_uint_t)MP_STATE_THREAD(stack_top) - sp) / sizeof(uint32_t));
  }
}
void gc_collect(void) {
  gc_collect_start();
  sammle(0);
  gc_collect_end();
}
void nlr_jump_fail(void *val) { abort(); }
void mp_hal_stdout_tx_strn_cooked(const char *str, size_t len) { printf("%.*s", (int)len, str); }

// ---- Ablauf ----
static bool rufe(qstr funktion, bool neu) {
  nlr_buf_t nlr;
  MP_STATE_MAIN_THREAD(mp_pending_exception) = MP_OBJ_NULL;      // ein Abbruch von vorhin gilt nicht mehr
  if (nlr_push(&nlr) == 0) {
    mp_obj_t modul = mp_import_name(MP_QSTR_allein, mp_const_none, MP_OBJ_NEW_SMALL_INT(0));
    mp_call_function_1(mp_load_attr(modul, funktion), mp_obj_new_bool(neu));
    nlr_pop();
    return true;
  }
  MP_STATE_MAIN_THREAD(mp_pending_exception) = MP_OBJ_NULL;
  mp_obj_print_exception(&mp_plat_print, MP_OBJ_FROM_PTR(nlr.ret_val));
  return false;
}
static void stapel_oben(size_t stapel) {
  volatile int hier;
  mp_stack_set_top((void *)&hier);
  mp_stack_set_limit(stapel);
}
static size_t stapel_grenze;
bool __attribute__((noinline)) python_start(void *speicher, size_t groesse, size_t stapel) {
  stapel_oben(stapel_grenze = stapel);
  gc_init(speicher, (uint8_t *)speicher + groesse);
  mp_init();
  return rufe(MP_QSTR_start, true);
}
bool __attribute__((noinline)) python_schritt(bool neu) {
  stapel_oben(stapel_grenze);
  return rufe(MP_QSTR_schritt, neu);
}
void python_abbruch(void) { mp_sched_keyboard_interrupt(); }
