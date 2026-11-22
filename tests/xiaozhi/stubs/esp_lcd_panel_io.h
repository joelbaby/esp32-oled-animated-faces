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
