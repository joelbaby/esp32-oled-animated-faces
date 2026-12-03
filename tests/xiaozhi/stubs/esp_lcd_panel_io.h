#pragma once
#include "esp_err.h"
using esp_lcd_panel_io_handle_t = void*;
#ifdef FACES_V26_ADAPTER
#include "esp_lvgl_port.h"
inline int esp_lcd_panel_io_del(void* io) {
    assert(io == &fake_port::io_handle);
    assert(fake_port::display == nullptr && fake_port::panel_deleted && !fake_port::io_deleted);
    fake_port::io_deleted = true;
    return ESP_OK;
}
#else
inline int esp_lcd_panel_io_del(void*) { return 0; }
#endif

#ifdef FACES_CANONICAL_ADAPTER
namespace fake_recovery { inline unsigned contrast = 0; }
inline int esp_lcd_panel_io_tx_param(void* io, int command, const void* bytes, size_t size) {
    assert(io == &fake_port::io_handle && command == 0x81 && size == 1);
    fake_recovery::contrast = *static_cast<const uint8_t*>(bytes);
    return ESP_OK;
}
#endif
