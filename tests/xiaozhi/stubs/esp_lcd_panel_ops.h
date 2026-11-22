#pragma once
#include "esp_err.h"
using esp_lcd_panel_handle_t = void*;
#ifdef FACES_V26_ADAPTER
#include "esp_lvgl_port.h"
inline int esp_lcd_panel_del(void* panel) {
    assert(panel == &fake_port::panel_handle);
    assert(fake_port::display == nullptr && !fake_port::panel_deleted);
    fake_port::panel_deleted = true;
    return ESP_OK;
}
inline int esp_lcd_panel_disp_on_off(void* panel, bool on) {
    assert(panel == &fake_port::panel_handle && !fake_port::panel_deleted);
    fake_port::panel_on = on;
    return ESP_OK;
}
#else
inline int esp_lcd_panel_del(void*) { return 0; }
inline int esp_lcd_panel_disp_on_off(void*, bool) { return 0; }
#endif
